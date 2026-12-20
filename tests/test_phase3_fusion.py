import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from models.content_lightgcn import ContentLightGCN
from models.fusion_reranker import FeatureScaler, fold_assignment, user_normalize
from models.interaction_graph import InteractionGraph
from models.lightgcn import LightGCNConfig
from models.opinion_representation import CUTOFFS
from models.weighted_history import WeightedHistory
from phase3_inputs import SETUP, prepare_content
from run_phase1_cf_experiments import sha256
from run_phase3_final_test import fit_validation_reranker, run_locked_test
from webmining.evaluation import RankingSplit


class Phase3FusionTests(unittest.TestCase):
    def test_fixed_group_folds_are_disjoint_and_order_invariant(self):
        users = [f"user-{index:03}" for index in range(565)]
        assignment = fold_assignment(users)
        other = dict(zip(reversed(users), fold_assignment(list(reversed(users))).tolist()))
        self.assertEqual(other, dict(zip(users, assignment.tolist())))
        for fold in range(5):
            train = {user for user, group in zip(users, assignment.tolist()) if group != fold}
            held = {user for user, group in zip(users, assignment.tolist()) if group == fold}
            self.assertFalse(train & held)
            self.assertEqual((len(train), len(held)), (452, 113))

    def test_scaler_ignores_held_users_and_normalization_handles_constants(self):
        train = torch.tensor([True, False])
        values = torch.tensor([[1.0, 3.0], [1000.0, 2000.0]])
        fit = FeatureScaler.fit({"pop": values}, ("pop",), train)
        self.assertEqual(fit.statistics["pop"], (2.0, 1.0))
        shifted = torch.tensor([[1.0, 3.0], [-999.0, -999.0]])
        self.assertEqual(fit, FeatureScaler.fit({"pop": shifted}, ("pop",), train))
        rows = torch.tensor([[5.0, 5.0, float("nan")], [2.0, 1.0, 2.0]])
        for mode in ("zscore", "percentile"):
            normal = user_normalize(rows, mode)
            self.assertTrue(torch.isfinite(normal).all())
            self.assertEqual(normal[0].tolist(), [0.0, 0.0, 0.0])
            self.assertEqual(float(normal[1, 0]), float(normal[1, 2]))
            self.assertGreater(float(normal[1, 0]), float(normal[1, 1]))

    def test_refit_filters_late_text_and_rejects_late_graph_edges(self):
        cutoff = CUTOFFS["test"]

        def row(id_, item, event, text_time):
            return {
                "review_id": id_, "item_id": item, "user_id": "u", "positive_interaction": True,
                "timestamp": event, "available_after_utc": event, "text_available_after_utc": text_time,
                "text": "useful game mechanics",
            }

        rows = (
            row("safe", "a", cutoff - 2, cutoff - 1),
            row("same_time", "b", cutoff - 2, cutoff),
            row("future", "c", cutoff + 1, cutoff + 1),
            row("validation_target", "d", cutoff - 2, cutoff - 2),
        )
        split = RankingSplit(
            name="test", history_rows=rows, targets=(), positive_edges=frozenset(("u", item) for item in "abcd"),
            warm_users=frozenset({"u"}), warm_items=frozenset("abcd"), seen_items_by_user={"u": frozenset("abcd")},
            candidates_by_user={}, dataset_version="synthetic", split_contract_status="passed", planning_gate_passed=True,
        )
        eligible, vectors, positives, _ = prepare_content(split, SETUP, {"validation_target"})
        self.assertEqual(set(eligible), {"safe"})
        self.assertEqual(set(vectors), {"a"})
        self.assertEqual(set(positives["u"]), {"a", "b"})
        with self.assertRaisesRegex(ValueError, "crosses the cutoff"):
            WeightedHistory.from_split(split, cutoff)

    def test_fit_uses_only_validation_training_artifact(self):
        from models.fusion_reranker import CF_RANKING, CF_SCALAR

        values = torch.tensor([[2.0, 0.1], [0.1, 3.0]], dtype=torch.float64)
        fields = list(CF_RANKING + CF_SCALAR)
        raw = {name: values for name in fields}
        target = torch.tensor([0, 1])
        with TemporaryDirectory() as temp:
            path = Path(temp) / "validation_training_features.pt"
            torch.save({
                "users": ["u", "v"], "items": [["1", "2"], ["1", "2"]], "raw": raw,
                "valid": torch.ones((2, 2), dtype=torch.bool), "targets": target,
            }, path)
            locked = {
                "validation_features_sha256": sha256(path), "validation": {"users": 2},
                "best_reranker_config": {
                    "family": "linear", "normalization": "zscore", "ablation": "cf", "ppr": False, "l2": 0.3,
                },
                "feature_names": fields, "best_reranker_rounds": None,
            }
            with patch("run_phase3_final_test.load_ranking_split", side_effect=AssertionError("Test loader called")):
                model, scaler = fit_validation_reranker(locked, path)
            self.assertTrue(torch.isfinite(model).all())
            self.assertEqual(len(scaler.statistics), len(CF_SCALAR))

    def test_test_loading_occurs_only_after_reranker_fit(self):
        calls = []

        def fit(*_args):
            calls.append("fit-validation")
            return object()

        def load(*_args):
            calls.append("load-test")
            raise LookupError("Stop before any reading of test targets")

        locked = {"winner": "linear/full", "best_reranker": "linear/full"}
        with TemporaryDirectory() as temp:
            with patch("run_phase3_final_test.fit_validation_reranker", side_effect=fit):
                with patch("run_phase3_final_test.load_ranking_split", side_effect=load):
                    with self.assertRaises(LookupError):
                        run_locked_test(locked, Path(temp), "test-fixture")
        self.assertEqual(calls, ["fit-validation", "load-test"])

    def test_content_lightgcn_has_repeatable_inference_and_learnable_projection(self):
        graph = InteractionGraph({("u", "a"), ("v", "b")})
        config = LightGCNConfig(4, 1, 1, 2, 0.01, 0.001, 2026)
        model = ContentLightGCN(
            graph, config, torch.eye(2), scale=0.25, dropout=0.5, projection_l2=0.01,
            hard_negative_weight=0.2, hard_negative_margin=0.2,
        )
        initial = model.projection.weight.detach().clone()
        list(model.fit_checkpoints({"u": {"a"}, "v": {"b"}}, {}, (1,)))
        self.assertFalse(torch.equal(model.projection.weight, initial))
        seen = model.make_scorer()("u", "b")
        self.assertTrue(math.isfinite(seen))
        self.assertEqual(seen, model.make_scorer()("u", "b"))
