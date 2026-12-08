import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_history_dataset import build, dump_rows
from public_privacy_export import VERSION, prepare_public_copy, redact_text
from steam_crawler import read_jsonl, write_json
import test_history_verification as verification_fixture
from verify_history_dataset import verify


class PublicPrivacyTests(unittest.TestCase):
    def test_profile_and_standalone_id_are_masked_without_eating_next_words(self):
        synthetic = "765611" + "0" * 11
        text = "Gameplay is great. https://steamcommunity.com/profiles/" + synthetic + "/ Steam ID: " + synthetic + " story is poor."
        public, counts = redact_text(text)
        self.assertNotIn(synthetic, public)
        self.assertIn("Gameplay is great.", public)
        self.assertIn("story is poor.", public)
        self.assertEqual(counts, {"profile_urls": 1, "standalone_steam_ids": 1})
        vanity, _ = redact_text('https://STEAMCOMMUNITY.com/id/synthetic-account/ "next clause"')
        self.assertEqual(vanity, '[REDACTED_STEAM_PROFILE] "next clause"')

    def test_transformation_preserves_interactions_and_binds_original_and_public_hashes(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            verification_fixture.PostCollectionTests().fixture(output)
            rows = read_jsonl(output / "discovered_reviews.jsonl")
            rows[0]["text"] = "Great gameplay. https://steamcommunity.com/profiles/" + "765611" + "0" * 11 + "/"
            original = json.loads(json.dumps(rows))
            dump_rows(output / "discovered_reviews.jsonl", rows)
            manifest = json.loads((output / "sampling_manifest.json").read_text(encoding="utf-8"))
            original_sha = hashlib.sha256((output / "discovered_reviews.jsonl").read_bytes()).hexdigest()
            manifest["data_sha256"] = original_sha
            write_json(output / "sampling_manifest.json", manifest)
            with patch("public_privacy_export.archive_source", return_value="synthetic-private-archive") as archiving:
                proof = prepare_public_copy(output)
                self.assertEqual(archiving.call_count, 1)
                self.assertIn(b"steamcommunity.com/profiles/", archiving.call_args.args[0])
            public_rows = read_jsonl(output / "discovered_reviews.jsonl")
            self.assertEqual(proof["version"], VERSION)
            self.assertEqual(proof["changed_reviews"], 1)
            self.assertEqual(proof["source_data_sha256"], original_sha)
            for before, after in zip(original, public_rows):
                self.assertEqual({k: v for k, v in before.items() if k not in {"text", "title"}},
                                 {k: v for k, v in after.items() if k not in {"text", "title"}})
            self.assertIn("[REDACTED_STEAM_PROFILE]", public_rows[0]["text"])
            build(output)
            self.assertTrue(verify(output)["integrity_passed"])

    def test_failed_private_archive_leaves_original_copy_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            verification_fixture.PostCollectionTests().fixture(output)
            rows = read_jsonl(output / "discovered_reviews.jsonl")
            rows[0]["text"] = "Steam profile: https://steamcommunity.com/id/synthetic-account/"
            dump_rows(output / "discovered_reviews.jsonl", rows)
            manifest = json.loads((output / "sampling_manifest.json").read_text(encoding="utf-8"))
            manifest["data_sha256"] = hashlib.sha256((output / "discovered_reviews.jsonl").read_bytes()).hexdigest()
            write_json(output / "sampling_manifest.json", manifest)
            source_before = (output / "discovered_reviews.jsonl").read_bytes()
            manifest_before = (output / "sampling_manifest.json").read_bytes()
            with patch("public_privacy_export.archive_source", side_effect=OSError("synthetic archive failure")):
                with self.assertRaises(OSError):
                    prepare_public_copy(output)
            self.assertEqual((output / "discovered_reviews.jsonl").read_bytes(), source_before)
            self.assertEqual((output / "sampling_manifest.json").read_bytes(), manifest_before)
            self.assertFalse((output / "privacy_transform_manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
