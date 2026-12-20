"""Cutoff-aware positive edge weights and explicit negatives for collaborative filtering."""

from __future__ import annotations

from dataclasses import dataclass
import math

import torch

from webmining.evaluation import RankingSplit

from .interaction_graph import InteractionGraph

SECONDS_PER_YEAR = 365 * 86400


@dataclass(frozen=True)
class WeightedHistory:
    graph: InteractionGraph
    cutoff: float
    positive_timestamps: dict[tuple[str, str], float]
    negative_items_by_user: dict[str, frozenset[str]]

    @classmethod
    def from_split(cls, split: RankingSplit, cutoff: float) -> WeightedHistory:
        """Use interaction availability, which can precede availability of review text."""
        if not math.isfinite(cutoff):
            raise ValueError("Expected a finite UTC cutoff")
        targets = {row["review_id"] for row in split.targets}
        timestamps: dict[tuple[str, str], float] = {}
        negatives: dict[str, set[str]] = {}
        for row in split.history_rows:
            timestamp = row["timestamp"]
            available = row.get("available_after_utc", timestamp)
            if (
                not isinstance(timestamp, (int, float)) or not math.isfinite(timestamp)
                or not isinstance(available, (int, float)) or not math.isfinite(available)
            ):
                raise ValueError(f"Invalid interaction time in review {row['review_id']}")
            if row["review_id"] in targets or max(timestamp, available) >= cutoff:
                raise ValueError(f"Interaction crosses the cutoff or is held out: {row['review_id']}")
            user, item = row["user_id"], row["item_id"]
            if row["positive_interaction"]:
                key = (user, item)
                timestamps[key] = max(timestamp, timestamps.get(key, timestamp))
            else:
                negatives.setdefault(user, set()).add(item)

        if timestamps.keys() != split.positive_edges:
            raise ValueError("Cutoff-checked history and evaluator disagree on positive edges")
        graph = InteractionGraph(split.positive_edges)
        hard_negatives = {
            user: frozenset(item for item in items & split.warm_items if (user, item) not in timestamps)
            for user, items in negatives.items() if user in graph.user_nodes
        }
        return cls(graph, cutoff, timestamps, hard_negatives)

    def matrix(self, gamma: float) -> torch.Tensor:
        """One weight per distinct positive edge, using the latest positive timestamp."""
        if not math.isfinite(gamma) or gamma < 0:
            raise ValueError("Gamma must be finite and nonnegative")
        graph = self.graph
        offset = len(graph.users)
        matrix = torch.zeros((offset, len(graph.items)), dtype=torch.float64)
        for (user, item), timestamp in self.positive_timestamps.items():
            exponent = -gamma * (self.cutoff - timestamp) / SECONDS_PER_YEAR
            matrix[graph.user_nodes[user], graph.item_nodes[item] - offset] = math.exp(exponent)
        return matrix
