# NBA Rest-Day Adjustment Signal Report

Generated: 2026-12-07T03:24:44+00:00

Real held-out-season test: real rest-day differential (capped at 5, derived purely from real game dates) tested against real season 2025-26's outcomes, on top of Elo-only (this league's own real moneyline backtest winner). n=1245 real games.

- Elo-only mean log loss: 0.60661
- Elo + rest-adjusted log loss: 0.60147
- rest_diff coefficient: 0.02947
- Bootstrap 95% CI: [-0.09891, +0.15973]

## Verdict

**No significant edge found.** The rest adjustment is not wired into live predictions; Elo-only remains primary. A real, honest result, not a bug.
