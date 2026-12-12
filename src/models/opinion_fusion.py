"""Opinion-score joins and paired uncertainty for Member 3 ranking runs."""

from __future__ import annotations

import csv
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import random
from statistics import fmean

from webmining.evaluation import RankingSplit

ALPHAS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)
BOOTSTRAP_SEED = 20261212
BOOTSTRAP_REPLICATES = 2000


def load_opinions(
    directory: Path, split: RankingSplit, *, allow_unvalidated: bool = False
) -> dict[tuple[str, str], float]:
    """Read verified Member 4 scores for one split and keep eligible candidate pairs."""
    manifest = json.loads((directory / "opinion_handoff.json").read_text(encoding="utf-8"))
    if manifest["evaluation_manifest_sha256"] != split.evaluation_manifest_sha256:
        raise ValueError("Opinion scores must use the same evaluation manifest")
    human_validated = manifest["human_validated"]
    if type(human_validated) is not bool:
        raise ValueError("Opinion handoff must declare human_validated as true or false")
    if not human_validated and not allow_unvalidated:
        raise ValueError("Opinion scores require human validation by default")
    path = directory / f"opinion_scores_{split.name}.csv"
    if manifest["score_files_sha256"][path.name] != hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError(f"Opinion score hash mismatch for {path.name}")
    candidates = {user: set(items) for user, items in split.candidates_by_user.items()}
    seen_pairs = set()
    scores = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"user_id", "item_id", "O"} <= set(reader.fieldnames or ()):
            raise ValueError(f"Missing opinion score columns in {path.name}")
        for row in reader:
            user, item = row["user_id"], row["item_id"]
            if not user or not item or ("split" in row and row["split"] != split.name):
                raise ValueError(f"Invalid opinion key or split in {path.name}:{reader.line_num}")
            key = (user, item)
            if key in seen_pairs:
                raise ValueError(f"Repeated opinion pair in {path.name}:{reader.line_num}")
            seen_pairs.add(key)
            value = row["O"]
            if value is None:
                raise ValueError(f"Missing CSV field in {path.name}:{reader.line_num}; use a blank for missing O")
            if value.strip() and item in candidates.get(user, ()):
                score = float(value)
                if not math.isfinite(score) or not 0.0 <= score <= 1.0:
                    raise ValueError(f"Invalid opinion score in {path.name}:{reader.line_num}")
                scores[key] = score
    return scores


def normalized_scores(split: RankingSplit, base_score) -> dict[tuple[str, str], float]:
    normalized = {}
    for user, items in split.candidates_by_user.items():
        values = {item: base_score(user, item) for item in items}
        low, high = min(values.values()), max(values.values())
        for item, raw in values.items():
            normalized[user, item] = (raw - low) / (high - low) if high > low else 0.5
    return normalized


def fusion_scorer(base_score, normalized, opinions, alpha):
    # Preserve raw floating-point values and the evaluator's tie handling at alpha=0.
    if alpha == 0:
        return base_score

    def score(user: str, item: str) -> float:
        key = (user, item)
        lightgcn = normalized[key]
        opinion = opinions.get(key)
        return lightgcn if opinion is None else (1 - alpha) * lightgcn + alpha * opinion

    return score


def covered_split(split: RankingSplit, opinions: dict) -> RankingSplit:
    users = {user for user, _ in opinions}
    return replace(split, targets=tuple(row for row in split.targets if row["user_id"] in users),
                   candidates_by_user={user: items for user, items in split.candidates_by_user.items()
                                       if user in users})


def coverage(split: RankingSplit, opinions: dict) -> dict:
    pairs = sum(map(len, split.candidates_by_user.values()))
    return {
        "covered_users": len({user for user, _ in opinions}),
        "eligible_users": len(split.candidates_by_user),
        "covered_pairs": len(opinions),
        "eligible_pairs": pairs,
        "fallback_share": (pairs - len(opinions)) / pairs,
    }


def paired_bootstrap(base_rows: list[list[dict]], combined_rows: list[list[dict]],
                     keys: list[str]) -> dict:
    """Paired user bootstrap on per-user differences averaged over matched seeds."""
    base = [{row["user_id"]: row for row in seed} for seed in base_rows]
    combined = [{row["user_id"]: row for row in seed} for seed in combined_rows]
    users = sorted(base[0])
    if any(set(seed) != set(users) for seed in base + combined):
        raise ValueError("Paired differences require identical user sets")
    if not users:
        return {}

    differences = []
    for user in users:
        differences.append([
            fmean(right[user][key] - left[user][key] for left, right in zip(base, combined, strict=True))
            for key in keys
        ])
    rng = random.Random(BOOTSTRAP_SEED)
    replicates: list[list[float]] = [[] for _ in keys]
    for _ in range(BOOTSTRAP_REPLICATES):
        rows = rng.choices(differences, k=len(users))
        for index, values in enumerate(zip(*rows)):
            replicates[index].append(fmean(values))

    intervals = {}
    for key, values, samples in zip(keys, zip(*differences), replicates, strict=True):
        samples.sort()
        low = samples[math.floor(0.025 * (len(samples) - 1))]
        high = samples[math.ceil(0.975 * (len(samples) - 1))]
        intervals[key] = {"mean_delta": fmean(values), "ci95_percentile": [low, high]}
    return {"users": len(users), "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_replicates": BOOTSTRAP_REPLICATES, "metrics": intervals}
