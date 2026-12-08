import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_history_dataset import build, dump_rows, historical_view
from steam_crawler import read_jsonl, write_json
from verify_history_dataset import graph_stats, verify
from publish_history_snapshot import publish
from steam_crawler import ROOT
from test_history_dataset import APPS, SETTINGS, historical_rows, row


class PostCollectionTests(unittest.TestCase):
    def test_graph_label_remains_but_unavailable_text_is_masked(self):
        original = row(1, "a", 570, "2023-01-01")
        original["text_available_after_utc"] = 200
        view = historical_view([original], 100)[0]
        self.assertTrue(view["positive_interaction"])
        self.assertEqual((view["text"], view["title"]), ("", ""))
        self.assertEqual(original["text"], "Good game.")

    def fixture(self, output):
        records = historical_rows() + [row(7, "a", 105600, "2026-09-10")]
        dump_rows(output / "discovered_reviews.jsonl", records)
        write_json(output / "sampling_manifest.json", {
            "settings": SETTINGS, "status": "paused_profile_budget", "record_count": len(records),
            "apps": [{**app, "metadata_status": "verified_existing_audit"} for app in APPS],
            "data_sha256": hashlib.sha256((output / "discovered_reviews.jsonl").read_bytes()).hexdigest(),
            "profiles": {user * 64: {"status": "complete"} for user in ["a", "b"]}})
        write_json(output / "seed_manifest.json", {"seeds": [
            {"user_id": "a" * 64, "seed_review_id": "1"},
            {"user_id": "b" * 64, "seed_review_id": "4"}]})
        build(output)

    def test_valid_build_passes_and_injected_target_is_rejected_even_with_new_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            self.fixture(output)
            self.assertTrue(verify(output)["integrity_passed"])
            targets = read_jsonl(output / "validation_targets.jsonl")
            self.assertEqual(len(targets), 1)
            targets[0]["candidate_count"] += 1
            dump_rows(output / "validation_targets.jsonl", targets)
            manifest = json.loads((output / "split_manifest.json").read_text(encoding="utf-8"))
            manifest["data_files_sha256"]["validation_targets.jsonl"] = hashlib.sha256((output / "validation_targets.jsonl").read_bytes()).hexdigest()
            write_json(output / "split_manifest.json", manifest)
            report = verify(output)
            self.assertFalse(report["integrity_passed"])
            self.assertIn("Candidate mismatch in validation", report["errors"])

    def test_adjacency_graph_counts_separate_components_and_ignores_negatives(self):
        records = [row(1, "a", 1, "2023-01-01"), row(2, "a", 2, "2023-01-01"),
                   row(3, "b", 3, "2023-01-01"), row(4, "b", 1, "2023-01-01", positive=False)]
        stats = graph_stats(records)
        self.assertEqual(stats["components"], 2)
        self.assertEqual(stats["largest_component"], {"users": 1, "items": 2, "edges": 2})

    def test_published_snapshot_survives_live_changes_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            source, destination = Path(directory) / "live", Path(directory) / "frozen"
            source.mkdir()
            self.fixture(source)
            (source / "sampling_requests.jsonl").write_text("", encoding="utf-8")
            (source / "community_robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
            publish(source, destination)
            frozen = (destination / "discovered_reviews.jsonl").read_bytes()
            (source / "discovered_reviews.jsonl").write_text("changed live data", encoding="utf-8")
            self.assertEqual((destination / "discovered_reviews.jsonl").read_bytes(), frozen)
            frozen_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in destination.iterdir() if path.is_file()}
            self.assertTrue(verify(destination)["integrity_passed"])
            self.assertEqual(frozen_hashes, {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in destination.iterdir() if path.is_file()})
            with self.assertRaises(FileExistsError):
                publish(source, destination)


if __name__ == "__main__":
    unittest.main()
