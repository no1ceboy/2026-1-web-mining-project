"""Rebuild the approved graph and review signals from a cutoff-checked split."""

from __future__ import annotations

from collections import Counter
import math
from time import perf_counter

import torch

from run_phase1_cf_experiments import (
    BASE_CONFIG, DATASET, MANIFEST, PHASE_CONFIG, ROOT, SEEDS,
    EASE, LightGCN, LightGCNConfig, PersonalizedPageRank, RP3Beta, RecencyPopularity, WeightedHistory,
    read_json,
)
from run_phase2_lightgcn_check import bpr_negative_runs
from opinion_extract import AspectMatcher, LexiconSentiment, extract
from models.content_lightgcn import ContentLightGCN
from models.fusion_reranker import Candidates
from models.opinion_representation import (
    CUTOFFS, aspect_features, aspect_profiles, content_features, content_vectors,
    eligible_reviews, history_edges,
)

OUTPUT = ROOT / "outputs/experiments/phase3_fusion_and_final"
PHASE1 = ROOT / "outputs/experiments/phase1_cf_upgrade/metrics.json"
PHASE2 = ROOT / "outputs/experiments/phase2_opinion_upgrade/metrics.json"
SETUP = {
    "content_dimensions": 32, "history_gamma": 0.5, "negative_weight": 0.15,
    "shrinkage": 2.0, "own_prior": 4.0, "own_cap": 0.5, "lexicon_dual": True,
    "ease_lambda": 100, "rp3beta_beta": 0.2, "neural_epochs": 10, "stochastic_seeds": SEEDS,
    "lexicon_path": "configs/aspect_lexicon_v0.json",
}


def prepare_content(split, settings, excluded_review_ids):
    cutoff = CUTOFFS[split.name]
    reviews = eligible_reviews(split.history_rows, cutoff, excluded_review_ids)
    dimension = settings["content_dimensions"]
    vectors = content_vectors(reviews, split.warm_items, (dimension,))[dimension]
    positive, negative = history_edges(
        split.history_rows, cutoff, excluded_review_ids, settings["history_gamma"],
    )
    return reviews, vectors, positive, negative


def add_rows(table, rows, fields):
    index = {(row["user_id"], row["item_id"]): row for row in rows}
    if len(index) != sum(map(len, table.items)):
        raise ValueError("Review feature keys differ from the frozen roster")
    for field in fields:
        def score(user, item):
            value = index[user, item][field]
            return float(value) if value is not None else float("nan")

        table.add(field, score)


def prepare_ranking_inputs(
    split, settings, *, with_targets, excluded_review_ids,
    include_original=False, include_ppr=True,
):
    cutoff = CUTOFFS[split.name]
    history = WeightedHistory.from_split(split, cutoff)
    table = Candidates.from_split(split, with_targets=with_targets)
    reviews, content, positive, negative = prepare_content(split, settings, excluded_review_ids)
    weights = history.matrix(settings["history_gamma"])
    base_config = read_json(BASE_CONFIG)
    by_item = Counter(item for _, item in split.positive_edges)
    by_user = Counter(user for user, _ in split.positive_edges)
    neg_count = Counter(
        user for user, _ in {
            (row["user_id"], row["item_id"]) for row in split.history_rows if not row["positive_interaction"]
        }
    )

    table.add("rp3beta", RP3Beta(history.graph, weights, settings["rp3beta_beta"]).score)
    table.add("ease", EASE(history.graph, weights, settings["ease_lambda"]).score)
    if include_ppr:
        print("PPR baseline", flush=True)
        table.add("ppr", PersonalizedPageRank(history.graph, **base_config["ppr"]).score)
    started = perf_counter()
    bpr_runs = [
        table.add(f"_bpr_{seed}", scorer) for seed, scorer in bpr_negative_runs(split, history, 0.0)
    ]
    table.raw["lightgcn_bpr_neg"] = torch.stack(bpr_runs).mean(0)

    original = []
    if include_original:
        for seed in settings["stochastic_seeds"]:
            print(f"Original LightGCN, seed {seed}", flush=True)
            model = LightGCN(history.graph, LightGCNConfig(**(base_config["lightgcn"] | {"seed": seed})))
            model.fit(split.seen_items_by_user)
            name = f"_original_{seed}"
            original.append(table.add(name, model.make_scorer()))
            del table.raw[name]
    for seed in settings["stochastic_seeds"]:
        del table.raw[f"_bpr_{seed}"]

    recency = RecencyPopularity(history.graph, weights).scores
    table.add("log_recency_pop", lambda _u, item: math.log1p(recency[item]))
    table.add("log_alltime_pop", lambda _u, item: math.log1p(by_item[item]))
    table.add("user_train_pos_count", lambda user, _i: by_user[user])
    table.add("user_train_neg_count", lambda user, _i: neg_count[user])

    lexicon = read_json(ROOT / settings["lexicon_path"])
    aspects = sorted(lexicon["aspects"])
    records = extract(
        reviews.values(), AspectMatcher(lexicon), LexiconSentiment(lexicon), {}, "phase3", include_overall=False,
    )
    profiles = aspect_profiles(reviews, records, aspects, settings["shrinkage"])
    aspect = aspect_features(
        split, profiles, positive, negative, dual=settings["lexicon_dual"], negative_weight=settings["negative_weight"],
        own_prior=settings["own_prior"], own_cap=settings["own_cap"],
    )
    add_rows(table, aspect, ("aspect_cosine_sim", "aspect_residual_score", "item_aspect_quality",
                             "item_review_support", "has_own_opinion"))
    add_rows(table, content_features(split, content, positive, negative), ("content_sim_pos", "content_sim_neg"))
    table.raw["content_pos_minus_neg"] = (
        table.raw["content_sim_pos"]
        - settings["negative_weight"] * table.raw["content_sim_neg"].nan_to_num()
    )

    return table, history, content, {
        "bpr": bpr_runs, "original": original, "degree": by_item,
        "valid_text_reviews": len(reviews), "seconds_since_bpr_start": perf_counter() - started,
    }


def content_lightgcn_runs(split, history, vectors, settings, projection):
    phase1 = read_json(PHASE_CONFIG)
    base = read_json(BASE_CONFIG)["lightgcn"]
    width = settings["content_dimensions"]
    item_matrix = torch.zeros((len(history.graph.items), width), dtype=torch.float32)
    for index, item in enumerate(history.graph.items):
        if item in vectors:
            vector = vectors[item]
            item_matrix[index, :len(vector)] = vector
    for seed in settings["stochastic_seeds"]:
        print(f"Content LightGCN {projection}, seed {seed}", flush=True)
        config = LightGCNConfig(**(base | {"seed": seed, "epochs": settings["neural_epochs"]}))
        model = ContentLightGCN(
            history.graph, config, item_matrix, **projection,
            hard_negative_weight=phase1["hard_negative_weight"], hard_negative_margin=phase1["hard_negative_margin"],
        )
        for _, _details in model.fit_checkpoints(
            split.seen_items_by_user, history.negative_items_by_user, (config.epochs,),
        ):
            yield seed, model.make_scorer()
