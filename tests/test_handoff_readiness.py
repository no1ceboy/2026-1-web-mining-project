import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_team_handoff import audit
from steam_crawler import read_jsonl, write_json
from build_history_dataset import dump_rows
from verify_history_dataset import verify
from verify_source_spotcheck import compare_record, parse_review_page
import test_history_verification as fixtures


DOCUMENT = '''<a class="game_capsule" href="https://store.steampowered.com/app/10/">game</a>
<div class="ratingSummary">Recommended</div>
<div class="recommendation_date">Posted: 2 Jan, 2024 @ 3:31pm</div>
<div id="ReviewText">Great<br>combat</div>
<script>function report(){UserReview_Report('123', 'https://steamcommunity.com');}</script>'''


class SourceComparisonTests(unittest.TestCase):
    def record(self):
        return {"review_id": "123", "user_id": "a" * 64, "item_id": "10", "text": "Great combat",
                "source_feedback": True, "timestamp": 1704153600, "timestamp_updated": 1704153600,
                "timestamp_precision": "day", "edit_time_status": "not_shown_assumed_unedited"}

    def test_independent_page_identity_vote_date_and_normalized_text(self):
        result = compare_record(self.record(), parse_review_page(DOCUMENT, 2026))
        self.assertEqual(result["machine_outcome"], "pass")
        self.assertTrue(all(value == "pass" for value in result["checks"].values()))

    def test_missing_identity_is_uncertain_even_when_text_matches(self):
        observed = parse_review_page(DOCUMENT.replace("UserReview_Report", "unrelated_function"), 2026)
        self.assertEqual(compare_record(self.record(), observed)["machine_outcome"], "uncertain")

    def test_wrong_vote_and_later_edit_are_not_accepted(self):
        document = DOCUMENT.replace("Recommended", "Not Recommended").replace("3:31pm</div>", "3:31pm Updated: 5 Jan, 2024</div>")
        result = compare_record(self.record(), parse_review_page(document, 2026))
        self.assertEqual(result["machine_outcome"], "mismatch")
        self.assertEqual(result["checks"]["vote"], "mismatch")
        self.assertEqual(result["checks"]["date"], "mismatch")

    def test_access_page_without_review_fields_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_review_page("<html>Please sign in</html>", 2026)


class SemanticAuditTests(unittest.TestCase):
    def snapshot(self, dataset):
        write_json(dataset / "snapshot_manifest.json", {"files_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in dataset.iterdir()
            if p.is_file() and p.name != "snapshot_manifest.json"}})

    def test_valid_data_and_semantic_corruption_with_consistent_hashes(self):
        with tempfile.TemporaryDirectory() as folder:
            dataset = Path(folder) / "dataset"
            dataset.mkdir()
            fixtures.PostCollectionTests().fixture(dataset)
            self.snapshot(dataset)
            self.assertTrue(audit(dataset, Path(folder) / "audit1")["semantic_checks_passed"])
            rows = read_jsonl(dataset / "train_reviews.jsonl")
            rows[0]["text"] = "Fabricated text with valid historical metadata."
            dump_rows(dataset / "train_reviews.jsonl", rows)
            split = json.loads((dataset / "split_manifest.json").read_text(encoding="utf-8"))
            split["data_files_sha256"]["train_reviews.jsonl"] = hashlib.sha256((dataset / "train_reviews.jsonl").read_bytes()).hexdigest()
            write_json(dataset / "split_manifest.json", split)
            self.snapshot(dataset)
            self.assertTrue(verify(dataset)["integrity_passed"])
            result = audit(dataset, Path(folder) / "audit2")
            self.assertFalse(result["semantic_checks_passed"])
            self.assertIn("validation_source_fidelity_and_text_mask", result["errors"])


if __name__ == "__main__":
    unittest.main()
