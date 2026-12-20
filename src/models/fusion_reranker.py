"""Candidate-level preprocessing and shallow rankers with explicit user groups."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.util import find_spec
from itertools import islice
import random

import torch
from torch.nn import functional as F

from .opinion_validation import average_ranks

CF_RANKING = ("rp3beta", "ease", "lightgcn_bpr_neg")
CF_SCALAR = ("log_recency_pop", "log_alltime_pop", "user_train_pos_count", "user_train_neg_count")
ASPECT_RANKING = ("aspect_cosine_sim", "aspect_residual_score")
ASPECT_SCALAR = ("item_aspect_quality", "item_review_support", "has_own_opinion")
CONTENT = ("content_sim_pos", "content_sim_neg", "content_pos_minus_neg")
ABLATIONS = ("cf", "cf_aspect", "cf_content", "full")
STAGES = (16, 32, 64, 96)


@dataclass
class Candidates:
    users: list
    items: list
    valid: torch.Tensor
    raw: dict
    targets: torch.Tensor | None = None

    @classmethod
    def from_split(cls, split, *, with_targets):
        users = sorted(split.candidates_by_user)
        items = [sorted(split.candidates_by_user[user]) for user in users]
        valid = torch.arange(max(map(len, items)))[None, :] < torch.tensor(list(map(len, items)))[:, None]
        targets = None
        if with_targets:
            target_sets = split.targets_by_user
            if any(len(target_sets[user]) != 1 for user in users):
                raise ValueError("Phase 3 requires one relevant item per user")
            targets = torch.tensor([
                candidates.index(next(iter(target_sets[user]))) for user, candidates in zip(users, items)
            ])
        return cls(users, items, valid, {}, targets)

    def add(self, name, scorer):
        width = self.valid.shape[1]
        self.raw[name] = torch.tensor([
            [scorer(user, item) for item in items] + [float("nan")] * (width - len(items))
            for user, items in zip(self.users, self.items)
        ], dtype=torch.float64)
        return self.raw[name]

    def scorer(self, scores):
        indexed = {
            (user, item): float(scores[row, col])
            for row, (user, items) in enumerate(zip(self.users, self.items))
            for col, item in enumerate(items)
        }
        return lambda user, item: indexed[user, item]


def fold_assignment(users, seed=2026, folds=5):
    if len(set(users)) != len(users) or len(users) < folds:
        raise ValueError("Need distinct users and at least one in each fold")
    shuffled = sorted(users)
    random.Random(seed).shuffle(shuffled)
    member = {user: index % folds for index, user in enumerate(shuffled)}
    return torch.tensor([member[user] for user in users])


def feature_names(settings):
    ranking = CF_RANKING + (("ppr",) if settings["ppr"] else ())
    scalar = CF_SCALAR
    if settings["ablation"] in ("cf_aspect", "full"):
        ranking += ASPECT_RANKING
        scalar += ASPECT_SCALAR
    if settings["ablation"] in ("cf_content", "full"):
        ranking += CONTENT
    interactions = ()
    if settings["family"] == "linear_interaction":
        interactions = tuple(
            f"{name}*log_alltime_pop"
            for name in ("lightgcn_bpr_neg", "rp3beta", "content_pos_minus_neg") if name in ranking
        )
    return ranking, scalar, interactions


def user_normalize(values, method):
    finite = values.isfinite()
    if method == "zscore":
        count = finite.sum(1, keepdim=True).clamp_min(1)
        mean = values.masked_fill(~finite, 0.0).sum(1, keepdim=True) / count
        centered = (values - mean).masked_fill(~finite, 0.0)
        sd = (centered.square().sum(1, keepdim=True) / count).sqrt()
        return centered / torch.where(sd > 1e-12, sd, 1.0)
    if method != "percentile":
        raise ValueError(f"Unrecognized ranking normalization: {method}")
    result = torch.zeros_like(values)
    for index, row in enumerate(values):
        positions = finite[index]
        present = row[positions].tolist()
        if len(present) > 1:
            ranks = torch.tensor(average_ranks(present), dtype=values.dtype)
            result[index, positions] = (ranks - 1) * (2 / (len(present) - 1)) - 1
    return result


@dataclass
class FeatureScaler:
    statistics: dict

    @classmethod
    def fit(cls, raw, names, users):
        stats = {}
        for name in names:
            observed = raw[name][users]
            observed = observed[observed.isfinite()]
            if len(observed):
                mean = float(observed.mean())
                std = float(observed.std(unbiased=False))
                stats[name] = (mean, std if std > 1e-12 else 1.0)
            else:
                stats[name] = (0.0, 1.0)
        return cls(stats)

    def transform(self, raw, ranking, settings):
        ranking_names, scalar, interactions = feature_names(settings)
        columns = {name: ranking[name] for name in ranking_names}
        for name in scalar:
            mean, sd = self.statistics[name]
            values = (raw[name] - mean) / sd
            columns[name] = values.masked_fill(~values.isfinite(), 0.0)
        for name in interactions:
            score, pop = name.split("*")
            columns[name] = columns[score] * columns[pop]
        return torch.stack(list(columns.values()), dim=-1), list(columns)


def grouped_ndcg(scores, valid, targets):
    scores = scores.masked_fill(~valid, -torch.inf)
    target_scores = scores.gather(1, targets[:, None])
    earlier = torch.arange(scores.shape[1])[None, :] < targets[:, None]
    ranks = 1 + ((scores > target_scores) | ((scores == target_scores) & earlier)).sum(dim=1)
    return torch.where(ranks <= 20, 1 / (ranks.to(torch.float64) + 1).log2(), 0.0)


def listnet(features, valid, targets, penalty):
    """Single-target listwise softmax with L2, giving each training user equal weight."""
    parameter = torch.zeros(features.shape[-1], dtype=features.dtype, requires_grad=True)
    optimizer = torch.optim.LBFGS(
        [parameter], max_iter=30, tolerance_grad=1e-7, line_search_fn="strong_wolfe",
    )

    def closure():
        optimizer.zero_grad()
        logits = (features @ parameter).masked_fill(~valid, -torch.inf)
        loss = F.cross_entropy(logits, targets) + penalty * parameter.square().sum() / 2
        loss.backward()
        return loss

    optimizer.step(closure)
    return parameter.detach()


def tree_backend():
    if find_spec("lightgbm") is not None:
        return "lightgbm"
    if find_spec("sklearn") is not None:
        return "sklearn"
    raise RuntimeError("A preinstalled LightGBM or scikit-learn runtime is required")


def fit_ranker(features, valid, targets, settings, iterations=None):
    family = settings["family"]
    if family in ("linear", "linear_interaction"):
        return listnet(features, valid, targets, settings["l2"])
    rounds = iterations or STAGES[-1]
    flat = features[valid].numpy()
    labels = (torch.arange(features.shape[1])[None, :] == targets[:, None])[valid].numpy()
    if settings["backend"] == "lightgbm":
        from lightgbm import LGBMRanker

        model = LGBMRanker(
            objective="lambdarank", n_estimators=rounds, max_depth=settings["depth"],
            num_leaves=2 ** settings["depth"], min_child_samples=50, reg_lambda=20.0,
            reg_alpha=1.0, learning_rate=0.05, max_bin=63, random_state=2026, n_jobs=1,
            verbosity=-1, deterministic=True, force_col_wise=True, label_gain=[0, 1],
        )
        return model.fit(flat, labels.astype(int), group=valid.sum(1).tolist(), feature_name="auto")
    from sklearn.ensemble import HistGradientBoostingClassifier

    counts = valid.sum(1)
    weights = (1 / counts[:, None]).expand_as(valid)[valid] * (len(labels) / len(counts))
    model = HistGradientBoostingClassifier(
        max_iter=rounds, max_depth=settings["depth"], min_samples_leaf=50,
        l2_regularization=20.0, learning_rate=0.05, max_bins=63, early_stopping=False,
        random_state=2026,
    )
    return model.fit(flat, labels, sample_weight=weights.numpy())


def predict_ranker(model, features, valid, settings, iterations=None):
    if settings["family"] in ("linear", "linear_interaction"):
        return features @ model
    flat = features[valid].numpy()
    if settings["backend"] == "lightgbm":
        numpy_scores = model.booster_.predict(flat, num_iteration=iterations, num_threads=1)
    elif iterations is None:
        numpy_scores = model.decision_function(flat)
    else:
        numpy_scores = next(islice(model.staged_decision_function(flat), iterations - 1, iterations))
    scores = torch.zeros_like(valid, dtype=features.dtype)
    scores[valid] = torch.from_numpy(numpy_scores).to(dtype=scores.dtype)
    return scores


def permutation_importance(model, features, valid, targets, settings, iterations):
    reference = grouped_ndcg(predict_ranker(model, features, valid, settings, iterations), valid, targets)
    generator = torch.Generator().manual_seed(2026)
    importance = []
    for column in range(features.shape[-1]):
        values = features.clone()
        flat = values[:, :, column][valid]
        values[:, :, column][valid] = flat[torch.randperm(len(flat), generator=generator)]
        changed = grouped_ndcg(predict_ranker(model, values, valid, settings, iterations), valid, targets)
        importance.append(float((reference - changed).mean()))
    return importance
