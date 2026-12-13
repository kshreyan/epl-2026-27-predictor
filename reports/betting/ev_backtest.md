# +EV legs and parlays -- backtest on this season's real odds

Every finished match 2026-08-28 to 2026-12-13 with a bookmaker odds snapshot in git history taken >= 1h before kickoff. A leg is +EV when p_true x best sportsbook price - 1 >= 2% (prices above 15 excluded; exchanges excluded). Flat 1-unit stakes. ROI and closing-line-value (CLV, vs Pinnacle's last pre-kickoff fair price) with paired-bootstrap 95% CIs. See src/betting/ev.py for the exact rules, fixed before this was run.

References: **model** = our published model-only probability; **pinnacle** = Pinnacle's margin-free price; **consensus** = every other bookmaker's margin-free price, averaged.

## Single legs

| reference   |   bets | hit_rate   |   avg_odds | claimed_ev   | roi     | roi_lo   | roi_hi   |   n_clv | avg_clv   | clv_lo   | clv_hi   |
|:------------|-------:|:-----------|-----------:|:-------------|:--------|:---------|:---------|--------:|:----------|:---------|:---------|
| consensus   |     12 | 25%        |       6.95 | +5.9%        | -2.3%   | -100.0%  | +104.0%  |       1 | -29.1%    |          |          |
| model       |   1277 | 30%        |       4.23 | +41.2%       | -10.9%  | -19.9%   | -2.0%    |      65 | -6.9%     | -8.7%    | -5.2%    |
| pinnacle    |      2 | 0%         |       6.15 | +6.1%        | -100.0% | -100.0%  | -100.0%  |       0 |           |          |          |

## By EV threshold

| reference   |   min_ev |   bets | hit_rate   |   avg_odds | claimed_ev   | roi     | roi_lo   | roi_hi   |   n_clv | avg_clv   | clv_lo   | clv_hi   |
|:------------|---------:|-------:|:-----------|-----------:|:-------------|:--------|:---------|:---------|--------:|:----------|:---------|:---------|
| consensus   |     0    |     18 | 33%        |       6.11 | +4.1%        | +33.7%  | -52.2%   | +129.3%  |       1 | -29.1%    |          |          |
| model       |     0    |   1378 | 31%        |       4.12 | +38.3%       | -9.5%   | -17.9%   | -0.7%    |      71 | -6.7%     | -8.3%    | -5.1%    |
| pinnacle    |     0    |      4 | 0%         |       5.35 | +3.9%        | -100.0% | -100.0%  | -100.0%  |       1 | +9.3%     |          |          |
| consensus   |     0.02 |     12 | 25%        |       6.95 | +5.9%        | -2.3%   | -100.0%  | +104.0%  |       1 | -29.1%    |          |          |
| model       |     0.02 |   1277 | 30%        |       4.23 | +41.2%       | -10.9%  | -19.5%   | -1.0%    |      65 | -6.9%     | -8.8%    | -5.2%    |
| pinnacle    |     0.02 |      2 | 0%         |       6.15 | +6.1%        | -100.0% | -100.0%  | -100.0%  |       0 |           |          |          |
| consensus   |     0.05 |      5 | 0%         |       9.61 | +9.7%        | -100.0% | -100.0%  | -100.0%  |       1 | -29.1%    |          |          |
| model       |     0.05 |   1133 | 29%        |       4.39 | +46.0%       | -10.5%  | -20.6%   | -0.0%    |      57 | -6.8%     | -8.9%    | -4.9%    |
| pinnacle    |     0.05 |      1 | 0%         |       6    | +9.1%        | -100.0% |          |          |       0 |           |          |          |
| consensus   |     0.1  |      3 | 0%         |      11.93 | +12.0%       | -100.0% | -100.0%  | -100.0%  |       1 | -29.1%    |          |          |
| model       |     0.1  |    943 | 26%        |       4.71 | +53.8%       | -13.8%  | -24.5%   | -2.1%    |      45 | -7.8%     | -10.3%   | -5.6%    |

## By league

| reference   | league     |   bets | hit_rate   |   avg_odds | claimed_ev   | roi     | roi_lo   | roi_hi   |   n_clv | avg_clv   | clv_lo   | clv_hi   |
|:------------|:-----------|-------:|:-----------|-----------:|:-------------|:--------|:---------|:---------|--------:|:----------|:---------|:---------|
| consensus   | bundesliga |      5 | 0%         |       6.47 | +5.2%        | -100.0% | -100.0%  | -100.0%  |       0 |           |          |          |
| consensus   | la_liga    |      1 | 0%         |       9.78 | +11.9%       | -100.0% |          |          |       0 |           |          |          |
| consensus   | nba        |      4 | 75%        |       4.43 | +3.5%        | +193.0% | +2.5%    | +333.0%  |       0 |           |          |          |
| consensus   | ncaab      |      1 | 0%         |       8.5  | +6.3%        | -100.0% |          |          |       0 |           |          |          |
| consensus   | uecl       |      1 | 0%         |      15    | +12.9%       | -100.0% |          |          |       1 | -29.1%    |          |          |
| model       | bundesliga |     62 | 27%        |       5.31 | +22.6%       | +17.9%  | -33.1%   | +74.8%   |       0 |           |          |          |
| model       | epl        |    145 | 32%        |       4.04 | +26.5%       | +12.0%  | -16.8%   | +42.1%   |       0 |           |          |          |
| model       | la_liga    |     34 | 15%        |       5.35 | +26.9%       | -48.8%  | -88.2%   | -3.4%    |       1 | -9.9%     |          |          |
| model       | ligue_1    |     78 | 28%        |       4.15 | +20.3%       | -19.0%  | -49.1%   | +14.7%   |       3 | -1.7%     | -6.9%    | +3.0%    |
| model       | nba        |     74 | 42%        |       2.62 | +19.1%       | -4.3%   | -32.8%   | +25.0%   |       0 |           |          |          |
| model       | ncaab      |    396 | 35%        |       4.1  | +41.3%       | -14.9%  | -29.7%   | +1.5%    |      40 | -5.2%     | -6.7%    | -3.7%    |
| model       | ncaaf      |    220 | 27%        |       4.4  | +68.4%       | -6.6%   | -29.7%   | +19.7%   |       0 |           |          |          |
| model       | nfl        |     70 | 37%        |       3.28 | +33.5%       | -14.0%  | -41.7%   | +16.6%   |       1 | -0.5%     |          |          |
| model       | serie_a    |     71 | 20%        |       4.12 | +16.1%       | -29.2%  | -64.4%   | +12.0%   |       0 |           |          |          |
| model       | ucl        |     16 | 19%        |       3.16 | +34.1%       | -56.2%  | -100.0%  | -7.5%    |       6 | -6.7%     | -11.0%   | -1.8%    |
| model       | uecl       |     56 | 14%        |       5.55 | +75.8%       | -28.7%  | -73.9%   | +26.6%   |      14 | -13.4%    | -18.7%   | -8.3%    |
| model       | uel        |     55 | 20%        |       5.67 | +69.1%       | -6.5%   | -55.5%   | +50.6%   |       0 |           |          |          |
| pinnacle    | nba        |      1 | 0%         |       6    | +9.1%        | -100.0% |          |          |       0 |           |          |          |
| pinnacle    | ncaaf      |      1 | 0%         |       6.3  | +3.2%        | -100.0% |          |          |       0 |           |          |          |

## Parlays (daily round-robins of the best leg per match, all leagues pooled)

| reference   |   legs_per_parlay |   parlays | hit_rate   | claimed_ev   | roi     | roi_lo   | roi_hi   |   biggest_win |
|:------------|------------------:|----------:|:-----------|:-------------|:--------|:---------|:---------|--------------:|
| consensus   |                 2 |         8 | 12%        | +11.7%       | +74.4%  | -100.0%  | +423.3%  |         12.95 |
| consensus   |                 3 |         4 | 0%         | +17.6%       | -100.0% | -100.0%  | -100.0%  |         -1    |
| model       |                 2 |       755 | 7%         | +306.1%      | +14.5%  | -21.9%   | +53.7%   |         60.25 |
| model       |                 3 |       970 | 2%         | +908.9%      | +27.9%  | -49.6%   | +132.7%  |        351.19 |
| pinnacle    |                 2 |         1 | 0%         | +12.6%       | -100.0% |          |          |         -1    |
| pinnacle    |                 3 |         0 |            |              |         |          |          |               |

