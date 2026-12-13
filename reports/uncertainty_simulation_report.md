# Uncertainty-aware simulations: backtest

Every soccer match since 2019-20 (UEFA: 2021-22) plus this season's finished ones, walk-forward (refit every 28 days on earlier matches only). 'Point' = one Dixon-Coles fit's exact probabilities; 'simulations' = the same fit with each team's strength drawn from its uncertainty in every simulation (src/uncertainty/simulate.py; 20,000 simulations per match here, 100,000 live). Log loss, lower is better. Adopted when the gain is significant ON THE PUBLISHED MODEL (one-sided paired bootstrap, p < 0.05/8, Bonferroni) and better in most seasons: the simulations' shift (log simulated - log point) applied to the league's own walk-forward published-model probabilities (UEFA: the selected model; domestic: Dixon-Coles) vs those probabilities alone. (Added after the first run showed a large Dixon-Coles gain for UECL turning a cautious Elo model even more cautious -- e.g. Lincoln Red Imps 12% -> 21% at Monaco.)

| League | Matches | DC point | DC simulations | DC gain [95% CI] | Published-model matches | Published-model gain [95% CI] | p | Seasons better | Adopted |
|---|---|---|---|---|---|---|---|---|---|
| epl | 2804 | 0.9904 | 0.9902 | +0.0002 [-0.0006, +0.0010] | 2660 | +0.0008 [+0.0000, +0.0016] | 0.0248 | 5/7 | no |
| la_liga | 2817 | 0.9865 | 0.9872 | -0.0007 [-0.0014, +0.0000] | 2660 | -0.0004 [-0.0011, +0.0004] | 0.8433 | 2/7 | no |
| serie_a | 2804 | 0.9808 | 0.9815 | -0.0007 [-0.0015, +0.0001] | 2660 | -0.0001 [-0.0009, +0.0007] | 0.6388 | 4/7 | no |
| bundesliga | 2256 | 1.0034 | 1.0023 | +0.0011 [+0.0001, +0.0021] | 2142 | +0.0012 [+0.0002, +0.0021] | 0.0105 | 5/7 | no |
| ligue_1 | 2460 | 1.0085 | 1.0081 | +0.0004 [-0.0004, +0.0011] | 2337 | +0.0005 [-0.0003, +0.0013] | 0.0993 | 4/7 | no |
| ucl | 861 | 0.9198 | 0.9160 | +0.0038 [+0.0002, +0.0076] | 576 | -0.0076 [-0.0117, -0.0034] | 0.9998 | 0/5 | no |
| uel | 907 | 1.0063 | 1.0019 | +0.0044 [+0.0007, +0.0084] | 576 | -0.0044 [-0.0090, +0.0007] | 0.9553 | 1/5 | no |
| uecl | 819 | 1.0750 | 1.0604 | +0.0146 [+0.0089, +0.0211] | 488 | -0.0172 [-0.0250, -0.0097] | 1.0000 | 0/5 | no |
