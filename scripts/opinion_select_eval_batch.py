"""Select the held-out ABSA evaluation batch and build blinded annotator sheets.

Design (see the written manifest for the realised counts):

  pool        every opinion-eligible review in the final snapshot's test-side
              export (opinion_refit_candidates.jsonl; the validation export is
              a subset of it). Disjoint from the 50-review development batch.
  strata      vote (voted_up) x length band (whitespace tokens) x whether the
              lexicon extractor found any non-overall aspect. Including
              reviews with no detected cue keeps recall measurable.
  allocation  negatives are oversampled to a fixed count; within each vote,
              stratum quotas are proportional to the pool (largest remainder).
              Each selected review carries a design weight = pool/sample for
              its stratum, so population estimates can be reweighted.
  order       sha256(seed:review_id); at most --per-game-cap reviews per game
              are taken before the cap is relaxed.
  assignment  primary reviews are dealt round-robin over the sorted strata so
              each annotator gets a similar mix. Within each annotator's set,
              --second-per-annotator reviews (vote-proportional) get an
              independent second label, spread evenly over the other annotators.

Annotator sheets omit voted_up, strata, weights, extractor output and the
identity of the other annotator. The master file holds them and must not be
shared with annotators.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from opinion_common import ROOT, read_jsonl, write_json

SNAPSHOT = ROOT / "outputs/steam_history_reserve_handoff_20261209"
LABEL_FIELDS = ["review_id", "annotator_id", "aspect", "sentiment", "evidence", "notes"]


def rank(seed, key):
    return hashlib.sha256(f"{seed}:{key}".encode()).hexdigest()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def length_band(text, bounds):
    n = len(text.split())
    for name, upper in bounds:
        if n <= upper:
            return name
    return bounds[-1][0]


def proportional(sizes, total):
    """Largest-remainder allocation of `total` over strata with these pool sizes."""
    pool = sum(sizes.values())
    exact = {k: total * v / pool for k, v in sizes.items()}
    alloc = {k: min(int(x), sizes[k]) for k, x in exact.items()}
    for k in sorted(sizes, key=lambda k: (-(exact[k] - int(exact[k])), k)):
        if sum(alloc.values()) >= total:
            break
        if alloc[k] < sizes[k]:
            alloc[k] += 1
    return alloc


def pick(rows, quota, seed, cap, per_game):
    """Take `quota` rows in hash order, respecting the per-game cap first."""
    ordered = sorted(rows, key=lambda r: rank(seed, r["review_id"]))
    chosen = []
    for relax in (False, True):
        for r in ordered:
            if len(chosen) >= quota:
                return chosen
            if r in chosen:
                continue
            if not relax and per_game[r["item_id"]] >= cap:
                continue
            chosen.append(r)
            per_game[r["item_id"]] += 1
    return chosen


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", default=str(SNAPSHOT / "opinion_refit_candidates.jsonl"))
    parser.add_argument("--extraction", default=str(ROOT / "outputs/evaluation_v2_reserve_20261211/opinion_extraction_refit.jsonl"),
                        help="lexicon output on --input; used only to stratify by detected/not detected")
    parser.add_argument("--dev-batch", default=str(ROOT / "outputs/annotation_batch_v0.csv"))
    parser.add_argument("--out-dir", default=str(ROOT / "outputs/annotation_eval_v1"))
    parser.add_argument("--total", type=int, default=200)
    parser.add_argument("--negatives", type=int, default=60)
    parser.add_argument("--annotators", default="A1,A2,A3,A4")
    parser.add_argument("--second-per-annotator", type=int, default=12)
    parser.add_argument("--per-game-cap", type=int, default=4)
    parser.add_argument("--seed", default="member4-eval-v1")
    args = parser.parse_args()

    bounds = [("short_20_44", 44), ("medium_45_149", 149), ("long_150_plus", 10**9)]
    annotators = args.annotators.split(",")
    out = Path(args.out_dir)

    reviews = read_jsonl(args.input)
    with open(args.dev_batch, encoding="utf-8-sig", newline="") as handle:
        dev_ids = {row["review_id"] for row in csv.DictReader(handle)}
    detected = defaultdict(bool)
    for rec in read_jsonl(args.extraction):
        if rec["aspect"] not in ("overall", "none"):
            detected[str(rec["review_id"])] = True

    pool = [r for r in reviews if str(r["review_id"]) not in dev_ids and r.get("text", "").strip()]
    for r in pool:
        r["review_id"] = str(r["review_id"])
        r["item_id"] = str(r["item_id"])
        r["_vote"] = "positive" if r["positive_interaction"] else "negative"
        r["_band"] = length_band(r["text"], bounds)
        r["_detected"] = "detected" if detected[r["review_id"]] else "not_detected"
        r["_stratum"] = (r["_vote"], r["_band"], r["_detected"])

    strata = defaultdict(list)
    for r in pool:
        strata[r["_stratum"]].append(r)

    vote_totals = {"negative": args.negatives, "positive": args.total - args.negatives}
    quotas = {}
    for vote, total in vote_totals.items():
        sizes = {k: len(v) for k, v in strata.items() if k[0] == vote}
        quotas.update(proportional(sizes, total))

    per_game = Counter()
    chosen = []
    # Small strata first so the per-game cap does not starve them.
    for key in sorted(quotas, key=lambda k: (len(strata[k]), k)):
        for r in pick(strata[key], quotas[key], args.seed, args.per_game_cap, per_game):
            r["_weight"] = len(strata[key]) / quotas[key]
            chosen.append(r)
    assert len(chosen) == args.total, len(chosen)

    # Primary assignment: deal round-robin over a stratum-sorted list.
    chosen.sort(key=lambda r: (r["_stratum"], rank(args.seed + ":deal", r["review_id"])))
    for i, r in enumerate(chosen):
        r["_primary"] = annotators[i % len(annotators)]
        r["_second"] = ""

    # Second labels: vote-proportional within each annotator's set, spread over the others.
    for a_idx, ann in enumerate(annotators):
        mine = [r for r in chosen if r["_primary"] == ann]
        by_vote = defaultdict(list)
        for r in mine:
            by_vote[r["_vote"]].append(r)
        want = proportional({v: len(rs) for v, rs in by_vote.items()}, args.second_per_annotator)
        doubled = []
        for vote in sorted(want):
            doubled += sorted(by_vote[vote], key=lambda r: rank(args.seed + ":second", r["review_id"]))[:want[vote]]
        others = annotators[a_idx + 1:] + annotators[:a_idx]
        doubled.sort(key=lambda r: rank(args.seed + ":second-order", r["review_id"]))
        for j, r in enumerate(doubled):
            r["_second"] = others[j % len(others)]

    # Master file (not for annotators).
    out.mkdir(parents=True, exist_ok=True)
    master_path = out / "eval_batch_v1_master.csv"
    with open(master_path, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle, lineterminator="\n")
        w.writerow(["review_id", "user_id", "item_id", "item_title", "voted_up", "length_band", "tokens",
                    "lexicon_detected", "design_weight", "primary_annotator", "second_annotator"])
        for r in sorted(chosen, key=lambda r: r["review_id"]):
            w.writerow([r["review_id"], r["user_id"], r["item_id"], r.get("item_title", ""),
                        int(r["positive_interaction"]), r["_band"], len(r["text"].split()),
                        int(r["_detected"] == "detected"), round(r["_weight"], 6), r["_primary"], r["_second"]])
    (out / "eval_ids_v1.txt").write_text("\n".join(sorted(r["review_id"] for r in chosen)) + "\n", encoding="utf-8")

    # Blinded per-annotator sheets: primary and second-label reviews mixed, unflagged.
    sheets = {}
    for ann in annotators:
        mine = [r for r in chosen if ann in (r["_primary"], r["_second"])]
        mine.sort(key=lambda r: rank(args.seed + ":" + ann, r["review_id"]))
        sheet_dir = out / "sheets"
        sheet_dir.mkdir(exist_ok=True)
        with open(sheet_dir / f"{ann}_worksheet.csv", "w", encoding="utf-8-sig", newline="") as handle:
            w = csv.writer(handle)
            w.writerow(["order", "review_id", "item_id", "item_title", "text"])
            for i, r in enumerate(mine, 1):
                w.writerow([i, r["review_id"], r["item_id"], r.get("item_title", ""), r["text"]])
        with open(sheet_dir / f"{ann}_labels.csv", "w", encoding="utf-8-sig", newline="") as handle:
            csv.writer(handle).writerow(LABEL_FIELDS)
        sheets[ann] = {"reviews": len(mine), "primary": sum(r["_primary"] == ann for r in mine),
                       "second": sum(r["_second"] == ann for r in mine)}

    pairs = Counter(tuple(sorted((r["_primary"], r["_second"]))) for r in chosen if r["_second"])
    write_json(out / "eval_batch_v1_manifest.json", {
        "batch": "eval_batch_v1",
        "purpose": "held-out evaluation of aspect extraction; never used to tune rules, lexicon or model choice",
        "seed": args.seed,
        "inputs": {
            "reviews": {"path": Path(args.input).relative_to(ROOT).as_posix(), "sha256": sha256(args.input)},
            "extraction_for_stratification": {"path": Path(args.extraction).relative_to(ROOT).as_posix(), "sha256": sha256(args.extraction)},
            "development_batch_excluded": {"path": Path(args.dev_batch).relative_to(ROOT).as_posix(),
                                           "overlap_with_pool": len(dev_ids & {str(r["review_id"]) for r in reviews})},
        },
        "pool_reviews": len(pool),
        "selected_reviews": len(chosen),
        "design": {
            "strata": "voted_up x length band (whitespace tokens) x lexicon detected any non-overall aspect",
            "length_bands": {name: upper for name, upper in bounds},
            "negatives_fixed": args.negatives,
            "positives_fixed": args.total - args.negatives,
            "within_vote_allocation": "proportional to pool, largest remainder",
            "ordering": "sha256(seed:review_id)",
            "per_game_cap": args.per_game_cap,
            "design_weight": "pool stratum size / sampled stratum size; use for population-level estimates",
            "note": "negatives are oversampled (pool share vs sample share below); unweighted proportions are not population estimates",
        },
        "vote_share": {"pool_negative": round(sum(r["_vote"] == "negative" for r in pool) / len(pool), 4),
                       "sample_negative": round(args.negatives / args.total, 4)},
        "strata": [{"vote": k[0], "length_band": k[1], "lexicon": k[2], "pool": len(strata[k]), "sampled": quotas[k]}
                   for k in sorted(quotas)],
        "games": {"pool": len({r["item_id"] for r in pool}), "sampled": len({r["item_id"] for r in chosen}),
                  "max_per_game": max(Counter(r["item_id"] for r in chosen).values())},
        "annotation": {
            "annotators": annotators,
            "per_annotator": sheets,
            "double_labelled_reviews": sum(bool(r["_second"]) for r in chosen),
            "pairs": {f"{a}-{b}": n for (a, b), n in sorted(pairs.items())},
            "blinding": "sheets omit voted_up, strata, weights, extractor output and which reviews are double-labelled",
            "adjudication": "after independent labelling, agreed labels for double-labelled reviews use annotator_id=adjudicated",
        },
    })
    print(json.dumps({"pool": len(pool), "selected": len(chosen), "sheets": sheets,
                      "pairs": {f"{a}-{b}": n for (a, b), n in sorted(pairs.items())}}, indent=1))


if __name__ == "__main__":
    main()
