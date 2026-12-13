"""+EV leg finding and parlay tools (added 2026-12-13).

ev.py          -- shared rules: what counts as a +EV leg, de-vigging, parlay maths
ev_backtest.py -- did those rules make money on this season's real odds history?
ev_finder.py   -- today's +EV legs for upcoming matches, logged for honest scoring

Not betting advice. A leg is "+EV" only relative to a probability estimate;
the backtest says which estimates have actually been right.
"""
