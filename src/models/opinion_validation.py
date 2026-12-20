"""Validation-only diagnostics and user-held-out fusion selection."""

from __future__ import annotations

from collections import defaultdict
import hashlib
import math
from statistics import median

import torch

from webmining.evaluation import evaluate_ranker


def average_ranks(values):
    ranks = [0.0] * len(values)
    ordered = sorted(range(len(values)), key=values.__getitem__)
    start = 0
    while start < len(ordered):
        end = start + 1
        while end < len(ordered) and values[ordered[start]] == values[ordered[end]]:
            end += 1
        rank = (start + end + 1) / 2
        for index in ordered[start:end]:
            ranks[index] = rank
        start = end
    return ranks


def median_spearman(rows, field, item_only):
    values_by_user = defaultdict(list)
    for row in rows:
        score = row[field]
        if score is not None:
            values_by_user[row["user_id"]].append((score, item_only[row["item_id"]]))
    correlations = []
    for values in values_by_user.values():
        x, y = zip(*values)
        if len(set(x)) < 2 or len(set(y)) < 2:
            continue
        rx, ry = average_ranks(x), average_ranks(y)
        mean = (len(values) + 1) / 2
        dx, dy = [value - mean for value in rx], [value - mean for value in ry]
        numerator = sum(a * b for a, b in zip(dx, dy))
        denominator = math.sqrt(sum(a * a for a in dx) * sum(b * b for b in dy))
        correlations.append(numerator / denominator)
    return {"median": median(correlations) if correlations else None, "users": len(correlations)}


class ValidationFusion:
    """Cache one shared Validation candidate layout, sorted by item ID for tie-breaking."""

    def __init__(self, split, folds=5):
        if split.name != "validation":
            raise ValueError("Opinion fusion selection requires Validation")
        self.split = split
        self.users = sorted(split.candidates_by_user)
        self.candidates = [sorted(split.candidates_by_user[user]) for user in self.users]
        self.width = max(map(len, self.candidates))
        relevant = split.targets_by_user
        self.positions = torch.tensor([
            items.index(next(iter(relevant[user]))) for user, items in zip(self.users, self.candidates)
        ])
        if any(len(items) != 1 for items in relevant.values()):
            raise ValueError("This vectorized selector requires one target per user")
        self.mask = torch.arange(self.width)[None, :] < torch.tensor(
            [len(items) for items in self.candidates],
        )[:, None]
        sorted_users = sorted(self.users, key=lambda u: (hashlib.sha256(u.encode()).digest(), u))
        self.fold_by_user = {user: index % folds for index, user in enumerate(sorted_users)}
        self.fold_ids = torch.tensor([self.fold_by_user[user] for user in self.users])
        self.folds = folds

    def matrix(self, score):
        return torch.tensor([
            [score(user, item) for item in items] + [math.nan] * (self.width - len(items))
            for user, items in zip(self.users, self.candidates)
        ], dtype=torch.float64)

    @staticmethod
    def normalize(matrix):
        valid = matrix.isfinite()
        lo = matrix.masked_fill(~valid, math.inf).amin(dim=1, keepdim=True)
        hi = matrix.masked_fill(~valid, -math.inf).amax(dim=1, keepdim=True)
        normalized = torch.where(hi > lo, (matrix - lo) / (hi - lo), 0.5)
        return normalized.masked_fill(~valid, math.nan)

    def objective(self, scores):
        """NDCG@20 with string-ID ties, equivalent to evaluate_ranker on Snapshot 2."""
        scores = scores.masked_fill(~self.mask, -math.inf)
        targets = scores.gather(1, self.positions[:, None])
        earlier = torch.arange(self.width)[None, :] < self.positions[:, None]
        rank = 1 + ((scores > targets) | ((scores == targets) & earlier)).sum(dim=1)
        return torch.where(rank <= 20, 1 / (rank.to(torch.float64) + 1).log2(), 0.0)

    @staticmethod
    def blend(base, normalized_base, signal, alpha):
        if alpha == 0:
            return base
        return torch.where(signal.isfinite(), (1 - alpha) * normalized_base + alpha * signal, normalized_base)

    def cross_validate(self, matrices, signal_options, alphas):
        normalized = [self.normalize(base) for base in matrices]
        options = {name: self.normalize(matrix) for name, matrix in signal_options.items()}
        grid = {}
        for name, signal in options.items():
            for alpha in alphas:
                grid[name, alpha] = torch.stack([
                    self.objective(self.blend(base, normal, signal, alpha))
                    for base, normal in zip(matrices, normalized)
                ]).mean(0)
        fold_choices = []
        out_of_fold = [matrix.clone() for matrix in matrices]
        for fold in range(self.folds):
            held = self.fold_ids == fold
            mean = {key: float(values[~held].mean()) for key, values in grid.items()}
            name, alpha = max(grid, key=lambda key: (mean[key], -key[1]))
            fold_choices.append({
                "fold": fold, "fit_users": int((~held).sum()), "held_users": int(held.sum()),
                "signal": name, "alpha": alpha, "fit_ndcg_at_20": mean[(name, alpha)],
            })
            for output, base, normal in zip(out_of_fold, matrices, normalized):
                output[held] = self.blend(base, normal, options[name], alpha)[held]
        return fold_choices, [self.evaluate(matrix) for matrix in out_of_fold]

    def evaluate(self, matrix):
        scores = {
            (user, item): float(matrix[row, col])
            for row, (user, items) in enumerate(zip(self.users, self.candidates))
            for col, item in enumerate(items)
        }
        result = evaluate_ranker(
            self.split, lambda user, item: scores[user, item], include_per_user=True,
        )
        if not math.isclose(result["metrics"]["ndcg_at_20"], float(self.objective(matrix).mean()), abs_tol=1e-12):
            raise ValueError("Vectorized selection and frozen evaluator disagree")
        return result
