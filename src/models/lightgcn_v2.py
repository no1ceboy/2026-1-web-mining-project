"""LightGCN ablations for full-softmax, weighted adjacency and explicit negatives."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Set
import math
import random

import torch
from torch.nn import functional as F

from .interaction_graph import InteractionGraph
from .lightgcn import LightGCN, LightGCNConfig


def symmetric_weighted_adjacency(weights: torch.Tensor) -> torch.Tensor:
    """Return the sparse symmetric normalization D^(-1/2) A D^(-1/2)."""
    users, items = weights.nonzero(as_tuple=True)
    user_degree, item_degree = weights.sum(dim=1), weights.sum(dim=0)
    normalized = weights[users, items] / (user_degree[users] * item_degree[items]).sqrt()
    offset = weights.shape[0]
    left = torch.cat((users, items + offset))
    right = torch.cat((items + offset, users))
    size = sum(weights.shape)
    return torch.sparse_coo_tensor(
        torch.stack((left, right)), normalized.repeat(2).to(torch.float32), (size, size)
    ).coalesce()


class LightGCNv2(LightGCN):
    """Use the original LightGCN propagation and make each change independently optional."""

    def __init__(
        self, graph: InteractionGraph, config: LightGCNConfig, *,
        temperature: float | None = None, edge_weights: torch.Tensor | None = None,
        hard_negative_weight: float = 0.0, hard_negative_margin: float = 0.2,
    ) -> None:
        super().__init__(graph, config)
        if temperature is not None and (not math.isfinite(temperature) or temperature <= 0):
            raise ValueError("Softmax temperature must be finite and positive")
        if any(not math.isfinite(x) or x < 0 for x in (hard_negative_weight, hard_negative_margin)):
            raise ValueError("Hard negative weight and margin must be finite and nonnegative")
        self.temperature = temperature
        self.hard_negative_weight = hard_negative_weight
        self.hard_negative_margin = hard_negative_margin
        if edge_weights is not None:
            if edge_weights.shape != (len(graph.users), len(graph.items)):
                raise ValueError("Edge weight matrix has the wrong shape")
            self.adjacency = symmetric_weighted_adjacency(edge_weights)

    def _optimizer(self) -> torch.optim.Optimizer:
        return torch.optim.Adam(self.parameters(), lr=self.config.learning_rate)

    def fit_checkpoints(
        self, seen_items_by_user: Mapping[str, Set[str]],
        negative_items_by_user: Mapping[str, Set[str]], epochs: tuple[int, ...],
    ) -> Iterator[tuple[int, dict]]:
        """Yield requested epochs while retaining a single optimizer and RNG state."""
        if not epochs or min(epochs) < 1 or max(epochs) > self.config.epochs:
            raise ValueError("Checkpoint epochs must be within the requested training run")
        config = self.config
        graph = self.graph
        pools = self._negative_pools(seen_items_by_user)
        user_count = len(graph.users)
        observed_negative = [
            tuple(graph.item_nodes[item] for item in sorted(negative_items_by_user.get(user, ()))
                  if item in graph.item_nodes and item in seen_items_by_user.get(user, ())
                  and graph.item_nodes[item] not in graph.neighbors[node])
            for node, user in enumerate(graph.users)
        ]
        pairs = [(user, item) for user, item in graph.edges if pools[user]]
        if not pairs:
            raise ValueError("LightGCN requires a positive edge with an unobserved warm game")
        unseen = torch.zeros((user_count, len(graph.items)), dtype=torch.bool)
        for user, items in enumerate(pools):
            unseen[user, [item - user_count for item in items]] = True

        rng = random.Random(config.seed)
        hard_rng = random.Random(config.seed + 1)
        optimizer = self._optimizer()
        hard_pairs = sum(bool(observed_negative[user]) for user, _ in pairs) if self.hard_negative_weight else 0
        for epoch in range(1, max(epochs) + 1):
            rng.shuffle(pairs)
            epoch_loss = 0.0
            for start in range(0, len(pairs), config.batch_size):
                batch = pairs[start:start + config.batch_size]
                users, positives = zip(*batch)
                user_nodes = torch.tensor(users)
                pos_nodes = torch.tensor(positives)

                optimizer.zero_grad()
                embeddings = self()
                users_emb = embeddings[user_nodes]
                pos_emb = embeddings[pos_nodes]
                initial = self.initial_embeddings
                reg = initial[user_nodes].square().sum() + initial[pos_nodes].square().sum()
                if self.temperature is None:
                    negatives = torch.tensor([rng.choice(pools[user]) for user in users])
                    margins = (users_emb * (pos_emb - embeddings[negatives])).sum(dim=1)
                    main_loss = F.softplus(-margins).mean()
                    reg = reg + initial[negatives].square().sum()
                else:
                    # Every unobserved warm game is a negative class. Include just the current positive anchor.
                    allowed = unseen[user_nodes].clone()
                    positive_columns = pos_nodes - user_count
                    allowed.scatter_(1, positive_columns[:, None], True)
                    logits = (users_emb @ embeddings[user_count:].T) / self.temperature
                    main_loss = F.cross_entropy(logits.masked_fill(~allowed, -torch.inf), positive_columns)
                    # Normalize catalogue regularization by its size so it is independent of batch size.
                    reg = reg + len(batch) * initial[user_count:].square().sum(dim=1).mean()

                loss = main_loss + config.regularization * reg / (2 * len(batch))
                if hard_pairs:
                    rows, hard_items = [], []
                    for index, user in enumerate(users):
                        if observed_negative[user]:
                            rows.append(index)
                            hard_items.append(hard_rng.choice(observed_negative[user]))
                    if rows:
                        margins = (users_emb[rows] * (pos_emb[rows] - embeddings[hard_items])).sum(dim=1)
                        penalty = F.relu(self.hard_negative_margin - margins).sum() / len(batch)
                        loss = loss + self.hard_negative_weight * penalty
                loss.backward()
                optimizer.step()
                epoch_loss += float(loss.detach()) * len(batch)

            mean_loss = epoch_loss / len(pairs)
            if not math.isfinite(mean_loss):
                raise RuntimeError("LightGCN produced a non-finite training loss")
            if epoch in epochs:
                yield epoch, {
                    "mean_loss": mean_loss,
                    "positive_edges_per_epoch": len(pairs),
                    "hard_negative_pairs_per_epoch": hard_pairs,
                }
