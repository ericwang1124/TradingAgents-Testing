# QQQ / GLD intraday co-movement and pairs trade (2025-01 .. 2026-12-07)

**Verdict (written by hand after the run; a rerun of the script drops this paragraph).**
No arbitrage. QQQ and GLD co-move more in 2026 (5-minute correlation 0.38 vs 0.12 in 2025, 0.4-0.6
in Mar-Jun and Nov 2026), but that is far from a real pair (QQQ-SPY 0.93-0.97), the hedge ratio
swings from -0.24 to 0.72, and there is no lead-lag at 1-5 minutes. Spread mean reversion loses
money net of costs in 24 of 24 variants per half-year check; the QQQ-SPY pair shows the same thing,
so intraday spread reversion between liquid ETFs is not an edge at our costs. The one variant that
passed the pre-registered test (day-anchored spread, |z| >= 2, MOMENTUM side, Sharpe 1.05 / 1.06)
is two single-asset trends added together: QQQ's own intraday momentum carried 2025, GLD's carried
2026 (GLD alone with the same rule: net Sharpe 0.41 in 2025, 1.56 in 2026). One pass out of 24
also fits what chance alone would produce. Worth a separate, pre-registered test on a longer sample:
GLD intraday momentum as its own add-on, since it would diversify the SPY add-on.

Pre-registered rules: see the module docstring of `tradingagents/strategies/qqq_gld_pair.py`.

Sessions used: 482 (2025-01-02 .. 2026-12-07).

## 1. How similar are they?

**QQQ-GLD, by half**

|         |   days |   corr_1m |   corr_5m |   corr_30m |   corr_open_close |   same_sign_days_% |
|:--------|-------:|----------:|----------:|-----------:|------------------:|-------------------:|
| H1 2025 | 248.00 |      0.11 |      0.12 |       0.08 |              0.11 |              57.26 |
| H2 2026 | 234.00 |      0.36 |      0.38 |       0.41 |              0.37 |              58.97 |
| all     | 482.00 |      0.25 |      0.26 |       0.26 |              0.24 |              58.09 |

**QQQ-SPY, by half**

|         |   days |   corr_1m |   corr_5m |   corr_30m |   corr_open_close |   same_sign_days_% |
|:--------|-------:|----------:|----------:|-----------:|------------------:|-------------------:|
| H1 2025 | 250.00 |      0.96 |      0.97 |       0.98 |              0.97 |              90.40 |
| H2 2026 | 234.00 |      0.93 |      0.93 |       0.94 |              0.94 |              86.32 |
| all     | 484.00 |      0.94 |      0.95 |       0.96 |              0.96 |              88.43 |

**QQQ-GLD by month** (last column: QQQ-SPY for reference)

|         |   days |   corr_1m |   corr_5m |   corr_30m |   corr_open_close |   same_sign_days_% |   QQQ-SPY corr_5m |
|:--------|-------:|----------:|----------:|-----------:|------------------:|-------------------:|------------------:|
| 2025-01 |  20.00 |      0.21 |      0.25 |       0.19 |              0.06 |              60.00 |              0.95 |
| 2025-02 |  19.00 |      0.13 |      0.15 |       0.30 |              0.33 |              57.89 |              0.95 |
| 2025-03 |  21.00 |      0.18 |      0.22 |       0.19 |             -0.16 |              42.86 |              0.97 |
| 2025-04 |  21.00 |      0.13 |      0.13 |      -0.07 |              0.12 |              42.86 |              0.99 |
| 2025-05 |  21.00 |     -0.19 |     -0.21 |      -0.19 |              0.16 |              66.67 |              0.96 |
| 2025-06 |  20.00 |     -0.16 |     -0.15 |      -0.15 |              0.17 |              70.00 |              0.94 |
| 2025-07 |  21.00 |     -0.09 |     -0.12 |       0.01 |              0.31 |              57.14 |              0.90 |
| 2025-08 |  21.00 |      0.06 |      0.12 |       0.27 |              0.25 |              52.38 |              0.94 |
| 2025-09 |  21.00 |      0.14 |      0.16 |       0.13 |              0.55 |              71.43 |              0.93 |
| 2025-10 |  23.00 |      0.11 |      0.15 |       0.03 |             -0.25 |              43.48 |              0.96 |
| 2025-11 |  19.00 |      0.32 |      0.36 |       0.41 |              0.41 |              78.95 |              0.97 |
| 2025-12 |  21.00 |      0.28 |      0.31 |       0.33 |              0.23 |              47.62 |              0.95 |
| 2026-01 |  20.00 |      0.14 |      0.16 |       0.28 |              0.25 |              60.00 |              0.94 |
| 2026-02 |  19.00 |      0.30 |      0.27 |       0.35 |              0.49 |              63.16 |              0.96 |
| 2026-03 |  22.00 |      0.44 |      0.45 |       0.51 |              0.52 |              54.55 |              0.97 |
| 2026-04 |  21.00 |      0.58 |      0.60 |       0.60 |              0.74 |              71.43 |              0.94 |
| 2026-05 |  20.00 |      0.50 |      0.54 |       0.55 |              0.29 |              60.00 |              0.90 |
| 2026-06 |  21.00 |      0.52 |      0.54 |       0.52 |              0.64 |              52.38 |              0.95 |
| 2026-07 |  22.00 |      0.40 |      0.39 |       0.56 |              0.30 |              68.18 |              0.91 |
| 2026-08 |  21.00 |      0.29 |      0.31 |       0.28 |             -0.05 |              47.62 |              0.86 |
| 2026-09 |  21.00 |      0.45 |      0.46 |       0.57 |              0.31 |              57.14 |              0.89 |
| 2026-10 |  22.00 |      0.30 |      0.30 |       0.41 |              0.30 |              50.00 |              0.91 |
| 2026-11 |  20.00 |      0.44 |      0.49 |       0.53 |              0.49 |              75.00 |              0.96 |
| 2026-12 |   5.00 |      0.36 |      0.38 |       0.41 |            nan    |              20.00 |              0.95 |

**QQQ-GLD on macro days (FOMC / CPI / jobs) vs other days**

|               |   days |   corr_1m |   corr_5m |   corr_30m |   corr_open_close |   same_sign_days_% |
|:--------------|-------:|----------:|----------:|-----------:|------------------:|-------------------:|
| H1 2025 macro |  29.00 |      0.17 |      0.20 |       0.17 |              0.10 |              55.17 |
| H1 2025 other | 219.00 |      0.10 |      0.11 |       0.06 |              0.10 |              57.53 |
| H2 2026 macro |  29.00 |      0.45 |      0.45 |       0.53 |              0.29 |              51.72 |
| H2 2026 other | 205.00 |      0.35 |      0.37 |       0.39 |              0.39 |              60.00 |
| all macro     |  58.00 |      0.31 |      0.31 |       0.35 |              0.19 |              53.45 |
| all other     | 424.00 |      0.24 |      0.25 |       0.24 |              0.25 |              58.73 |

## 2. Does one lead the other?

Correlation of QQQ 1-minute return at t with GLD 1-minute return at t-k:

|   k (GLD leads by k min; <0 QQQ leads) |   H1 2025 |   H2 2026 |
|---------------------------------------:|----------:|----------:|
|                                     -5 |    -0.010 |    -0.002 |
|                                     -4 |    -0.005 |     0.001 |
|                                     -3 |    -0.003 |     0.003 |
|                                     -2 |     0.004 |     0.001 |
|                                     -1 |    -0.002 |     0.009 |
|                                      0 |     0.109 |     0.364 |
|                                      1 |     0.008 |    -0.004 |
|                                      2 |    -0.005 |     0.005 |
|                                      3 |    -0.003 |    -0.005 |
|                                      4 |     0.005 |    -0.002 |
|                                      5 |     0.006 |    -0.000 |

Predictive regressions on non-overlapping 5-minute returns:

|         |   GLD last 5m -> QQQ next 5m: slope |   t-stat |   QQQ last 5m -> GLD next 5m: slope |   t-stat (2) |
|:--------|------------------------------------:|---------:|------------------------------------:|-------------:|
| H1 2025 |                               0.002 |    0.208 |                              -0.009 |       -2.089 |
| H2 2026 |                               0.001 |    0.073 |                               0.020 |        2.535 |

## 3. Pairs trade (spread mean reversion), costs included

QQQ-GLD trailing hedge ratio beta: median 0.31, 5-95% -0.24..0.72; trailing 5-min correlation: median 0.27, share of days >= 0.3: 45%.

Mean-reversion side (the momentum side's gross is the negative of this; its net is in the csv and in the adoption table). bp are per $1 of gross notional per trade; base cost 1 bp, stress 3 bp per round trip.

|                                               |   trades |   days_traded |   win_% |   avg_hold_min |   gross_bp |   net_bp |   net_stress_bp |   sharpe_net |   total_net_% |
|:----------------------------------------------|---------:|--------------:|--------:|---------------:|-----------:|---------:|----------------:|-------------:|--------------:|
| ('QQQ-GLD', 'A', 1.5, 'all days', 'H1 2025')  |   177.00 |        143.00 |   61.02 |         187.68 |      -3.11 |    -4.11 |           -6.11 |        -0.94 |         -7.27 |
| ('QQQ-GLD', 'A', 1.5, 'all days', 'H2 2026')  |   206.00 |        180.00 |   59.71 |         206.06 |      -4.51 |    -5.51 |           -7.51 |        -1.94 |        -11.36 |
| ('QQQ-GLD', 'A', 1.5, 'corr>=0.3', 'H1 2025') |    20.00 |         15.00 |   70.00 |         132.65 |       1.66 |     0.66 |           -1.34 |         0.06 |          0.13 |
| ('QQQ-GLD', 'A', 1.5, 'corr>=0.3', 'H2 2026') |   158.00 |        139.00 |   59.49 |         207.92 |      -4.78 |    -5.78 |           -7.78 |        -1.86 |         -9.13 |
| ('QQQ-GLD', 'A', 2.0, 'all days', 'H1 2025')  |   104.00 |         91.00 |   52.88 |         208.39 |      -7.91 |    -8.91 |          -10.91 |        -1.35 |         -9.26 |
| ('QQQ-GLD', 'A', 2.0, 'all days', 'H2 2026')  |   141.00 |        132.00 |   53.90 |         226.60 |      -5.02 |    -6.02 |           -8.02 |        -1.58 |         -8.48 |
| ('QQQ-GLD', 'A', 2.0, 'corr>=0.3', 'H1 2025') |    11.00 |         10.00 |   72.73 |         165.73 |      -4.31 |    -5.31 |           -7.31 |        -0.25 |         -0.58 |
| ('QQQ-GLD', 'A', 2.0, 'corr>=0.3', 'H2 2026') |   106.00 |        101.00 |   52.83 |         234.08 |      -6.91 |    -7.91 |           -9.91 |        -1.88 |         -8.39 |
| ('QQQ-GLD', 'A', 2.5, 'all days', 'H1 2025')  |    66.00 |         62.00 |   56.06 |         200.85 |      -5.20 |    -6.20 |           -8.20 |        -0.71 |         -4.09 |
| ('QQQ-GLD', 'A', 2.5, 'all days', 'H2 2026')  |   100.00 |         97.00 |   54.00 |         248.59 |      -2.76 |    -3.76 |           -5.76 |        -0.83 |         -3.76 |
| ('QQQ-GLD', 'A', 2.5, 'corr>=0.3', 'H1 2025') |     3.00 |          3.00 |   66.67 |         117.33 |     -39.77 |   -40.77 |          -42.77 |        -0.59 |         -1.22 |
| ('QQQ-GLD', 'A', 2.5, 'corr>=0.3', 'H2 2026') |    77.00 |         76.00 |   53.25 |         253.26 |      -4.74 |    -5.74 |           -7.74 |        -1.16 |         -4.42 |
| ('QQQ-GLD', 'B', 1.5, 'all days', 'H1 2025')  |  1549.00 |        228.00 |   64.17 |          29.57 |      -0.18 |    -1.18 |           -3.18 |        -2.69 |        -18.26 |
| ('QQQ-GLD', 'B', 1.5, 'all days', 'H2 2026')  |  1587.00 |        234.00 |   63.26 |          29.86 |       0.70 |    -0.30 |           -2.30 |        -0.84 |         -4.81 |
| ('QQQ-GLD', 'B', 1.5, 'corr>=0.3', 'H1 2025') |   198.00 |         28.00 |   70.20 |          27.04 |       1.07 |     0.07 |           -1.93 |         0.06 |          0.13 |
| ('QQQ-GLD', 'B', 1.5, 'corr>=0.3', 'H2 2026') |  1216.00 |        182.00 |   62.25 |          30.37 |       0.45 |    -0.55 |           -2.55 |        -1.42 |         -6.66 |
| ('QQQ-GLD', 'B', 2.0, 'all days', 'H1 2025')  |  1074.00 |        228.00 |   62.66 |          32.77 |      -0.50 |    -1.50 |           -3.50 |        -2.55 |        -16.16 |
| ('QQQ-GLD', 'B', 2.0, 'all days', 'H2 2026')  |  1104.00 |        234.00 |   63.13 |          32.54 |       0.89 |    -0.11 |           -2.11 |        -0.26 |         -1.26 |
| ('QQQ-GLD', 'B', 2.0, 'corr>=0.3', 'H1 2025') |   139.00 |         28.00 |   74.82 |          29.58 |       1.80 |     0.80 |           -1.20 |         0.88 |          1.12 |
| ('QQQ-GLD', 'B', 2.0, 'corr>=0.3', 'H2 2026') |   854.00 |        182.00 |   61.94 |          33.07 |       0.55 |    -0.45 |           -2.45 |        -0.97 |         -3.80 |
| ('QQQ-GLD', 'B', 2.5, 'all days', 'H1 2025')  |   610.00 |        228.00 |   61.64 |          34.68 |      -1.27 |    -2.27 |           -4.27 |        -2.42 |        -13.82 |
| ('QQQ-GLD', 'B', 2.5, 'all days', 'H2 2026')  |   606.00 |        233.00 |   62.05 |          34.57 |       1.36 |     0.36 |           -1.64 |         0.55 |          2.19 |
| ('QQQ-GLD', 'B', 2.5, 'corr>=0.3', 'H1 2025') |    77.00 |         28.00 |   74.03 |          31.99 |       2.95 |     1.95 |           -0.05 |         1.25 |          1.50 |
| ('QQQ-GLD', 'B', 2.5, 'corr>=0.3', 'H2 2026') |   470.00 |        181.00 |   60.85 |          35.22 |       1.06 |     0.06 |           -1.94 |         0.10 |          0.30 |
| ('QQQ-SPY', 'A', 1.5, 'all days', 'H1 2025')  |   176.00 |        160.00 |   59.09 |         209.59 |       1.09 |     0.09 |           -1.91 |         0.14 |          0.16 |
| ('QQQ-SPY', 'A', 1.5, 'all days', 'H2 2026')  |   201.00 |        185.00 |   57.71 |         213.25 |      -0.44 |    -1.44 |           -3.44 |        -2.26 |         -2.89 |
| ('QQQ-SPY', 'A', 2.0, 'all days', 'H1 2025')  |   108.00 |        102.00 |   53.70 |         238.56 |       0.97 |    -0.03 |           -2.03 |        -0.03 |         -0.03 |
| ('QQQ-SPY', 'A', 2.0, 'all days', 'H2 2026')  |   143.00 |        137.00 |   53.85 |         236.31 |       0.10 |    -0.90 |           -2.90 |        -1.12 |         -1.28 |
| ('QQQ-SPY', 'A', 2.5, 'all days', 'H1 2025')  |    71.00 |         70.00 |   53.52 |         254.27 |       1.32 |     0.32 |           -1.68 |         0.28 |          0.23 |
| ('QQQ-SPY', 'A', 2.5, 'all days', 'H2 2026')  |   100.00 |         99.00 |   55.00 |         253.11 |       0.43 |    -0.57 |           -2.57 |        -0.60 |         -0.57 |
| ('QQQ-SPY', 'B', 1.5, 'all days', 'H1 2025')  |  1589.00 |        230.00 |   37.26 |          29.13 |       0.06 |    -0.94 |           -2.94 |       -16.18 |        -14.92 |
| ('QQQ-SPY', 'B', 1.5, 'all days', 'H2 2026')  |  1608.00 |        234.00 |   43.91 |          29.16 |       0.05 |    -0.95 |           -2.95 |       -12.75 |        -15.21 |
| ('QQQ-SPY', 'B', 2.0, 'all days', 'H1 2025')  |  1116.00 |        230.00 |   42.47 |          32.20 |       0.14 |    -0.86 |           -2.86 |       -10.41 |         -9.56 |
| ('QQQ-SPY', 'B', 2.0, 'all days', 'H2 2026')  |  1127.00 |        234.00 |   47.38 |          31.57 |       0.10 |    -0.90 |           -2.90 |        -9.92 |        -10.12 |
| ('QQQ-SPY', 'B', 2.5, 'all days', 'H1 2025')  |   637.00 |        227.00 |   44.90 |          33.81 |       0.19 |    -0.81 |           -2.81 |        -7.49 |         -5.18 |
| ('QQQ-SPY', 'B', 2.5, 'all days', 'H2 2026')  |   619.00 |        231.00 |   47.82 |          33.87 |       0.12 |    -0.88 |           -2.88 |        -7.13 |         -5.45 |

**Adoption test (QQQ-GLD, pre-registered)**

|                                 |   passes |
|:--------------------------------|---------:|
| ('A', 1.5, 'all', 'reversion')  |     0.00 |
| ('A', 1.5, 'all', 'momentum')   |     0.00 |
| ('A', 1.5, 'corr', 'reversion') |     0.00 |
| ('A', 1.5, 'corr', 'momentum')  |     0.00 |
| ('A', 2.0, 'all', 'reversion')  |     0.00 |
| ('A', 2.0, 'all', 'momentum')   |     1.00 |
| ('A', 2.0, 'corr', 'reversion') |     0.00 |
| ('A', 2.0, 'corr', 'momentum')  |     0.00 |
| ('A', 2.5, 'all', 'reversion')  |     0.00 |
| ('A', 2.5, 'all', 'momentum')   |     0.00 |
| ('A', 2.5, 'corr', 'reversion') |     0.00 |
| ('A', 2.5, 'corr', 'momentum')  |     0.00 |
| ('B', 1.5, 'all', 'reversion')  |     0.00 |
| ('B', 1.5, 'all', 'momentum')   |     0.00 |
| ('B', 1.5, 'corr', 'reversion') |     0.00 |
| ('B', 1.5, 'corr', 'momentum')  |     0.00 |
| ('B', 2.0, 'all', 'reversion')  |     0.00 |
| ('B', 2.0, 'all', 'momentum')   |     0.00 |
| ('B', 2.0, 'corr', 'reversion') |     0.00 |
| ('B', 2.0, 'corr', 'momentum')  |     0.00 |
| ('B', 2.5, 'all', 'reversion')  |     0.00 |
| ('B', 2.5, 'all', 'momentum')   |     0.00 |
| ('B', 2.5, 'corr', 'reversion') |     0.00 |
| ('B', 2.5, 'corr', 'momentum')  |     0.00 |

Variants passing: 1 of 24.

## 4. Post-hoc check of the passing variant(s) (added after the first run)

Per-trade gross split into the two legs (bp per $1 of the pair's gross notional), and the same rule run on each symbol by itself ($1 notional, beta = 0, sigma from that symbol's own 1-minute returns over the previous 20 sessions).

|                                                              |   trades |   gross_bp |   net_bp |   net_stress_bp |   sharpe_net |
|:-------------------------------------------------------------|---------:|-----------:|---------:|----------------:|-------------:|
| ('A z>=2.0 all momentum', 'GLD alone, same rule', 'H1 2025') |   128.00 |       2.68 |     1.68 |           -0.32 |         0.41 |
| ('A z>=2.0 all momentum', 'GLD alone, same rule', 'H2 2026') |   119.00 |      11.71 |    10.71 |            8.71 |         1.56 |
| ('A z>=2.0 all momentum', 'QQQ alone, same rule', 'H1 2025') |   114.00 |       5.53 |     4.53 |            2.53 |         0.51 |
| ('A z>=2.0 all momentum', 'QQQ alone, same rule', 'H2 2026') |   139.00 |      -0.07 |    -1.07 |           -3.07 |        -0.18 |
| ('A z>=2.0 all momentum', 'pair as tested', 'H1 2025')       |   104.00 |       7.91 |     6.91 |            4.91 |         1.05 |
| ('A z>=2.0 all momentum', 'pair as tested', 'H2 2026')       |   141.00 |       5.02 |     4.02 |            2.02 |         1.06 |
| ('A z>=2.0 all momentum', 'pair: GLD leg only', 'H1 2025')   |   104.00 |       0.69 |   nan    |          nan    |       nan    |
| ('A z>=2.0 all momentum', 'pair: GLD leg only', 'H2 2026')   |   141.00 |       2.54 |   nan    |          nan    |       nan    |
| ('A z>=2.0 all momentum', 'pair: QQQ leg only', 'H1 2025')   |   104.00 |       7.22 |   nan    |          nan    |       nan    |
| ('A z>=2.0 all momentum', 'pair: QQQ leg only', 'H2 2026')   |   141.00 |       2.48 |   nan    |          nan    |       nan    |
