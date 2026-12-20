# Phase 1 collaborative filtering upgrade

Snapshot 2 validation only. The shared evaluator ranked the full unseen warm catalogue.
All stochastic models used seeds 2026, 2027 and 2028.
Highest selected NDCG@20 was 0.3118 for RP3Beta.
The paired difference versus original LightGCN was +0.0793 with a 95% interval of [+0.0576, +0.1016].

| Model | Selected settings | Recall@10 | Recall@20 | NDCG@10 | NDCG@20 | Δ NDCG@20 (95% paired CI) |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Popularity |  | 0.3044 | 0.5062 | 0.1545 | 0.2057 | -0.0269 [-0.0574, +0.0035] |
| PPR | restart=0.15, tolerance=1e-10, max_iterations=250 | 0.3752 | 0.5540 | 0.1931 | 0.2376 | +0.0051 [-0.0211, +0.0319] |
| RecencyPopularity | gamma=1.5 | 0.3540 | 0.5044 | 0.2064 | 0.2441 | +0.0115 [-0.0201, +0.0456] |
| EASE | gamma=0.5, lambda=100 | 0.4248 | 0.5947 | 0.2631 | 0.3058 | +0.0732 [+0.0518, +0.0956] |
| EASE binary | gamma=0.0, lambda=50 | 0.4177 | 0.5912 | 0.2293 | 0.2731 | +0.0406 [+0.0255, +0.0564] |
| RP3Beta | gamma=0.5, beta=0.2 | 0.4442 | 0.6159 | 0.2690 | 0.3118 | +0.0793 [+0.0576, +0.1016] |
| RP3Beta binary | gamma=0.0, beta=0.4 | 0.4265 | 0.6106 | 0.2373 | 0.2839 | +0.0513 [+0.0357, +0.0671] |
| LightGCN original | embedding_dim=32, layers=2, epochs=30, batch_size=256, learning_rate=0.01, regularization=0.0001, seed=2026 | 0.3457 | 0.5310 | 0.1859 | 0.2326 | +0.0000 [+0.0000, +0.0000] |
| LightGCN v2 softmax | tau=0.5, gamma=0.0, explicit_negatives=False, epochs=10 | 0.3369 | 0.5015 | 0.1791 | 0.2205 | -0.0121 [-0.0221, -0.0020] |
| LightGCN v2 softmax + decay | tau=0.5, gamma=0.25, explicit_negatives=False, epochs=10 | 0.3215 | 0.4985 | 0.1725 | 0.2173 | -0.0153 [-0.0251, -0.0055] |
| LightGCN v2 BPR | tau=None, gamma=0.0, explicit_negatives=False, epochs=10 | 0.3829 | 0.5628 | 0.2032 | 0.2485 | +0.0159 [+0.0061, +0.0261] |
| LightGCN v2 decay | tau=None, gamma=0.25, explicit_negatives=False, epochs=10 | 0.3870 | 0.5611 | 0.2048 | 0.2486 | +0.0160 [+0.0056, +0.0266] |
| LightGCN v2 negatives | tau=None, gamma=0.0, explicit_negatives=True, epochs=10 | 0.3841 | 0.5634 | 0.2042 | 0.2493 | +0.0167 [+0.0066, +0.0266] |
| LightGCN v2 decay + negatives | tau=None, gamma=0.25, explicit_negatives=True, epochs=10 | 0.3853 | 0.5587 | 0.2053 | 0.2489 | +0.0163 [+0.0065, +0.0265] |
| LightGCN v2 softmax + negatives | tau=0.5, gamma=0.0, explicit_negatives=True, epochs=10 | 0.3357 | 0.5038 | 0.1797 | 0.2219 | -0.0107 [-0.0206, -0.0010] |
| LightGCN v2 full | tau=0.5, gamma=0.25, explicit_negatives=True, epochs=10 | 0.3233 | 0.4956 | 0.1733 | 0.2168 | -0.0158 [-0.0258, -0.0058] |

## Target-game popularity subgroups

| Model | Group | Users | Recall@20 | NDCG@20 | Δ NDCG@20 (95% paired CI) |
| --- | --- | ---: | ---: | ---: | --- |
| Popularity | <=50 | 114 | 0.0000 | 0.0000 | -0.1822 [-0.2241, -0.1433] |
| Popularity | 51-100 | 179 | 0.0782 | 0.0183 | -0.2137 [-0.2563, -0.1733] |
| Popularity | >100 | 272 | 1.0000 | 0.4152 | +0.1612 [+0.1249, +0.1984] |
| PPR | <=50 | 114 | 0.0263 | 0.0068 | -0.1753 [-0.2142, -0.1389] |
| PPR | 51-100 | 179 | 0.2682 | 0.0709 | -0.1611 [-0.1934, -0.1299] |
| PPR | >100 | 272 | 0.9632 | 0.4441 | +0.1900 [+0.1580, +0.2227] |
| RecencyPopularity | <=50 | 114 | 0.0000 | 0.0000 | -0.1822 [-0.2241, -0.1433] |
| RecencyPopularity | 51-100 | 179 | 0.2067 | 0.0499 | -0.1821 [-0.2242, -0.1401] |
| RecencyPopularity | >100 | 272 | 0.9118 | 0.4742 | +0.2202 [+0.1730, +0.2662] |
| EASE | <=50 | 114 | 0.2982 | 0.1190 | -0.0631 [-0.0934, -0.0341] |
| EASE | 51-100 | 179 | 0.5140 | 0.2249 | -0.0071 [-0.0355, +0.0219] |
| EASE | >100 | 272 | 0.7721 | 0.4373 | +0.1832 [+0.1458, +0.2180] |
| EASE binary | <=50 | 114 | 0.3158 | 0.1249 | -0.0572 [-0.0798, -0.0336] |
| EASE binary | 51-100 | 179 | 0.5419 | 0.2275 | -0.0045 [-0.0257, +0.0168] |
| EASE binary | >100 | 272 | 0.7390 | 0.3653 | +0.1112 [+0.0878, +0.1346] |
| RP3Beta | <=50 | 114 | 0.3070 | 0.1493 | -0.0328 [-0.0663, +0.0046] |
| RP3Beta | 51-100 | 179 | 0.5028 | 0.2159 | -0.0162 [-0.0436, +0.0107] |
| RP3Beta | >100 | 272 | 0.8199 | 0.4431 | +0.1891 [+0.1533, +0.2238] |
| RP3Beta binary | <=50 | 114 | 0.3246 | 0.1405 | -0.0417 [-0.0681, -0.0135] |
| RP3Beta binary | 51-100 | 179 | 0.4916 | 0.2128 | -0.0193 [-0.0418, +0.0043] |
| RP3Beta binary | >100 | 272 | 0.8088 | 0.3907 | +0.1367 [+0.1149, +0.1600] |
| LightGCN original | <=50 | 114 | 0.4591 | 0.1822 | +0.0000 [+0.0000, +0.0000] |
| LightGCN original | 51-100 | 179 | 0.5214 | 0.2320 | +0.0000 [+0.0000, +0.0000] |
| LightGCN original | >100 | 272 | 0.5674 | 0.2541 | +0.0000 [+0.0000, +0.0000] |
| LightGCN v2 softmax | <=50 | 114 | 0.4912 | 0.2142 | +0.0320 [+0.0139, +0.0498] |
| LightGCN v2 softmax | 51-100 | 179 | 0.4730 | 0.2286 | -0.0035 [-0.0201, +0.0134] |
| LightGCN v2 softmax | >100 | 272 | 0.5245 | 0.2178 | -0.0363 [-0.0514, -0.0202] |
| LightGCN v2 softmax + decay | <=50 | 114 | 0.4678 | 0.1976 | +0.0154 [-0.0021, +0.0326] |
| LightGCN v2 softmax + decay | 51-100 | 179 | 0.4823 | 0.2242 | -0.0078 [-0.0256, +0.0102] |
| LightGCN v2 softmax + decay | >100 | 272 | 0.5221 | 0.2209 | -0.0331 [-0.0476, -0.0171] |
| LightGCN v2 BPR | <=50 | 114 | 0.4474 | 0.1548 | -0.0274 [-0.0469, -0.0090] |
| LightGCN v2 BPR | 51-100 | 179 | 0.5326 | 0.2222 | -0.0098 [-0.0250, +0.0061] |
| LightGCN v2 BPR | >100 | 272 | 0.6311 | 0.3051 | +0.0510 [+0.0359, +0.0666] |
| LightGCN v2 decay | <=50 | 114 | 0.4152 | 0.1503 | -0.0318 [-0.0502, -0.0142] |
| LightGCN v2 decay | 51-100 | 179 | 0.5326 | 0.2229 | -0.0091 [-0.0243, +0.0060] |
| LightGCN v2 decay | >100 | 272 | 0.6409 | 0.3066 | +0.0526 [+0.0379, +0.0677] |
| LightGCN v2 negatives | <=50 | 114 | 0.4415 | 0.1547 | -0.0275 [-0.0481, -0.0069] |
| LightGCN v2 negatives | 51-100 | 179 | 0.5270 | 0.2241 | -0.0080 [-0.0229, +0.0070] |
| LightGCN v2 negatives | >100 | 272 | 0.6385 | 0.3056 | +0.0515 [+0.0359, +0.0667] |
| LightGCN v2 decay + negatives | <=50 | 114 | 0.4152 | 0.1510 | -0.0312 [-0.0502, -0.0132] |
| LightGCN v2 decay + negatives | 51-100 | 179 | 0.5270 | 0.2260 | -0.0060 [-0.0211, +0.0094] |
| LightGCN v2 decay + negatives | >100 | 272 | 0.6397 | 0.3050 | +0.0510 [+0.0356, +0.0653] |
| LightGCN v2 softmax + negatives | <=50 | 114 | 0.4825 | 0.2178 | +0.0356 [+0.0161, +0.0546] |
| LightGCN v2 softmax + negatives | 51-100 | 179 | 0.4804 | 0.2288 | -0.0032 [-0.0194, +0.0135] |
| LightGCN v2 softmax + negatives | >100 | 272 | 0.5282 | 0.2190 | -0.0351 [-0.0498, -0.0197] |
| LightGCN v2 full | <=50 | 114 | 0.4591 | 0.1987 | +0.0166 [-0.0006, +0.0337] |
| LightGCN v2 full | 51-100 | 179 | 0.4860 | 0.2236 | -0.0084 [-0.0257, +0.0085] |
| LightGCN v2 full | >100 | 272 | 0.5172 | 0.2199 | -0.0342 [-0.0490, -0.0187] |

## Protocol

- EASE jointly searched lambda and gamma. RP3Beta jointly searched beta and gamma. Binary rows select gamma zero.
- LightGCN v2 first selected tau and epoch on softmax alone, then searched gamma with tau fixed.
  Decay-enabled ablations use the best positive gamma. The gamma-zero control is included in the grid.
  All ablation cells select checkpoints on validation with the same three seeds and reuse the selected tau and gamma.
- Explicit negatives are warm games with historical negative reviews. Their pairwise hinge penalty uses the positive anchor.
  Training uses interaction availability. The shared evaluator uses every seen review to screen recommendation candidates.
- The paired bootstrap uses 2,000 user resamples and differences averaged over matched seeds.
  The intervals describe selected configurations on the tuning split. Independent testing is needed for confirmation.

Code commit `3b3298cef564acc9f3301841cfe871b065538c2f`.

Evaluation manifest SHA-256 `5ff5d2f7166c2d7067e3213f813deb0b8f7ff0aa20f5f75597f619a0b1de2809`.

Total runtime 403.9 seconds.

[Metrics](metrics.json) contains all trials, selected metrics, and provenance. The [Kaggle output](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-phase1-cf-validation-3b3298c/output) includes ranks for each selected model and seed.
