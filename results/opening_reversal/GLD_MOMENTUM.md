# GLD intraday momentum (2019-01 .. 2026-12-07)

**Verdict (written by hand after the run; a rerun drops this paragraph).**
- 2026 is unusual. GLD intraday momentum was weak in 2019-2025: noise-area 0.38, last-30-min
  -0.05, add-on rule 0.14-0.41, anchor-z 0.25-0.74. Equity indices are where the established
  intraday momentum lives (QQQ noise-area 1.26, SPY 0.96). In 2026 every GLD session is in
  GLD's top realized-vol tercile (31% annualized at the end of the sample), and gold fell, so the
  short side made almost all of it (R1 z2.0 shorts +10.3%, longs +2.4%).
- One rule passes the pre-registered test without a gate: R1 anchor-z at |z| >= 2.5. Sharpe
  0.74 over 2019-2025 (6 of 7 years positive) and 1.83 in 2026. Daily P&L is ~uncorrelated with
  the SPY add-on (-0.11..0.05) and with SPY (-0.15..0.03).
- It is a trend-day catcher. About 90 trades a year, win rate ~47%, average win 40-75 bp,
  average loss 27-48 bp. Without its best 1% of days, 2019-2025 Sharpe is -0.14. The best 5
  days of 2026 made 11.5% of 12.3%. Missing a few signal days wipes out a year.
- The gates that passed ("below 50d" on z 2.0 and 2.5, "vol high" on z 2.5) were chosen from 72
  rule x gate cells (4 passed), so treat them as hypotheses, not filters.
- Suggested next step: a log-only shadow of R1 z 2.5, computed after the close in evaluate.
  Do not let a morning GO/NO_GO filter it, given how much rides on a handful of days.

R1 z 2.5 profile by year (trades, win %, avg win / loss bp, long / short net %):
2019 79, 42%, 52/-27, +2.9/+2.0 | 2020 91, 48%, 50/-35, +6.9/-1.5 | 2021 91, 48%, 32/-29, +1.0/-0.4 |
2022 85, 47%, 54/-31, +7.7/+0.3 | 2023 98, 49%, 39/-30, +4.2/-0.5 | 2024 94, 46%, 38/-33, -1.9/+1.4 |
2025 90, 47%, 44/-35, +3.6/-2.0 | 2026 72, 53%, 76/-48, +0.5/+11.8. Max drawdown -4.4% (sum of
unlevered daily returns), worst day -1.44%, best day +3.44%, average hold ~4 hours.

Pre-registered rules: module docstring of `tradingagents/strategies/gld_momentum.py`.

## Q1. Net Sharpe by year

**GLD**

|                          |   2019 |   2020 |   2021 |   2022 |   2023 |   2024 |   2025 |   2026 |   2019-2025 |   years>0 (of 7) |
|:-------------------------|-------:|-------:|-------:|-------:|-------:|-------:|-------:|-------:|------------:|-----------------:|
| R1 anchor-z 1.5          |   0.73 |   0.30 |  -0.67 |   0.63 |   1.58 |  -0.85 |  -0.10 |   1.61 |        0.25 |             4.00 |
| R1 anchor-z 2.0          |   0.67 |   0.59 |  -0.62 |   0.38 |   0.92 |  -0.69 |   0.33 |   1.56 |        0.27 |             5.00 |
| R1 anchor-z 2.5          |   1.12 |   0.85 |   0.19 |   1.74 |   0.89 |  -0.14 |   0.34 |   1.83 |        0.74 |             6.00 |
| R2 noise-area 1x         |   0.38 |   0.13 |  -1.62 |   1.50 |   1.13 |  -0.08 |   0.87 |   0.21 |        0.38 |             5.00 |
| R2 noise-area vol-target |   0.25 |  -0.31 |  -1.35 |   1.60 |   0.89 |   0.12 |   0.85 |   0.45 |        0.32 |             5.00 |
| R3 last-30-min           |  -1.66 |   0.13 |   0.38 |   0.84 |  -0.86 |   0.12 |   0.11 |   2.74 |       -0.05 |             5.00 |
| R4 add-on long           |  -0.66 |   1.61 |  -0.81 |   0.58 |  -0.46 |  -1.01 |   0.51 |  -1.79 |        0.14 |             3.00 |
| R4 add-on short          |  -0.18 |   1.61 |  -0.15 |   0.86 |   1.15 |  -0.26 |  -0.61 |   0.77 |        0.41 |             3.00 |
| R4 add-on both           |  -0.59 |   2.28 |  -0.72 |   0.95 |   0.31 |  -0.76 |  -0.14 |  -0.37 |        0.39 |             3.00 |

**SPY**

|                          |   2019 |   2020 |   2021 |   2022 |   2023 |   2024 |   2025 |   2026 |   2019-2025 |   years>0 (of 7) |
|:-------------------------|-------:|-------:|-------:|-------:|-------:|-------:|-------:|-------:|------------:|-----------------:|
| R1 anchor-z 1.5          |  -0.88 |  -0.78 |   0.08 |   0.09 |   0.21 |   0.96 |   0.32 |   0.31 |       -0.05 |             5.00 |
| R1 anchor-z 2.0          |  -1.02 |  -1.56 |  -0.45 |   0.56 |   0.62 |   0.37 |   0.34 |   0.89 |       -0.21 |             4.00 |
| R1 anchor-z 2.5          |  -0.91 |  -1.57 |  -0.25 |  -0.23 |   0.71 |  -0.20 |   0.51 |   1.22 |       -0.39 |             2.00 |
| R2 noise-area 1x         |   0.27 |  -0.06 |   2.16 |   1.72 |   2.36 |   0.94 |   0.34 |   0.11 |        0.96 |             6.00 |
| R2 noise-area vol-target |   0.61 |   1.32 |   1.92 |   1.59 |   2.58 |   1.74 |   0.14 |  -0.27 |        1.41 |             7.00 |
| R3 last-30-min           |  -0.37 |   0.59 |  -2.62 |  -0.92 |   1.29 |  -0.31 |  -0.15 |  -1.39 |       -0.17 |             2.00 |
| R4 add-on long           |   1.01 |   0.54 |   2.99 |   0.07 |  -0.13 |   1.33 |   0.12 |   1.21 |        0.66 |             6.00 |
| R4 add-on short          |  -0.10 |  -0.41 |   1.41 |  -0.55 |  -0.09 |  -1.19 |   1.06 |   0.01 |       -0.04 |             2.00 |
| R4 add-on both           |   0.80 |  -0.01 |   3.02 |  -0.40 |  -0.16 |   0.02 |   0.77 |   0.81 |        0.41 |             4.00 |

**QQQ**

|                          |   2019 |   2020 |   2021 |   2022 |   2023 |   2024 |   2025 |   2026 |   2019-2025 |   years>0 (of 7) |
|:-------------------------|-------:|-------:|-------:|-------:|-------:|-------:|-------:|-------:|------------:|-----------------:|
| R1 anchor-z 1.5          |  -0.73 |  -0.67 |   1.10 |   1.59 |   0.54 |   1.19 |   0.23 |  -0.24 |        0.51 |             5.00 |
| R1 anchor-z 2.0          |  -1.12 |  -1.21 |   0.48 |   0.76 |   1.07 |   0.52 |   0.30 |  -0.22 |        0.13 |             5.00 |
| R1 anchor-z 2.5          |  -1.02 |  -1.55 |   0.30 |   0.69 |   0.66 |  -0.66 |   0.45 |   0.18 |       -0.16 |             4.00 |
| R2 noise-area 1x         |   0.49 |   0.71 |   1.27 |   1.62 |   2.69 |   1.77 |   1.06 |   1.31 |        1.26 |             7.00 |
| R2 noise-area vol-target |   0.37 |   1.31 |   0.91 |   1.77 |   2.82 |   2.30 |   0.73 |   1.33 |        1.39 |             7.00 |
| R3 last-30-min           |  -0.55 |   1.16 |  -2.28 |  -1.30 |  -0.97 |  -0.09 |  -0.87 |   0.50 |       -0.31 |             1.00 |
| R4 add-on long           |   2.26 |   1.02 |   2.46 |   0.30 |   0.77 |  -0.23 |   1.75 |  -0.21 |        1.04 |             6.00 |
| R4 add-on short          |  -1.20 |   1.71 |   1.72 |   0.10 |  -0.09 |  -0.01 |   0.55 |   0.29 |        0.39 |             4.00 |
| R4 add-on both           |   1.26 |   1.74 |   2.87 |   0.26 |   0.53 |  -0.18 |   1.54 |   0.06 |        1.01 |             6.00 |

**GLD, net return per year (%, sum of daily P&L, unlevered except vol-target)**

|                          |   2019 |   2020 |   2021 |   2022 |   2023 |   2024 |   2025 |   2026 |
|:-------------------------|-------:|-------:|-------:|-------:|-------:|-------:|-------:|-------:|
| R1 anchor-z 1.5          |    4.1 |    2.4 |   -3.2 |    3.9 |    9.1 |   -4.8 |   -0.6 |   15.4 |
| R1 anchor-z 2.0          |    3.4 |    4.2 |   -2.7 |    2.1 |    4.5 |   -3.2 |    1.8 |   12.8 |
| R1 anchor-z 2.5          |    4.9 |    5.4 |    0.6 |    8.0 |    3.7 |   -0.5 |    1.6 |   12.3 |
| R2 noise-area 1x         |    1.8 |    0.8 |   -6.4 |    7.5 |    4.9 |   -0.4 |    4.9 |    1.8 |
| R2 noise-area vol-target |    3.0 |   -3.9 |  -13.6 |   18.9 |    9.6 |    1.2 |    9.8 |    5.2 |
| R3 last-30-min           |   -2.4 |    0.4 |    0.6 |    1.4 |   -1.1 |    0.2 |    0.2 |    9.0 |
| R4 add-on long           |   -1.6 |    6.4 |   -2.4 |    2.2 |   -1.4 |   -1.8 |    1.5 |   -6.6 |
| R4 add-on short          |   -0.5 |    7.7 |   -0.4 |    2.1 |    2.5 |   -0.7 |   -2.1 |    4.2 |
| R4 add-on both           |   -2.0 |   14.2 |   -2.7 |    4.3 |    1.1 |   -2.5 |   -0.6 |   -2.4 |

## Q2. GLD rules by regime (net Sharpe; sessions in brackets)

|                                                 |   2019-2025 Sharpe |   2019-2025 days |   2026 Sharpe |   2026 days |
|:------------------------------------------------|-------------------:|-----------------:|--------------:|------------:|
| ('R1 anchor-z 1.5', 'vol high')                 |               0.07 |           634.00 |          1.50 |      233.00 |
| ('R1 anchor-z 1.5', 'vol low')                  |               1.03 |           272.00 |        nan    |        0.00 |
| ('R1 anchor-z 1.5', 'vol mid')                  |              -0.21 |           649.00 |        nan    |        1.00 |
| ('R1 anchor-z 1.5', 'above 50d')                |               0.09 |          1089.00 |          0.13 |       85.00 |
| ('R1 anchor-z 1.5', 'below 50d')                |               0.56 |           657.00 |          2.63 |      149.00 |
| ('R1 anchor-z 1.5', 'QQQ corr < 0.3')           |               0.58 |          1404.00 |          0.78 |       52.00 |
| ('R1 anchor-z 1.5', 'QQQ corr >= 0.3')          |              -1.15 |           342.00 |          2.00 |      182.00 |
| ('R1 anchor-z 2.0', 'vol high')                 |               0.24 |           634.00 |          1.44 |      233.00 |
| ('R1 anchor-z 2.0', 'vol low')                  |               1.18 |           272.00 |        nan    |        0.00 |
| ('R1 anchor-z 2.0', 'vol mid')                  |              -0.24 |           649.00 |        nan    |        1.00 |
| ('R1 anchor-z 2.0', 'above 50d')                |              -0.08 |          1089.00 |          1.26 |       85.00 |
| ('R1 anchor-z 2.0', 'below 50d')                |               0.89 |           657.00 |          1.77 |      149.00 |
| ('R1 anchor-z 2.0', 'QQQ corr < 0.3')           |               0.48 |          1404.00 |          2.23 |       52.00 |
| ('R1 anchor-z 2.0', 'QQQ corr >= 0.3')          |              -0.67 |           342.00 |          1.31 |      182.00 |
| ('R1 anchor-z 2.5', 'vol high')                 |               0.89 |           634.00 |          1.69 |      233.00 |
| ('R1 anchor-z 2.5', 'vol low')                  |               0.99 |           272.00 |        nan    |        0.00 |
| ('R1 anchor-z 2.5', 'vol mid')                  |               0.16 |           649.00 |        nan    |        1.00 |
| ('R1 anchor-z 2.5', 'above 50d')                |               0.04 |          1089.00 |          1.59 |       85.00 |
| ('R1 anchor-z 2.5', 'below 50d')                |               1.96 |           657.00 |          2.06 |      149.00 |
| ('R1 anchor-z 2.5', 'QQQ corr < 0.3')           |               0.75 |          1404.00 |          2.63 |       52.00 |
| ('R1 anchor-z 2.5', 'QQQ corr >= 0.3')          |               0.69 |           342.00 |          1.52 |      182.00 |
| ('R2 noise-area 1x', 'vol high')                |               0.40 |           634.00 |          0.08 |      233.00 |
| ('R2 noise-area 1x', 'vol low')                 |               1.17 |           272.00 |        nan    |        0.00 |
| ('R2 noise-area 1x', 'vol mid')                 |               0.01 |           649.00 |        nan    |        1.00 |
| ('R2 noise-area 1x', 'above 50d')               |               0.55 |          1089.00 |         -0.79 |       85.00 |
| ('R2 noise-area 1x', 'below 50d')               |               0.02 |           657.00 |          1.07 |      149.00 |
| ('R2 noise-area 1x', 'QQQ corr < 0.3')          |               0.55 |          1404.00 |         -0.12 |       52.00 |
| ('R2 noise-area 1x', 'QQQ corr >= 0.3')         |              -0.34 |           342.00 |          0.43 |      182.00 |
| ('R2 noise-area vol-target', 'vol high')        |               0.13 |           634.00 |          0.29 |      233.00 |
| ('R2 noise-area vol-target', 'vol low')         |               0.94 |           272.00 |        nan    |        0.00 |
| ('R2 noise-area vol-target', 'vol mid')         |               0.14 |           649.00 |        nan    |        1.00 |
| ('R2 noise-area vol-target', 'above 50d')       |               0.49 |          1089.00 |         -0.28 |       85.00 |
| ('R2 noise-area vol-target', 'below 50d')       |              -0.03 |           657.00 |          1.16 |      149.00 |
| ('R2 noise-area vol-target', 'QQQ corr < 0.3')  |               0.44 |          1404.00 |          0.47 |       52.00 |
| ('R2 noise-area vol-target', 'QQQ corr >= 0.3') |              -0.19 |           342.00 |          0.50 |      182.00 |
| ('R3 last-30-min', 'vol high')                  |              -0.57 |           634.00 |          2.70 |      233.00 |
| ('R3 last-30-min', 'vol low')                   |               0.79 |           272.00 |        nan    |        0.00 |
| ('R3 last-30-min', 'vol mid')                   |               0.68 |           649.00 |        nan    |        1.00 |
| ('R3 last-30-min', 'above 50d')                 |               0.55 |          1089.00 |          4.21 |       85.00 |
| ('R3 last-30-min', 'below 50d')                 |              -1.32 |           657.00 |          1.64 |      149.00 |
| ('R3 last-30-min', 'QQQ corr < 0.3')            |               0.11 |          1404.00 |          3.57 |       52.00 |
| ('R3 last-30-min', 'QQQ corr >= 0.3')           |              -0.87 |           342.00 |          2.49 |      182.00 |
| ('R4 add-on long', 'vol high')                  |               0.20 |           634.00 |         -1.79 |      233.00 |
| ('R4 add-on long', 'vol low')                   |              -0.04 |           272.00 |        nan    |        0.00 |
| ('R4 add-on long', 'vol mid')                   |               0.36 |           649.00 |        nan    |        1.00 |
| ('R4 add-on long', 'above 50d')                 |               0.17 |          1089.00 |         -0.14 |       85.00 |
| ('R4 add-on long', 'below 50d')                 |               0.10 |           657.00 |         -2.40 |      149.00 |
| ('R4 add-on long', 'QQQ corr < 0.3')            |               0.11 |          1404.00 |          3.01 |       52.00 |
| ('R4 add-on long', 'QQQ corr >= 0.3')           |               0.26 |           342.00 |         -2.46 |      182.00 |
| ('R4 add-on short', 'vol high')                 |               0.42 |           634.00 |          0.65 |      233.00 |
| ('R4 add-on short', 'vol low')                  |               1.08 |           272.00 |        nan    |        0.00 |
| ('R4 add-on short', 'vol mid')                  |               0.51 |           649.00 |        nan    |        1.00 |
| ('R4 add-on short', 'above 50d')                |               0.01 |          1089.00 |          1.26 |       85.00 |
| ('R4 add-on short', 'below 50d')                |               1.13 |           657.00 |          0.26 |      149.00 |
| ('R4 add-on short', 'QQQ corr < 0.3')           |               0.36 |          1404.00 |          2.60 |       52.00 |
| ('R4 add-on short', 'QQQ corr >= 0.3')          |               0.73 |           342.00 |         -0.58 |      182.00 |
| ('R4 add-on both', 'vol high')                  |               0.44 |           634.00 |         -0.48 |      233.00 |
| ('R4 add-on both', 'vol low')                   |               0.73 |           272.00 |        nan    |        0.00 |
| ('R4 add-on both', 'vol mid')                   |               0.62 |           649.00 |        nan    |        1.00 |
| ('R4 add-on both', 'above 50d')                 |               0.12 |          1089.00 |          1.17 |       85.00 |
| ('R4 add-on both', 'below 50d')                 |               0.83 |           657.00 |         -1.77 |      149.00 |
| ('R4 add-on both', 'QQQ corr < 0.3')            |               0.34 |          1404.00 |          3.11 |       52.00 |
| ('R4 add-on both', 'QQQ corr >= 0.3')           |               0.62 |           342.00 |         -2.29 |      182.00 |

Latest session in the sample (2026-12-07): vol high, below 50d, QQQ corr >= 0.3 (20d vol 31% annualized, trailing QQQ corr 0.48).

2026 sessions by GLD vol regime (%): {'vol high': 100.0, 'vol mid': 0.0}

## Q3. 2026 anatomy

**By month**

|   month |   R1 z2.0 net % |   R1 trades |   R2 1x net % |   GLD open-close % |
|--------:|----------------:|------------:|--------------:|-------------------:|
|       1 |            3.95 |       13.00 |          0.26 |              -0.14 |
|       2 |           -0.61 |        4.00 |         -1.45 |               0.64 |
|       3 |            1.83 |       11.00 |          3.23 |              -6.28 |
|       4 |            0.05 |        6.00 |          0.91 |              -0.92 |
|       5 |           -1.55 |       16.00 |         -0.42 |               1.96 |
|       6 |            4.53 |       16.00 |          2.18 |              -7.00 |
|       7 |           -1.62 |       10.00 |         -1.93 |               0.98 |
|       8 |            4.93 |       11.00 |          1.09 |               1.62 |
|       9 |           -3.07 |        7.00 |         -2.76 |              -5.16 |
|      10 |           -0.06 |        9.00 |          0.96 |              -2.39 |
|      11 |            3.40 |       14.00 |          1.53 |              -6.22 |
|      12 |            0.96 |        2.00 |         -1.75 |               1.78 |

**R1 long vs short, 2026**

| side   |   trades |   avg net bp |   total net % |
|:-------|---------:|-------------:|--------------:|
| long   |    51.00 |         4.76 |          2.43 |
| short  |    68.00 |        15.18 |         10.32 |

R1 2026 total 12.8%; best 5 days 11.8% (2026-01-30 +3.4%, 2026-08-28 +2.6%, 2026-03-20 +2.2%, 2026-06-10 +1.9%, 2026-11-24 +1.7%); without them 1.0%, Sharpe 0.15.

**R1 by entry hour (ET), 2026**

|   entry_hour |   trades |   avg net bp |   total net % |
|-------------:|---------:|-------------:|--------------:|
|           10 |   101.00 |        11.06 |         11.17 |
|           11 |    10.00 |       -17.23 |         -1.72 |
|           12 |     4.00 |        42.37 |          1.69 |
|           13 |     1.00 |       152.27 |          1.52 |
|           14 |     3.00 |         2.88 |          0.09 |

## Q4. Correlation of daily P&L

|                  |   2019-2025 vs SPY add-on |   2019-2025 vs same rule on SPY |   2019-2025 vs SPY daily return |   2026 vs SPY add-on |   2026 vs same rule on SPY |   2026 vs SPY daily return |
|:-----------------|--------------------------:|--------------------------------:|--------------------------------:|---------------------:|---------------------------:|---------------------------:|
| R1 anchor-z 2.0  |                      0.05 |                           -0.02 |                            0.03 |                -0.11 |                       0.21 |                      -0.15 |
| R2 noise-area 1x |                      0.03 |                            0.00 |                           -0.06 |                -0.05 |                       0.11 |                      -0.09 |
| R3 last-30-min   |                     -0.01 |                            0.01 |                            0.02 |                -0.04 |                       0.15 |                      -0.11 |
| R4 add-on both   |                      0.15 |                            0.13 |                           -0.08 |                 0.03 |                       0.14 |                      -0.11 |

## Adoption test (pre-registered)

|                                                 |   2019-2025 Sharpe |   2026 Sharpe |   years>0 |   gated days 2019-2025 | passes   |
|:------------------------------------------------|-------------------:|--------------:|----------:|-----------------------:|:---------|
| ('R1 anchor-z 1.5', 'no gate')                  |               0.25 |          1.61 |      4.00 |                 nan    | False    |
| ('R1 anchor-z 1.5', 'vol high')                 |               0.07 |          1.50 |    nan    |                 634.00 | False    |
| ('R1 anchor-z 1.5', 'vol low')                  |               1.03 |        nan    |    nan    |                 272.00 | False    |
| ('R1 anchor-z 1.5', 'vol mid')                  |              -0.21 |        nan    |    nan    |                 649.00 | False    |
| ('R1 anchor-z 1.5', 'above 50d')                |               0.09 |          0.13 |    nan    |                1089.00 | False    |
| ('R1 anchor-z 1.5', 'below 50d')                |               0.56 |          2.63 |    nan    |                 657.00 | False    |
| ('R1 anchor-z 1.5', 'QQQ corr < 0.3')           |               0.58 |          0.78 |    nan    |                1404.00 | False    |
| ('R1 anchor-z 1.5', 'QQQ corr >= 0.3')          |              -1.15 |          2.00 |    nan    |                 342.00 | False    |
| ('R1 anchor-z 2.0', 'no gate')                  |               0.27 |          1.56 |      5.00 |                 nan    | False    |
| ('R1 anchor-z 2.0', 'vol high')                 |               0.24 |          1.44 |    nan    |                 634.00 | False    |
| ('R1 anchor-z 2.0', 'vol low')                  |               1.18 |        nan    |    nan    |                 272.00 | False    |
| ('R1 anchor-z 2.0', 'vol mid')                  |              -0.24 |        nan    |    nan    |                 649.00 | False    |
| ('R1 anchor-z 2.0', 'above 50d')                |              -0.08 |          1.26 |    nan    |                1089.00 | False    |
| ('R1 anchor-z 2.0', 'below 50d')                |               0.89 |          1.77 |    nan    |                 657.00 | True     |
| ('R1 anchor-z 2.0', 'QQQ corr < 0.3')           |               0.48 |          2.23 |    nan    |                1404.00 | False    |
| ('R1 anchor-z 2.0', 'QQQ corr >= 0.3')          |              -0.67 |          1.31 |    nan    |                 342.00 | False    |
| ('R1 anchor-z 2.5', 'no gate')                  |               0.74 |          1.83 |      6.00 |                 nan    | True     |
| ('R1 anchor-z 2.5', 'vol high')                 |               0.89 |          1.69 |    nan    |                 634.00 | True     |
| ('R1 anchor-z 2.5', 'vol low')                  |               0.99 |        nan    |    nan    |                 272.00 | False    |
| ('R1 anchor-z 2.5', 'vol mid')                  |               0.16 |        nan    |    nan    |                 649.00 | False    |
| ('R1 anchor-z 2.5', 'above 50d')                |               0.04 |          1.59 |    nan    |                1089.00 | False    |
| ('R1 anchor-z 2.5', 'below 50d')                |               1.96 |          2.06 |    nan    |                 657.00 | True     |
| ('R1 anchor-z 2.5', 'QQQ corr < 0.3')           |               0.75 |          2.63 |    nan    |                1404.00 | False    |
| ('R1 anchor-z 2.5', 'QQQ corr >= 0.3')          |               0.69 |          1.52 |    nan    |                 342.00 | False    |
| ('R2 noise-area 1x', 'no gate')                 |               0.38 |          0.21 |      5.00 |                 nan    | False    |
| ('R2 noise-area 1x', 'vol high')                |               0.40 |          0.08 |    nan    |                 634.00 | False    |
| ('R2 noise-area 1x', 'vol low')                 |               1.17 |        nan    |    nan    |                 272.00 | False    |
| ('R2 noise-area 1x', 'vol mid')                 |               0.01 |        nan    |    nan    |                 649.00 | False    |
| ('R2 noise-area 1x', 'above 50d')               |               0.55 |         -0.79 |    nan    |                1089.00 | False    |
| ('R2 noise-area 1x', 'below 50d')               |               0.02 |          1.07 |    nan    |                 657.00 | False    |
| ('R2 noise-area 1x', 'QQQ corr < 0.3')          |               0.55 |         -0.12 |    nan    |                1404.00 | False    |
| ('R2 noise-area 1x', 'QQQ corr >= 0.3')         |              -0.34 |          0.43 |    nan    |                 342.00 | False    |
| ('R2 noise-area vol-target', 'no gate')         |               0.32 |          0.45 |      5.00 |                 nan    | False    |
| ('R2 noise-area vol-target', 'vol high')        |               0.13 |          0.29 |    nan    |                 634.00 | False    |
| ('R2 noise-area vol-target', 'vol low')         |               0.94 |        nan    |    nan    |                 272.00 | False    |
| ('R2 noise-area vol-target', 'vol mid')         |               0.14 |        nan    |    nan    |                 649.00 | False    |
| ('R2 noise-area vol-target', 'above 50d')       |               0.49 |         -0.28 |    nan    |                1089.00 | False    |
| ('R2 noise-area vol-target', 'below 50d')       |              -0.03 |          1.16 |    nan    |                 657.00 | False    |
| ('R2 noise-area vol-target', 'QQQ corr < 0.3')  |               0.44 |          0.47 |    nan    |                1404.00 | False    |
| ('R2 noise-area vol-target', 'QQQ corr >= 0.3') |              -0.19 |          0.50 |    nan    |                 342.00 | False    |
| ('R3 last-30-min', 'no gate')                   |              -0.05 |          2.74 |      5.00 |                 nan    | False    |
| ('R3 last-30-min', 'vol high')                  |              -0.57 |          2.70 |    nan    |                 634.00 | False    |
| ('R3 last-30-min', 'vol low')                   |               0.79 |        nan    |    nan    |                 272.00 | False    |
| ('R3 last-30-min', 'vol mid')                   |               0.68 |        nan    |    nan    |                 649.00 | False    |
| ('R3 last-30-min', 'above 50d')                 |               0.55 |          4.21 |    nan    |                1089.00 | False    |
| ('R3 last-30-min', 'below 50d')                 |              -1.32 |          1.64 |    nan    |                 657.00 | False    |
| ('R3 last-30-min', 'QQQ corr < 0.3')            |               0.11 |          3.57 |    nan    |                1404.00 | False    |
| ('R3 last-30-min', 'QQQ corr >= 0.3')           |              -0.87 |          2.49 |    nan    |                 342.00 | False    |
| ('R4 add-on long', 'no gate')                   |               0.14 |         -1.79 |      3.00 |                 nan    | False    |
| ('R4 add-on long', 'vol high')                  |               0.20 |         -1.79 |    nan    |                 634.00 | False    |
| ('R4 add-on long', 'vol low')                   |              -0.04 |        nan    |    nan    |                 272.00 | False    |
| ('R4 add-on long', 'vol mid')                   |               0.36 |        nan    |    nan    |                 649.00 | False    |
| ('R4 add-on long', 'above 50d')                 |               0.17 |         -0.14 |    nan    |                1089.00 | False    |
| ('R4 add-on long', 'below 50d')                 |               0.10 |         -2.40 |    nan    |                 657.00 | False    |
| ('R4 add-on long', 'QQQ corr < 0.3')            |               0.11 |          3.01 |    nan    |                1404.00 | False    |
| ('R4 add-on long', 'QQQ corr >= 0.3')           |               0.26 |         -2.46 |    nan    |                 342.00 | False    |
| ('R4 add-on short', 'no gate')                  |               0.41 |          0.77 |      3.00 |                 nan    | False    |
| ('R4 add-on short', 'vol high')                 |               0.42 |          0.65 |    nan    |                 634.00 | False    |
| ('R4 add-on short', 'vol low')                  |               1.08 |        nan    |    nan    |                 272.00 | False    |
| ('R4 add-on short', 'vol mid')                  |               0.51 |        nan    |    nan    |                 649.00 | False    |
| ('R4 add-on short', 'above 50d')                |               0.01 |          1.26 |    nan    |                1089.00 | False    |
| ('R4 add-on short', 'below 50d')                |               1.13 |          0.26 |    nan    |                 657.00 | False    |
| ('R4 add-on short', 'QQQ corr < 0.3')           |               0.36 |          2.60 |    nan    |                1404.00 | False    |
| ('R4 add-on short', 'QQQ corr >= 0.3')          |               0.73 |         -0.58 |    nan    |                 342.00 | False    |
| ('R4 add-on both', 'no gate')                   |               0.39 |         -0.37 |      3.00 |                 nan    | False    |
| ('R4 add-on both', 'vol high')                  |               0.44 |         -0.48 |    nan    |                 634.00 | False    |
| ('R4 add-on both', 'vol low')                   |               0.73 |        nan    |    nan    |                 272.00 | False    |
| ('R4 add-on both', 'vol mid')                   |               0.62 |        nan    |    nan    |                 649.00 | False    |
| ('R4 add-on both', 'above 50d')                 |               0.12 |          1.17 |    nan    |                1089.00 | False    |
| ('R4 add-on both', 'below 50d')                 |               0.83 |         -1.77 |    nan    |                 657.00 | False    |
| ('R4 add-on both', 'QQQ corr < 0.3')            |               0.34 |          3.11 |    nan    |                1404.00 | False    |
| ('R4 add-on both', 'QQQ corr >= 0.3')           |               0.62 |         -2.29 |    nan    |                 342.00 | False    |

Passing: 4 of 72 (R1 anchor-z 2.0 / below 50d, R1 anchor-z 2.5 / no gate, R1 anchor-z 2.5 / vol high, R1 anchor-z 2.5 / below 50d).
