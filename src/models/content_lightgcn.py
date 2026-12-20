"""BPR LightGCN with projected review content at the item input layer."""

from __future__ import annotations

import torch
from torch import nn
from torch.nn import functional as F

from .lightgcn_v2 import LightGCNv2


class ContentLightGCN(LightGCNv2):
    def __init__(
        self, graph, config, item_vectors, *, scale, dropout, projection_l2,
        hard_negative_weight, hard_negative_margin,
    ):
        super().__init__(
            graph, config, hard_negative_weight=hard_negative_weight,
            hard_negative_margin=hard_negative_margin,
        )
        if scale <= 0 or not 0 <= dropout < 1 or projection_l2 < 0:
            raise ValueError("Invalid content projection configuration")
        if item_vectors.ndim != 2 or item_vectors.shape[0] != len(graph.items):
            raise ValueError("Content rows must follow the graph's item order")
        self.register_buffer("item_vectors", F.normalize(item_vectors.to(torch.float32)))
        self.projection = nn.Linear(item_vectors.shape[1], config.embedding_dim, bias=False)
        initialization = torch.Generator().manual_seed(config.seed + 1200)
        nn.init.xavier_uniform_(self.projection.weight, generator=initialization)
        self.dropout_rng = torch.Generator().manual_seed(config.seed + 2200)
        self.scale = scale
        self.dropout = dropout
        self.projection_l2 = projection_l2

    def _layer_zero(self):
        content = self.projection(self.item_vectors)
        if self.training and self.dropout:
            keep = torch.rand(content.shape, generator=self.dropout_rng, device=content.device) >= self.dropout
            content = content * keep / (1 - self.dropout)
        users, items = self.initial_embeddings.split((len(self.graph.users), len(self.graph.items)))
        return torch.cat((users, items + self.scale * content))

    def _optimizer(self):
        return torch.optim.Adam(
            [
                {"params": [self.initial_embeddings]},
                {"params": self.projection.parameters(), "weight_decay": self.projection_l2},
            ],
            lr=self.config.learning_rate,
        )

    def make_scorer(self):
        training = self.training
        self.eval()
        try:
            return super().make_scorer()
        finally:
            self.train(training)
