"""Self-improving post-mortem loop (added 2026-12-13).

Every week, for every league:
1. postmortem.py -- score each finished match's published pre-kickoff
   prediction against the result, the market and the match's own stats,
   and attribute every miss (upset / model error / unlucky).
2. corrections.py -- candidate corrections for systematic error
   (over/under-confidence, home/draw/away bias, per-team misjudgment).
3. loop.py -- walk-forward test of every candidate on matches it never
   saw; the current champion is replaced only when a challenger is
   significantly better (paired bootstrap, Bonferroni across candidates)
   and does not hurt this season's live matches; a champion that stops
   helping is rolled back. Champions are refit on all data each week, so
   every cycle learns from the previous week's misses.
4. apply.py -- applies each league's champion to not-yet-kicked-off
   predictions (keeping the raw model output alongside), then re-blends
   with the market.

Accuracy ceilings are real: bookmakers' own picks are right ~50-58% of the
time in soccer and ~65-75% in US sports. The loop's target is to never be
worse than the market, remove systematic bias, and surface a betting edge
only where one is statistically demonstrated.
"""
