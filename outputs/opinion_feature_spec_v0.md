# Aspect-opinion compatibility score

The simple fusion experiment combines a LightGCN score with a compatibility score
computed from review-level aspect and sentiment outputs. The ten aspect categories
are defined in the [aspect guide](aspect_guide_v0.md); `overall` is excluded.

For game `i` and aspect `a`, count positive, negative and neutral review-level
mentions. A mixed mention contributes 0.5 to positive and negative counts:

```text
s[i,a] = (positive - negative) / (positive + negative + neutral + 2)
```

For user `u`, let `n[u,a]` be the number of eligible reviews mentioning `a` and
`p[a]` its share among all eligible aspect mentions:

```text
w[u,a] = (n[u,a] + p[a]) / (sum_b n[u,b] + 1)
O(u,i) = (1 + sum_a w[u,a] * s[i,a]) / 2
```

The user weights represent the frequency of aspect mentions, not a direct measure
of preference. If either profile is unavailable, the opinion score is missing. The
simple fusion uses a per-user min?max-normalized LightGCN score `L`:

```text
score(u,i) = (1 - alpha) * L(u,i) + alpha * O(u,i)  # if O is available
score(u,i) = L(u,i)                                # otherwise
```

`alpha` is selected on validation; `alpha=0` preserves the original ranking.
Text must be available before the relevant cutoff. The initial experiment uses
English reviews of at least 20 whitespace tokens and excludes target reviews.
The later review-aware reranker uses a different feature and text-eligibility
protocol; see the [final report](../output/submission/Group09_Finalreport.pdf).

Implementation: `scripts/opinion_profiles.py` and `src/models/opinion_fusion.py`.
