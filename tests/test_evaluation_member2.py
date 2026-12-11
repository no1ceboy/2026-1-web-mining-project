import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from audit_history_quality import build_audit  # noqa: E402
from register_evaluation_manifest import register_manifest  # noqa: E402
from webmining.evaluation import (  # noqa: E402
    DataContractError,
    evaluate_popularity,
    load_ranking_split,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    content = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(content, encoding="utf-8")


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _build_synthetic_dataset(dataset_dir: Path) -> dict[str, str]:
    user_a = "a" * 64
    user_b = "b" * 64
    train_rows = [
        {"review_id": "1", "user_id": user_a, "item_id": "10", "timestamp": 1672531200, "positive_interaction": True, "source_feedback": True, "text": "Good"},
        {"review_id": "2", "user_id": user_a, "item_id": "20", "timestamp": 1672617600, "positive_interaction": True, "source_feedback": True, "text": "Great"},
        {"review_id": "3", "user_id": user_b, "item_id": "20", "timestamp": 1672704000, "positive_interaction": True, "source_feedback": True, "text": "Nice"},
        {"review_id": "4", "user_id": user_b, "item_id": "30", "timestamp": 1672790400, "positive_interaction": True, "source_feedback": True, "text": "Solid"},
    ]
    val_targets = [
        {"review_id": "5", "user_id": user_a, "item_id": "30", "candidate_count": 1},
        {"review_id": "6", "user_id": user_b, "item_id": "10", "candidate_count": 1},
    ]
    seen_val = [
        {"user_id": user_a, "item_ids": ["10", "20"]},
        {"user_id": user_b, "item_ids": ["20", "30"]},
    ]
    refit_rows = train_rows + [
        {"review_id": "5", "user_id": user_a, "item_id": "30", "timestamp": 1704153600, "positive_interaction": True, "source_feedback": True, "text": "Good"},
        {"review_id": "7", "user_id": user_a, "item_id": "40", "timestamp": 1704240000, "positive_interaction": True, "source_feedback": True, "text": "Fun"},
    ]
    test_targets = [
        {"review_id": "8", "user_id": user_b, "item_id": "40", "candidate_count": 2},
    ]
    seen_test = [
        {"user_id": user_a, "item_ids": ["10", "20", "30", "40"]},
        {"user_id": user_b, "item_ids": ["20", "30"]},
    ]
    cohort_rows = refit_rows + [
        {"review_id": "6", "user_id": user_b, "item_id": "10", "timestamp": 1704326400, "positive_interaction": True, "source_feedback": True, "text": "Good"},
        {"review_id": "8", "user_id": user_b, "item_id": "40", "timestamp": 1735776000, "positive_interaction": True, "source_feedback": True, "text": "Fun"},
    ]
    quality_rows = [
        {
            "review_id": row["review_id"],
            "detected_language": "english",
            "opinion_text_eligible": True,
            "available_before_validation_cutoff": row["timestamp"] < 1704067200,
            "available_before_test_cutoff": row["timestamp"] < 1735689600,
        }
        for row in cohort_rows
    ]
    opinion_train = [
        {
            "review_id": "1",
            "user_id": user_a,
            "item_id": "10",
            "timestamp": 1672531200,
            "positive_interaction": True,
            "text": "Good gameplay mechanics and responsive controls for everyone.",
        }
    ]
    opinion_refit = opinion_train + [
        {
            "review_id": "7",
            "user_id": user_a,
            "item_id": "40",
            "timestamp": 1704240000,
            "positive_interaction": True,
            "text": "Fun co-op missions and solid soundtrack throughout.",
        }
    ]

    files = {
        "train_reviews.jsonl": train_rows,
        "validation_targets.jsonl": val_targets,
        "seen_items_before_validation.jsonl": seen_val,
        "refit_reviews.jsonl": refit_rows,
        "test_targets.jsonl": test_targets,
        "seen_items_before_test.jsonl": seen_test,
        "cohort_reviews.jsonl": cohort_rows,
        "review_quality.jsonl": quality_rows,
        "opinion_train_candidates.jsonl": opinion_train,
        "opinion_refit_candidates.jsonl": opinion_refit,
    }
    hashes: dict[str, str] = {}
    for name, rows in files.items():
        path = dataset_dir / name
        _write_jsonl(path, rows)
        hashes[name] = _sha256(path)

    _write_json(
        dataset_dir / "split_manifest.json",
        {
            "status": "proposed_sampling_contract_requires_evaluation_owner_review",
            "settings": {"dataset_version": "synthetic_v1"},
            "data_files_sha256": {
                k: hashes[k]
                for k in (
                    "train_reviews.jsonl",
                    "validation_targets.jsonl",
                    "seen_items_before_validation.jsonl",
                    "refit_reviews.jsonl",
                    "test_targets.jsonl",
                    "seen_items_before_test.jsonl",
                )
            },
        },
    )
    _write_json(
        dataset_dir / "sampling_audit.json",
        {"dataset_version": "synthetic_v1", "planning_gate_passed": False},
    )
    _write_json(
        dataset_dir / "sampling_manifest.json",
        {"settings": {"dataset_version": "synthetic_v1"}},
    )
    return hashes


class Member2EvaluationTests(unittest.TestCase):
    def test_evaluation_manifest_overrides_legacy_gate_and_verifies_hashes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dataset = root / "dataset"
            dataset.mkdir()
            hashes = _build_synthetic_dataset(dataset)

            default_split = load_ranking_split(dataset, "validation")
            self.assertFalse(default_split.planning_gate_passed)
            self.assertIsNone(default_split.evaluation_version)

            manifest_path = root / "evaluation_manifest.json"
            _write_json(
                manifest_path,
                {
                    "evaluation_version": "eval_synthetic_v1",
                    "status": "provisional_team_plan_pending_human_source_check_and_owner_signoff",
                    "source_split_sha256": _sha256(dataset / "split_manifest.json"),
                    "data_files_sha256": hashes,
                    "team_plan_gate": {"passed": True},
                },
            )
            approved_split = load_ranking_split(
                dataset, "validation", evaluation_manifest=manifest_path
            )
            self.assertTrue(approved_split.planning_gate_passed)
            self.assertEqual(approved_split.evaluation_version, "eval_synthetic_v1")
            self.assertEqual(approved_split.evaluation_manifest_sha256, _sha256(manifest_path))

            # Tamper with an extra manifest-protected file (opinion_train_candidates.jsonl)
            (dataset / "opinion_train_candidates.jsonl").write_text("{}\n", encoding="utf-8")
            with self.assertRaises(DataContractError):
                load_ranking_split(dataset, "validation", evaluation_manifest=manifest_path)

    def test_evaluate_popularity_include_per_user_matches_macro_averages(self):
        with tempfile.TemporaryDirectory() as folder:
            dataset = Path(folder) / "dataset"
            dataset.mkdir()
            _build_synthetic_dataset(dataset)

            split = load_ranking_split(dataset, "validation")
            res = evaluate_popularity(split, ks=(1, 2), include_per_user=True)
            self.assertIn("per_user", res)
            self.assertEqual(len(res["per_user"]), 2)
            for k in (1, 2):
                mean_r = sum(u[f"recall_at_{k}"] for u in res["per_user"]) / len(res["per_user"])
                mean_n = sum(u[f"ndcg_at_{k}"] for u in res["per_user"]) / len(res["per_user"])
                self.assertAlmostEqual(res["metrics"][f"recall_at_{k}"], mean_r)
                self.assertAlmostEqual(res["metrics"][f"ndcg_at_{k}"], mean_n)
            for entry in res["per_user"]:
                self.assertIn("target_ranks", entry)
                self.assertEqual(entry["candidate_count"], 1)

    def test_audit_history_quality_output_dir_leaves_dataset_untouched(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dataset = root / "dataset"
            out_dir = root / "audit_out"
            dataset.mkdir()
            _build_synthetic_dataset(dataset)

            audit = build_audit(dataset)
            self.assertEqual(audit["checks"]["opinion_refit_candidates"], 2)
            self.assertTrue(audit["checks"]["opinion_refit_candidate_quality_flags_consistent"])

            before_files = {p.name: _sha256(p) for p in dataset.iterdir()}
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts/audit_history_quality.py"),
                    "--dataset-dir",
                    str(dataset),
                    "--output-dir",
                    str(out_dir),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            after_files = {p.name: _sha256(p) for p in dataset.iterdir()}
            self.assertEqual(before_files, after_files)
            self.assertFalse((dataset / "text_quality_audit.json").exists())
            self.assertTrue((out_dir / "text_quality_audit.json").is_file())
            self.assertTrue((out_dir / "text_quality_audit.md").is_file())

    def test_register_evaluation_manifest_on_handoff_snapshot(self):
        handoff_dir = ROOT / "outputs/steam_history_team_handoff_20261209"
        with tempfile.TemporaryDirectory() as folder:
            out_manifest = Path(folder) / "evaluation_manifest.json"
            manifest = register_manifest(
                handoff_dir, out_manifest, "eval_test_handoff_v1"
            )
            self.assertTrue(out_manifest.is_file())
            self.assertTrue(manifest["team_plan_gate"]["passed"])
            self.assertEqual(manifest["human_verification_status"]["source_spotcheck_completed_rows"], 0)
            self.assertEqual(manifest["human_verification_status"]["owner_signoff"], "pending")
            self.assertEqual(manifest["opinion_handoff"]["validation"]["rows"], 1308)
            self.assertEqual(manifest["opinion_handoff"]["test"]["rows"], 1704)

    def test_register_evaluation_manifest_on_reserve_snapshot(self):
        reserve_dir = ROOT / "outputs/steam_history_reserve_handoff_20261209"
        with tempfile.TemporaryDirectory() as folder:
            out_manifest = Path(folder) / "evaluation_manifest.json"
            manifest = register_manifest(
                reserve_dir, out_manifest, "eval_test_reserve_v1"
            )
            self.assertTrue(out_manifest.is_file())
            self.assertTrue(manifest["team_plan_gate"]["passed"])
            self.assertEqual(manifest["team_plan_gate"]["actual_cohort_users"], 1347)
            self.assertEqual(manifest["team_plan_gate"]["actual_validation_users"], 565)
            self.assertEqual(manifest["team_plan_gate"]["actual_test_users"], 406)
            self.assertEqual(manifest["human_verification_status"]["source_spotcheck_completed_rows"], 0)
            self.assertEqual(manifest["human_verification_status"]["owner_signoff"], "pending")
            self.assertEqual(manifest["opinion_handoff"]["validation"]["rows"], 1423)
            self.assertEqual(manifest["opinion_handoff"]["test"]["rows"], 1847)


if __name__ == "__main__":
    unittest.main()
