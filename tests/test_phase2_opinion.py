import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import torch

from models.opinion_representation import (
    CUTOFFS, aspect_features, aspect_profiles, content_features, content_vectors, coverage, eligible_reviews,
    history_edges,
)
from models.opinion_semantic_mapping import SemanticMapper, map_terms
from models.opinion_validation import ValidationFusion
from webmining.evaluation import RankingSplit


class Phase2OpinionTests(unittest.TestCase):
    def setUp(self):
        self.cutoff = CUTOFFS["validation"]
        self.split = RankingSplit(
            name="validation", history_rows=(), targets=({"user_id": "u", "item_id": "b", "review_id": "t"},),
            positive_edges=frozenset({("u", "a")}), warm_users=frozenset({"u"}),
            warm_items=frozenset({"a", "b", "c"}), seen_items_by_user={"u": frozenset({"a"})},
            candidates_by_user={"u": ("c", "b")}, dataset_version="test_fixture", split_contract_status="passed",
            planning_gate_passed=True,
        )

    def review(self, ident, user, item, *, available=None, liked=True, text="fun combat"):
        return {
            "review_id": ident, "user_id": user, "item_id": item, "text": text,
            "timestamp": self.cutoff - 1, "available_after_utc": self.cutoff - 1,
            "text_available_after_utc": self.cutoff - 1 if available is None else available,
            "positive_interaction": liked,
        }

    def test_cutoff_and_both_target_ids_do_not_enter_profiles(self):
        a = self.review("a", "u", "a")
        b = self.review("b", "v", "b")
        leaked = [
            self.review("v_target", "v", "b"),
            self.review("t_target", "u", "c"),
            self.review("equal", "u", "c", available=self.cutoff),
            self.review("future", "u", "c", available=self.cutoff + 1),
            self.review("unknown", "u", "c", available=str(self.cutoff - 1)),
            self.review("missing", "u", "c"),
        ]
        del leaked[-1]["text_available_after_utc"]
        excluded = {"v_target", "t_target"}
        reviews = eligible_reviews([a, b, *leaked], self.cutoff, excluded)
        self.assertEqual(set(reviews), {"a", "b"})
        annotations = [
            {"review_id": r["review_id"], "aspect": "gameplay", "sentiment": "positive"}
            for r in [a, b, *leaked]
        ]
        profiles = aspect_profiles(reviews, annotations, ("gameplay",), 2)
        self.assertEqual(dict(profiles.item_counts), {"a": 1, "b": 1})
        self.assertEqual(dict(profiles.user_counts), {"u": 1, "v": 1})
        self.assertEqual(set(content_vectors(reviews, self.split.warm_items, [16])[16]), {"a", "b"})
        self.assertIn("future", eligible_reviews([leaked[3]], CUTOFFS["test"], excluded))
        self.assertNotIn("t_target", eligible_reviews(leaked, CUTOFFS["test"], excluded))

    def test_coverage_counts_candidate_pairs_and_history_handles_missing_own_text(self):
        history = [self.review("a", "v", "a"), self.review("b", "v", "b"), self.review("edge", "u", "a", text="")]
        reviews = eligible_reviews(history, self.cutoff, set())
        annotations = [
            {"review_id": review, "aspect": "gameplay", "sentiment": "positive"} for review in reviews
        ]
        profiles = aspect_profiles(reviews, annotations, ("gameplay",), 2)
        positive, negative = history_edges(history, self.cutoff, set(), 0.5)
        rows = list(aspect_features(
            self.split, profiles, positive, negative, dual=True, negative_weight=0.15, own_prior=4, own_cap=0.5,
        ))
        self.assertEqual(
            coverage(rows, "aspect_cosine_sim", self.split.candidates_by_user),
            {"users": 1, "total_users": 1, "pairs": 1, "total_pairs": 2},
        )
        self.assertTrue(all(not row["has_own_opinion"] for row in rows))
        self.assertNotIn("a", {row["item_id"] for row in rows})
        with self.assertRaises(ValueError):
            coverage(rows + rows, "aspect_cosine_sim", self.split.candidates_by_user)
        for row in rows:
            for value in row.values():
                if isinstance(value, float):
                    self.assertTrue(math.isfinite(value))
        vectors = content_vectors(reviews, self.split.warm_items, [16])[16]
        content = list(content_features(self.split, vectors, positive, negative))
        self.assertEqual([r["content_sim_neg"] for r in content], [0, 0])
        self.assertIsNone(content[0]["content_sim_pos"])
        self.assertAlmostEqual(content[1]["content_sim_pos"], 1.0)

    def test_semantic_rescue_and_exact_precedence(self):
        mapper = SemanticMapper({
            "gameplay": {"definition": "mechanic controls combat", "terms": ["sword combat"]},
            "story": {"definition": "narrative dialogue lore", "terms": ["character voice"]},
        })
        rows = [
            {"review_id": "r", "term": "combat mechanics", "categories": [], "sentiment": "positive"},
            {"review_id": "r", "term": "combat", "categories": ["story"], "sentiment": "negative"},
            {"review_id": "r", "term": "combat", "categories": ["gameplay", "story"], "sentiment": "neutral"},
        ]
        mapped, stats = map_terms(rows, mapper.similarities(rows), 0.1, mapper.aspects)
        self.assertEqual([row["aspect"] for row in mapped], ["gameplay", "story"])
        self.assertEqual((stats["rescued"], stats["exact"], stats["ambiguous"]), (1, 1, 1))

    def test_zero_dot_candidates_and_string_ties_follow_frozen_evaluator(self):
        validator = ValidationFusion(self.split)
        scores = validator.matrix(lambda user, item: 0.0)
        self.assertTrue(torch.isfinite(scores).all())
        self.assertEqual(validator.evaluate(scores)["per_user"][0]["target_ranks"], {"b": 1})
