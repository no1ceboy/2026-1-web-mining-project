"""Strict nested user-fold selection and out-of-fold scoring for Phase 3."""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations, product
from statistics import fmean

import torch

from models.fusion_reranker import (
    STAGES, FeatureScaler, feature_names, fit_ranker, grouped_ndcg,
    permutation_importance, predict_ranker, user_normalize,
)

FAMILIES = ("linear", "linear_interaction", "gbdt")


def setting_grid(family, ablation, backend):
    for normal, ppr, param in product(
        ("zscore", "percentile"), (False, True), (2, 3) if family == "gbdt" else (0.03, 0.3),
    ):
        common = {"family": family, "ablation": ablation, "normalization": normal, "ppr": ppr}
        if family == "gbdt":
            yield common | {"depth": param, "backend": backend}
        else:
            yield common | {"l2": param}


def early_round(curve, patience=2):
    """Select the best inner NDCG checkpoint, stopping after two stale checkpoints."""
    best = next(iter(curve))
    stale = 0
    for checkpoint, score in list(curve.items())[1:]:
        if score > curve[best] + 1e-12:
            best, stale = checkpoint, 0
        else:
            stale += 1
            if stale >= patience:
                break
    return best


class CrossValidation:
    def __init__(self, table, fold_ids):
        self.table = table
        self.folds = tuple(sorted(set(fold_ids.tolist())))
        self.fold_ids = fold_ids
        self.ranking = {}

    def ranking_inputs(self, settings):
        names, _, _ = feature_names(settings)
        normal = settings["normalization"]
        for name in names:
            if (normal, name) not in self.ranking:
                self.ranking[normal, name] = user_normalize(self.table.raw[name], normal)
        return {name: self.ranking[normal, name] for name in names}

    def fit_input(self, settings, train):
        _, scalar, _ = feature_names(settings)
        scaler = FeatureScaler.fit(self.table.raw, scalar, train)
        return scaler.transform(self.table.raw, self.ranking_inputs(settings), settings)

    def inner_objectives(self, settings):
        """A 3-fold fit is reused for the two corresponding inner validation folds."""
        tree = settings["family"] == "gbdt"
        checkpoints = STAGES if tree else (None,)
        values = defaultdict(list)
        for train_folds in combinations(self.folds, len(self.folds) - 2):
            train = torch.isin(self.fold_ids, torch.tensor(train_folds))
            features, _ = self.fit_input(settings, train)
            model = fit_ranker(
                features[train], self.table.valid[train], self.table.targets[train], settings,
            )
            outside = [fold for fold in self.folds if fold not in train_folds]
            for outer in outside:
                inner = next(fold for fold in outside if fold != outer)
                held = self.fold_ids == inner
                for checkpoint in checkpoints:
                    scores = predict_ranker(model, features[held], self.table.valid[held], settings, checkpoint)
                    ndcg = grouped_ndcg(scores, self.table.valid[held], self.table.targets[held])
                    values[outer, checkpoint].extend(ndcg.tolist())

        curves = {
            outer: {checkpoint: fmean(values[outer, checkpoint]) for checkpoint in checkpoints}
            for outer in self.folds
        }
        inner_rounds = {
            outer: early_round(curve) if tree else None for outer, curve in curves.items()
        }
        mean_curve = {
            checkpoint: fmean(curves[outer][checkpoint] for outer in self.folds) for checkpoint in checkpoints
        }
        locked_round = early_round(mean_curve) if tree else None
        return {
            "settings": settings, "curves": curves, "inner_rounds": inner_rounds,
            "mean_inner_curve": mean_curve, "locked_round": locked_round,
        }

    def fit_outer(self, trials):
        """Held users are scored once using a transform and model fit on the other four folds."""
        held_scores = torch.zeros_like(self.table.valid, dtype=torch.float64)
        outer_choices = []
        for outer in self.folds:
            def selection(trial):
                return trial["curves"][outer][trial["inner_rounds"][outer]]

            trial = max(trials, key=selection)
            settings = trial["settings"]
            rounds = trial["inner_rounds"][outer]
            held = self.fold_ids == outer
            train = ~held
            features, names = self.fit_input(settings, train)
            model = fit_ranker(
                features[train], self.table.valid[train], self.table.targets[train], settings, rounds,
            )
            held_scores[held] = predict_ranker(model, features[held], self.table.valid[held], settings, rounds)
            if settings["family"] != "gbdt":
                importance = model.tolist()
            elif settings["backend"] == "lightgbm":
                importance = model.booster_.feature_importance(importance_type="gain").tolist()
                importance = [value / max(sum(importance), 1e-12) for value in importance]
            else:
                importance = permutation_importance(
                    model, features[held], self.table.valid[held], self.table.targets[held], settings, rounds,
                )
            outer_choices.append({
                "fold": outer, "held_users": int(held.sum()), "fit_users": int(train.sum()),
                "settings": settings, "rounds": rounds, "inner_ndcg_at_20": selection(trial),
                "importance": dict(zip(names, importance, strict=True)),
            })

        locked = max(trials, key=lambda trial: trial["mean_inner_curve"][trial["locked_round"]])
        return held_scores, {
            "folds": outer_choices, "grid": trials, "refit_settings": locked["settings"],
            "refit_rounds": locked["locked_round"],
        }
