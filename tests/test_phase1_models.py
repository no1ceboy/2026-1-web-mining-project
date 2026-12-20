"""Regression checks for Phase 1 cutoff, estimators and evaluator compatibility."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from models.lightgcn import LightGCN, LightGCNConfig
from models.lightgcn_v2 import LightGCNv2, symmetric_weighted_adjacency
from models.shallow_cf import EASE, RP3Beta, RecencyPopularity
from models.weighted_history import SECONDS_PER_YEAR, WeightedHistory
from webmining.evaluation import RankingSplit, evaluate_ranker


def row(review_id, user, item, *, timestamp=0, positive=True):
    return {"review_id": review_id, "user_id": user, "item_id": item,
            "timestamp": timestamp, "positive_interaction": positive}


def split_fixture():
    return RankingSplit(
        name="validation",
        history_rows=(row("1", "u", "a"), row("2", "v", "a"), row("3", "v", "10"),
                      row("4", "v", "2"), row("5", "u", "b", positive=False), row("6", "w", "b")),
        targets=(row("7", "u", "2", timestamp=SECONDS_PER_YEAR),),
        positive_edges=frozenset({("u", "a"), ("v", "a"), ("v", "10"), ("v", "2"), ("w", "b")}),
        warm_users=frozenset({"u", "v", "w"}), warm_items=frozenset({"a", "b", "10", "2"}),
        seen_items_by_user={"u": frozenset({"a", "b"}), "v": frozenset({"a", "10", "2"}), "w": frozenset({"b"})},
        candidates_by_user={"u": ("10", "2")}, dataset_version="fixture",
        split_contract_status="fixture", planning_gate_passed=True,
    )


class Phase1ModelsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def setUp(self):
        self.split = split_fixture()
        self.history = WeightedHistory.from_split(self.split, SECONDS_PER_YEAR)
        self.graph = self.history.graph
        self.weights = self.history.matrix(0.0)
        self.config = LightGCNConfig(4, 1, 2, 3, 0.01, 0.0001, 2026)

    def test_decay_and_implicit_vs_explicit_feedback(self):
        decayed = self.history.matrix(1.0)
        torch.testing.assert_close(decayed, self.weights * torch.exp(torch.tensor(-1., dtype=torch.float64)))
        self.assertEqual(RecencyPopularity(self.graph, self.weights).score("u", "b"), 1.0)
        self.assertEqual(self.history.negative_items_by_user["u"], {"b"})

    def test_reject_leakage_even_for_negative_feedback(self):
        history = self.split.history_rows
        for fake in (
            dict(history[4], timestamp=SECONDS_PER_YEAR),
            dict(history[4], available_after_utc=SECONDS_PER_YEAR),
            dict(history[0], review_id=self.split.targets[0]["review_id"]),
        ):
            with self.subTest(fake=fake), self.assertRaisesRegex(ValueError, "cutoff or is held out"):
                WeightedHistory.from_split(replace(self.split, history_rows=history + (fake,)), SECONDS_PER_YEAR)
        # The graph uses interaction rather than text availability.
        updated = dict(history[0], text_available_after_utc=SECONDS_PER_YEAR + 5)
        WeightedHistory.from_split(replace(self.split, history_rows=(updated,) + history[1:]), SECONDS_PER_YEAR)

    def test_ease_coefficients_and_rp3beta_transitions(self):
        model = EASE(self.graph, self.weights, regularization=2)
        identity = torch.eye(len(self.graph.items), dtype=self.weights.dtype)
        precision = torch.linalg.inv(self.weights.T @ self.weights + 2 * identity)
        expected = identity - precision / precision.diagonal()
        expected.fill_diagonal_(0)
        torch.testing.assert_close(model.coefficients, expected)
        self.assertEqual(model.coefficients.diagonal().count_nonzero().item(), 0)
        walks = RP3Beta(self.graph, self.weights, beta=1)
        # u → a with probability 1, a → v with 1/2, v → 2 with 1/3.
        self.assertAlmostEqual(walks.score("u", "2"), 1 / 6)
        self.assertAlmostEqual(walks.score("u", "a"), 1 / 3)
        adjacency = symmetric_weighted_adjacency(self.weights).to_dense()
        torch.testing.assert_close(adjacency, adjacency.T)
        self.assertAlmostEqual(adjacency[self.graph.user_nodes["u"], self.graph.item_nodes["a"]].item(),
                               2 ** -0.5, places=6)

    def test_shared_evaluator_enforces_seen_and_string_ties(self):
        def score(user, item):
            self.assertEqual(user, "u")
            self.assertIn(item, {"10", "2"})
            return 1.0

        result = evaluate_ranker(self.split, score, include_per_user=True)
        self.assertEqual(result["per_user"][0]["target_ranks"], {"2": 2})
        self.assertEqual(result["candidate_count_min"], 2)
        for ranker in (EASE(self.graph, self.weights, 2), RP3Beta(self.graph, self.weights, .6),
                       RecencyPopularity(self.graph, self.weights)):
            self.assertEqual(evaluate_ranker(self.split, ranker.score)["target_users"], 1)

    def test_v2_deterministic_and_no_improvements_matches_original(self):
        def run(**settings):
            model = LightGCNv2(self.graph, self.config, **settings)
            checkpoints = list(model.fit_checkpoints(
                self.split.seen_items_by_user, self.history.negative_items_by_user, (1, 2)
            ))
            user_pool = model._negative_pools(self.split.seen_items_by_user)[self.graph.user_nodes["u"]]
            self.assertNotIn(self.graph.item_nodes["b"], user_pool)
            return model, checkpoints[-1][1]

        first, diagnostics = run(temperature=.2, edge_weights=self.history.matrix(.5), hard_negative_weight=.2)
        second, _ = run(temperature=.2, edge_weights=self.history.matrix(.5), hard_negative_weight=.2)
        torch.testing.assert_close(first.initial_embeddings, second.initial_embeddings, rtol=0, atol=0)
        self.assertEqual(diagnostics["hard_negative_pairs_per_epoch"], 1)
        original = LightGCN(self.graph, self.config)
        original.fit(self.split.seen_items_by_user)
        controls, _ = run()
        torch.testing.assert_close(controls.initial_embeddings, original.initial_embeddings, rtol=0, atol=0)


if __name__ == "__main__":
    unittest.main()
