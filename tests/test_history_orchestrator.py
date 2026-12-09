import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_history_orchestrator as controller
from collection_control import register_joint_goals, target_progress, keep_system_awake
from steam_crawler import write_json


class OrchestratorTests(unittest.TestCase):
    def fixture(self, output, profile_cap=10):
        output.mkdir()
        settings = {"target_cohort_users": 2, "target_cohort_reviews": 5,
                    "max_profile_users": profile_cap, "max_http_attempts": 100}
        manifest = {"settings": settings, "profiles": {"a": {}, "b": {}},
                    "status": "paused_profile_budget", "record_count": 4,
                    "synthetic_users": 2, "synthetic_reviews": 4}
        register_joint_goals(manifest)
        write_json(output / "sampling_manifest.json", manifest)
        return settings

    def checked_fixture(self, source, destination):
        m = controller.read_object(source / "sampling_manifest.json")
        destination.mkdir(exist_ok=True)
        return {"selected_users": m["synthetic_users"], "selected_reviews": m["synthetic_reviews"],
                "validation": {"eligible_target_users": 0}, "test": {"eligible_target_users": 0},
                "planning_gate_passed": False}

    def test_requires_both_targets_and_completed_restart_makes_no_extra_requests(self):
        with tempfile.TemporaryDirectory() as folder:
            source, snapshots = Path(folder) / "source", Path(folder) / "snapshots"
            settings = self.fixture(source)

            def collect(*args, **kwargs):
                m = controller.read_object(source / "sampling_manifest.json")
                m.update(synthetic_users=3, synthetic_reviews=6, record_count=6)
                m["profiles"]["c"] = {}
                write_json(source / "sampling_manifest.json", m)

            with patch.object(controller, "load_settings", return_value=(settings, {}, [])), \
                    patch.object(controller, "checked_snapshot", side_effect=self.checked_fixture), \
                    patch.object(controller, "run", side_effect=collect) as running:
                result = controller.run_controller("unused", source, snapshots, "2099-01-01T00:00:00Z", prevent_idle_sleep=False)
                self.assertEqual(result["status"], "completed")
                self.assertEqual((result["users"], result["retained_reviews"]), (3, 6))
                self.assertEqual(running.call_count, 1)
                again = controller.run_controller("unused", source, snapshots, "2099-01-01T00:00:00Z", prevent_idle_sleep=False)
                self.assertEqual(again["status"], "completed")
                self.assertEqual(running.call_count, 1)

    def test_profile_limit_is_a_reported_shortfall_not_completion(self):
        with tempfile.TemporaryDirectory() as folder:
            source, snapshots = Path(folder) / "source", Path(folder) / "snapshots"
            settings = self.fixture(source, profile_cap=2)
            with patch.object(controller, "load_settings", return_value=(settings, {}, [])), \
                    patch.object(controller, "checked_snapshot", side_effect=self.checked_fixture), \
                    patch.object(controller, "run") as running:
                result = controller.run_controller("unused", source, snapshots, "2099-01-01T00:00:00Z", prevent_idle_sleep=False)
                self.assertEqual(result["status"], "profile_limit_reached")
                self.assertFalse(result["both_targets_met"])
                running.assert_not_called()
                self.assertFalse((source / "collection_complete.json").exists())

    def test_integrity_failure_never_marks_collection_complete(self):
        with tempfile.TemporaryDirectory() as folder:
            source, snapshots = Path(folder) / "source", Path(folder) / "snapshots"
            settings = self.fixture(source)
            with patch.object(controller, "load_settings", return_value=(settings, {}, [])), \
                    patch.object(controller, "checked_snapshot", side_effect=ValueError("synthetic integrity failure")), \
                    patch.object(controller, "run") as running:
                with self.assertRaises(ValueError):
                    controller.run_controller("unused", source, snapshots, "2099-01-01T00:00:00Z", prevent_idle_sleep=False)
                running.assert_not_called()
                self.assertEqual(controller.read_object(source / "orchestration_state.json")["status"], "failed")
                self.assertFalse((source / "collection_complete.json").exists())

    def test_deadline_blocks_requests_even_when_targets_are_unmet(self):
        with tempfile.TemporaryDirectory() as folder:
            source, snapshots = Path(folder) / "source", Path(folder) / "snapshots"
            settings = self.fixture(source)
            with patch.object(controller, "load_settings", return_value=(settings, {}, [])), \
                    patch.object(controller, "checked_snapshot", side_effect=self.checked_fixture), \
                    patch.object(controller, "run") as running:
                result = controller.run_controller("unused", source, snapshots, "2000-01-01T00:00:00Z", prevent_idle_sleep=False)
                self.assertEqual(result["status"], "deadline_reached")
                running.assert_not_called()

    def test_review_target_alone_is_not_completion(self):
        self.assertFalse(target_progress({"selected_users": 1, "selected_reviews": 10}, {"target_cohort_users": 2, "target_cohort_reviews": 5})["both_targets_met"])

    def test_owner_retirement_blocks_controller_and_sampler_before_requests(self):
        import steam_history_sampler as sampler
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            self.fixture(source)
            write_json(source / "collection_scope.json", {"active_plan": "team-original-v1", "expanded_collection_authorized": False})
            with patch.object(controller, "load_settings") as controller_settings, patch.object(sampler, "load_settings") as sampler_settings:
                with self.assertRaisesRegex(ValueError, "retired"):
                    controller.run_controller("unused", source, Path(folder) / "snapshots", "2099-01-01T00:00:00Z")
                with self.assertRaisesRegex(ValueError, "retired"):
                    sampler.run("unused", source, 1)
                controller_settings.assert_not_called()
                sampler_settings.assert_not_called()

    def test_second_controller_cannot_take_the_same_lease(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            settings = self.fixture(source)
            with patch.object(controller, "load_settings", return_value=(settings, {}, [])), controller.output_lock(source / ".orchestrator"):
                with self.assertRaises(RuntimeError):
                    controller.run_controller("unused", source, Path(folder) / "snapshots", "2099-01-01T00:00:00Z", prevent_idle_sleep=False)

    def test_changed_source_config_is_rejected_before_requests(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            settings = {**self.fixture(source), "target_cohort_users": 1}
            with patch.object(controller, "load_settings", return_value=(settings, {}, [])), patch.object(controller, "run") as running:
                with self.assertRaises(ValueError):
                    controller.run_controller("unused", source, Path(folder) / "snapshots", "2099-01-01T00:00:00Z", prevent_idle_sleep=False)
                running.assert_not_called()

    def test_awake_request_is_restored_when_work_raises(self):
        with patch("collection_control.os.name", "nt"), patch("collection_control.ctypes.WinDLL", create=True) as library:
            function = library.return_value.SetThreadExecutionState
            function.return_value = 0x80000000
            with self.assertRaises(RuntimeError):
                with keep_system_awake():
                    raise RuntimeError("synthetic work failure")
            self.assertEqual([call.args[0] for call in function.call_args_list], [0x80000001, 0x80000000])


if __name__ == "__main__":
    unittest.main()
