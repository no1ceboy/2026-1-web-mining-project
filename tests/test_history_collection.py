import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import steam_history_sampler as sampler
from steam_crawler import FetchError, ROOT, read_jsonl

SETTINGS = json.loads((ROOT / "configs/steam_history_sampling_v3.json").read_text(encoding="utf-8"))


def review(number, user=1):
    return {"recommendationid": str(number), "author": {"steamid": str(10**16 + user)},
            "timestamp_created": sampler.epoch("2023-05-01T01:00:00Z"),
            "timestamp_updated": sampler.epoch("2023-05-01T01:00:00Z"), "voted_up": True}


def profile_html(number, repeated=False):
    box = lambda app, rid: f'''<div class="review_box"><div class="leftcol"><a href="/app/{app}">game</a></div>
    <div class="vote_header"><div class="title">Recommended</div></div><div class="content">Good game.</div>
    <div class="posted">Posted 1 May, 2023.</div><a id="RecommendationVoteUpBtn{rid}"></a></div>'''
    result = box(1, number)
    if repeated:
        result += box(999, 999) + '<div class="workshopBrowsePagingInfo">Showing 1-2 of 4 entries</div><div class="workshopBrowsePagingControls"><a href="?p=2">Next</a></div>'
    else:
        result += '<div class="workshopBrowsePagingInfo">Showing 1-1 of 1 entries</div>'
    return result


class SeedPagingTests(unittest.TestCase):
    def test_collection_deadline_prevents_any_new_public_request(self):
        settings, config, _ = sampler.load_settings(ROOT / "configs/steam_history_sampling_v3.json")
        with tempfile.TemporaryDirectory() as directory:
            client = sampler.HistoryClient(config, Path(directory) / "requests.jsonl", settings)
            client.stop_at_epoch = 1
            with patch("urllib.request.urlopen") as opening:
                with self.assertRaises(sampler.CollectionDeadline):
                    client.get("https://steamcommunity.com/robots.txt", "community_robots")
                opening.assert_not_called()

    def test_cursor_resume_and_replay_deduplication(self):
        state = {"seed_app_index": 0, "seed_records_seen": 0, "seed_records_excluded_after_edit": 0, "seeds": {}}
        apps = [{"app_id": 1, "game": "Test"}]
        settings = {**SETTINGS, "seed_pages_per_game": 2}
        calls = []

        class Client:
            fail = True

            def fetch(self, params):
                calls.append(params["cursor"])
                if params["cursor"] == "*":
                    return {"reviews": [review(1)], "cursor": "next"}
                if self.fail:
                    raise FetchError("synthetic interruption")
                return {"reviews": [review(1), review(2, 2)], "cursor": "end"}

        client = Client()
        saves = []
        with self.assertRaises(FetchError):
            sampler.discover_seeds(state, apps, settings, client, lambda: saves.append(copy.deepcopy(state)))
        self.assertEqual(state["seed_progress"]["1"]["cursor"], "next")
        self.assertEqual(len(saves), 1)
        client.fail = False
        sampler.discover_seeds(state, apps, settings, client, lambda: saves.append(copy.deepcopy(state)))
        self.assertEqual(calls, ["*", "next", "next"])
        self.assertEqual(len(state["seeds"]), 2)
        first = state["seeds"][hashlib.sha256(str(10**16 + 1).encode()).hexdigest()]
        self.assertEqual(len(first["training_seed_reviews"]), 1)
        self.assertEqual(state["seed_app_index"], 1)


@unittest.skipUnless(os.name == "nt", "Windows encrypted resume state")
class CollectionResumeTests(unittest.TestCase):
    def execute(self, directory, repeated=False, limit=1, target=10, joint=False):
        settings = {**SETTINGS, "dataset_version": "synthetic-resume", "seed_pages_per_game": 1,
                    "target_cohort_users": target, "max_profile_users": 10,
                    "minimum_positive_training_games": 1}
        config = {"request_interval_seconds": 1, "timeout_seconds": 1, "max_retries": 0, "backoff_seconds": 1}
        apps = [{"app_id": 1, "game": "Test", "metadata_status": "verified_existing_audit"}]
        calls = []

        class Client:
            def __init__(self, *args):
                pass

            def fetch(self, params):
                return {"reviews": [review(1)] if repeated else [review(1), review(2, 2)], "cursor": "end"}

            def check_robots(self):
                return "User-agent: *\nAllow: /\n"

            def profile(self, steam_id, user_hash, page):
                calls.append((steam_id, page))
                return profile_html(int(steam_id) - 10**16, repeated)

        output = Path(directory) / "output"
        with patch.object(sampler, "load_settings", return_value=(settings, config, apps)), \
                patch.object(sampler, "HistoryClient", Client), \
                patch.dict(os.environ, {"LOCALAPPDATA": str(Path(directory) / "private")}):
            result = sampler.run("unused", output, max_profiles_per_run=limit, joint_goals=joint)
        return result, output, calls

    def test_resume_uses_public_progress_without_rewriting_private_lookup_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            result, output, calls = self.execute(directory)
            self.assertEqual(result["status"], "paused_profile_budget")
            self.assertEqual(len(calls), 1)
            private_path = next((Path(directory) / "private/WebMining/private_sampling").glob("*.dpapi"))
            private = json.loads(sampler.dpapi(private_path.read_bytes(), decrypt=True))
            self.assertEqual(private["profiles"], {})
            result, _, calls = self.execute(directory)
            self.assertEqual(len(calls), 1)
            self.assertEqual(len(result["profiles"]), 2)
            self.assertEqual(len(read_jsonl(output / "discovered_reviews.jsonl")), 2)

    def test_repeated_source_page_cannot_be_declared_complete(self):
        with tempfile.TemporaryDirectory() as directory:
            result, output, calls = self.execute(directory, repeated=True)
            profile = next(iter(result["profiles"].values()))
            self.assertEqual(profile["status"], "incomplete_pagination_overlap")
            self.assertFalse(profile["train_eligible"])
            self.assertEqual(len(calls), 2)
            self.assertEqual(len(read_jsonl(output / "discovered_reviews.jsonl")), 1)

    def test_output_lock_rejects_second_writer_and_releases(self):
        with tempfile.TemporaryDirectory() as directory:
            with sampler.output_lock(directory):
                with self.assertRaises(RuntimeError):
                    with sampler.output_lock(directory):
                        pass
            with sampler.output_lock(directory):
                pass

    def test_joint_policy_does_not_stop_when_only_user_target_is_met(self):
        with tempfile.TemporaryDirectory() as directory:
            result, output, calls = self.execute(directory, limit=2, target=1, joint=True)
            self.assertEqual(len(calls), 2)
            self.assertEqual(sum(p["train_eligible"] for p in result["profiles"].values()), 2)
            self.assertNotEqual(result["status"], "training_cohort_target_reached")
            from build_history_dataset import build
            self.assertEqual(build(output)["selected_users"], 2)

    def test_registration_checkpoint_makes_no_network_request(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(sampler, "discover_seeds", side_effect=AssertionError("Network phase must not start")):
            result, output, calls = self.execute(directory, limit=0, target=1, joint=True)
            self.assertEqual(calls, [])
            self.assertEqual(result["collection_completion_policy"]["minimum_users"], 1)


if __name__ == "__main__":
    unittest.main()
