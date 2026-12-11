"""Versioned completion policy and process-scoped collection lifecycle helpers."""

from contextlib import contextmanager
import ctypes
import json
import os
from pathlib import Path

from steam_crawler import utc_now

JOINT_GOALS = "minimum-users-and-retained-reviews-v1"
RESERVE_BUDGET = "fixed-profile-budget-v1"


def assert_collection_allowed(output):
    scope = Path(output) / "collection_scope.json"
    if scope.exists() and json.loads(scope.read_text(encoding="utf-8")).get("expanded_collection_authorized") is False:
        raise ValueError("Expanded collection was retired by the owner; follow the original team plan and existing handoff")


def joint_goals_enabled(manifest):
    policy = manifest.get("collection_completion_policy")
    if policy and policy.get("version") not in {JOINT_GOALS, RESERVE_BUDGET}:
        raise ValueError("Unknown collection completion policy")
    return bool(policy and policy["version"] == JOINT_GOALS)


def reserve_budget_enabled(manifest):
    joint_goals_enabled(manifest)  # Reject unknown policies consistently.
    return (manifest.get("collection_completion_policy") or {}).get("version") == RESERVE_BUDGET


def retain_all_train_eligible(manifest):
    return joint_goals_enabled(manifest) or reserve_budget_enabled(manifest)


def register_joint_goals(state):
    if reserve_budget_enabled(state):
        raise ValueError("A fixed-budget reserve cannot be converted into joint volume goals")
    if joint_goals_enabled(state):
        return
    settings = state["settings"]
    state["collection_completion_policy"] = {
        "version": JOINT_GOALS, "registered_at_utc": utc_now(),
        "minimum_users": settings["target_cohort_users"],
        "minimum_retained_reviews": settings["target_cohort_reviews"],
        "cohort_rule": "Retain every train-eligible complete user in the fixed discovery priority prefix; the user target is a minimum, not a cap.",
        "stopping_rule": "Check both minima only after an integrity-verified whole-history batch. Evaluation targets and ranking metrics do not control stopping.",
        "sampling_limit": "Aggregate observed review volume now controls the final prefix length. Report this adaptive stopping revision; do not claim the sample size is wholly independent of future-window volume.",
        "hard_limits_unchanged": True,
    }


def target_progress(audit, settings):
    users, reviews = audit["selected_users"], audit["selected_reviews"]
    target_users, target_reviews = settings["target_cohort_users"], settings["target_cohort_reviews"]
    return {"minimum_users": target_users, "minimum_retained_reviews": target_reviews,
            "users": users, "retained_reviews": reviews,
            "remaining_users": max(0, target_users - users),
            "remaining_reviews": max(0, target_reviews - reviews),
            "both_targets_met": users >= target_users and reviews >= target_reviews}


@contextmanager
def keep_system_awake():
    """Request idle-sleep prevention for this thread, restoring it on exit.

Display sleep and explicit user sleep/lid actions remain under Windows control.
See Microsoft SetThreadExecutionState documentation.
"""
    if os.name != "nt":
        yield False
        return
    function = ctypes.WinDLL("kernel32", use_last_error=True).SetThreadExecutionState
    function.argtypes = [ctypes.c_uint]
    function.restype = ctypes.c_uint
    previous = function(0x80000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield True
    finally:
        function(previous | 0x80000000)
