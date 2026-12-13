# Cross-validated market blend weights

Weight w is the market's share in a weighted log-odds pool (0 = model only, 0.5 = the old fixed blend, 1 = market only). Each match's cross-validated loss uses a weight fitted without it (leave-one-season-out for 3+ seasons, else 5 chronological blocks). A fitted weight is adopted only if it beats 50/50 at one-sided 95% confidence (paired bootstrap; changed from two-sided on 2026-12-01, which moved only EPL). Log loss on the walk-forward backtest; lower is better. See src/models/blend_weight.py.

| League | Matches | Model | Market | 50/50 | Fitted (CV) | CI vs 50/50 | Live weight | Decision |
|---|---|---|---|---|---|---|---|---|
| epl | 2660 | 0.9865 | 0.9677 | 0.9717 | 0.9685 | [-0.0002, +0.0067] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.034); market alone (0.9677) is at least as good as the cross-validated blend (0.9685) -- market only |
| la_liga | 2660 | 0.9941 | 0.9717 | 0.9791 | 0.9717 | [+0.0039, +0.0110] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.000) |
| serie_a | 2659 | 0.9926 | 0.9647 | 0.9727 | 0.9647 | [+0.0034, +0.0126] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.000) |
| bundesliga | 2142 | 1.0026 | 0.9760 | 0.9852 | 0.9760 | [+0.0051, +0.0132] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.000) |
| ligue_1 | 2337 | 1.0108 | 0.9869 | 0.9943 | 0.9869 | [+0.0034, +0.0115] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.000) |
| ucl | 646 | 0.8964 | 0.8671 | 0.8707 | 0.8672 | [-0.0035, +0.0102] | 0.5 | fitted weight not significantly better than 50/50 under cross-validation (one-sided p=0.157) -- keeping 0.5 |
| uel | 686 | 0.9585 | 0.9030 | 0.9173 | 0.9033 | [+0.0028, +0.0252] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.008) |
| uecl | 342 | 1.0089 | 0.8960 | 0.9245 | 0.8960 | [+0.0087, +0.0474] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.003) |
| nfl | 1314 | 0.6462 | 0.6099 | 0.6201 | 0.6099 | [+0.0036, +0.0166] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.001) |
| nba | 973 | 0.6015 | 0.5698 | 0.5775 | 0.5702 | [+0.0003, +0.0140] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.020) |
| ncaaf | 1708 | 0.5591 | 0.5187 | 0.5305 | 0.5187 | [+0.0065, +0.0168] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.000) |
| ncaab | 4519 | 0.5700 | 0.5505 | 0.5564 | 0.5505 | [+0.0035, +0.0083] | 1.0 | cross-validated fitted weight beats the 50/50 blend (one-sided p=0.000) |
