"""Dense collaborative filters for the fixed warm-game catalogue."""

from __future__ import annotations

import math

import torch

from .interaction_graph import InteractionGraph


class MatrixRanker:
    """Expose a precomputed user-item matrix through the shared score interface."""

    def __init__(self, graph: InteractionGraph, scores: torch.Tensor) -> None:
        self.graph = graph
        self.values = scores.tolist()

    def score(self, user_id: str, item_id: str) -> float:
        user = self.graph.user_nodes.get(user_id)
        item = self.graph.item_nodes.get(item_id)
        if user is None or item is None:
            return 0.0
        return self.values[user][item - len(self.graph.users)]


class RecencyPopularity:
    def __init__(self, graph: InteractionGraph, weights: torch.Tensor) -> None:
        self.scores = dict(zip(graph.items, weights.sum(dim=0).tolist(), strict=True))

    def score(self, user_id: str, item_id: str) -> float:
        return self.scores.get(item_id, 0.0)


class EASE(MatrixRanker):
    """Closed-form EASE^R. Divide each precision-matrix column by its diagonal."""

    def __init__(self, graph: InteractionGraph, interactions: torch.Tensor, regularization: float) -> None:
        if not math.isfinite(regularization) or regularization <= 0:
            raise ValueError("EASE regularization must be finite and positive")
        identity = torch.eye(interactions.shape[1], dtype=interactions.dtype)
        gram = interactions.T @ interactions
        precision = torch.linalg.solve(gram + regularization * identity, identity)
        self.coefficients = identity - precision / precision.diagonal()
        self.coefficients.fill_diagonal_(0)
        super().__init__(graph, interactions @ self.coefficients)


def _row_probabilities(weights: torch.Tensor) -> torch.Tensor:
    totals = weights.sum(dim=1, keepdim=True)
    return weights / torch.where(totals > 0, totals, 1.0)


class RP3Beta(MatrixRanker):
    """Three-step walk user → game → user → game with destination degree damping."""

    def __init__(self, graph: InteractionGraph, interactions: torch.Tensor, beta: float) -> None:
        if not math.isfinite(beta) or beta < 0:
            raise ValueError("RP3Beta beta must be finite and nonnegative")
        user_to_item = _row_probabilities(interactions)
        item_to_user = _row_probabilities(interactions.T)
        walks = user_to_item @ (item_to_user @ user_to_item)
        # Degree counts distinct positive edges even when the transitions are time-weighted.
        degree = torch.bincount(
            torch.tensor([item - len(graph.users) for _, item in graph.edges], dtype=torch.long),
            minlength=len(graph.items),
        )
        super().__init__(graph, walks / degree.clamp_min(1).to(walks.dtype).pow(beta))
