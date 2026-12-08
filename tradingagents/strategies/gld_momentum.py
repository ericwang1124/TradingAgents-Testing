"""GLD intraday momentum: is 2026 special, and is it tradeable? 2019-01 .. 2026-12-07.

    python -m tradingagents.strategies.gld_momentum

Background: in the QQQ/GLD pair study (results/opening_reversal/QQQ_GLD_PAIR.md), GLD alone with
the day-anchored z rule (momentum side, |z| >= 2) had net Sharpe 0.41 in 2025 and 1.56 in 2026.
That rule was found while looking at 2026, so 2026 is in-sample for it. This study asks whether
GLD intraday momentum is a durable effect or a 2026 regime, with rules fixed before this run.

Fixed before the first run (every rule and split is reported; none is picked afterwards):

Data     Alpaca SIP 1-minute bars, split/dividend adjusted, GLD (SPY and QQQ for comparison),
         2018-09 .. 2026-12-07. Regular session; a day is kept with >= 300 bars (drops half days);
         missing minutes take the previous close.
Rules    none tuned here; parameters as already used in this repo.
  R1 anchor-z     z = ln(P_t / P_09:45) / (sigma1 * sqrt(minutes since 09:45)), sigma1 = std of
                  1-minute returns over the previous 20 sessions. Enter in the direction of z when
                  |z| >= 2.0 (1.5 and 2.5 reported as neighbours), signals 10:00-15:30, fill one
                  minute later, exit when z crosses zero or at 15:55. Cost 0.5 bp per fill.
  R2 noise-area   Zarattini, Aziz & Barbon (2024) as coded in intraday_momentum.strategies
                  (14-day noise area, checks every 30 minutes from 10:00, VWAP/band trailing stop,
                  flat at the close). Unlevered (1x) and vol-targeted (2% daily, max 4x).
                  Cost $0.0045 per share per side.
  R3 last-30-min  Gao, Han, Li & Zhou (2018): sign(P_10:00 / previous close), held 15:30-16:00.
                  Cost $0.0045 per share per side.
  R4 add-on rule  the live SPY add-on rule on GLD: first-30-minute efficiency at 10:00 at or above
                  the 2/3 quantile of efficiency over all earlier years' sessions; enter at 10:00
                  in the direction of the first 30 minutes, exit at 12:00. Long side, short side,
                  both. Cost 0.5 bp per fill.
Questions
  Q1  Net Sharpe by year 2019..2026 (daily P&L, no-trade days count as 0, x sqrt(252)). The same
      rules on SPY and QQQ for comparison.
  Q2  Regimes, known before the session: GLD 20-day realized-vol tercile (cut points from all
      earlier days, needs 250), GLD previous close above/below its 50-day average, and the
      trailing 20-session QQQ-GLD 5-minute correlation (>= 0.3 or not). Sharpe by regime,
      2019-2025 and 2026 separately.
  Q3  2026 anatomy of R1 (z 2.0): monthly P&L, long vs short, P&L share of the best 5 days,
      P&L by entry hour. Monthly P&L of R2 (1x).
  Q4  Diversification: correlation of the daily P&L with the SPY add-on rule (R4 long-only on
      SPY), with the same rule on SPY, and with SPY's close-to-close return.
Adoption (only to start a log-only shadow; live trading needs the user's go-ahead)
  A rule qualifies if its net Sharpe is >= 0.5 over 2019-2025 AND >= 0.5 in 2026, and it is
  positive in at least 5 of the 7 years 2019-2025. A regime gate (one of Q2's, as defined) on a
  rule qualifies if the gated 2019-2025 Sharpe is >= 0.8 over >= 150 gated sessions and the
  gated 2026 Sharpe is >= 0.5.
"""

from __future__ import annotations

from datetime import date, time
from pathlib import Path

import numpy as np
import pandas as pd

from tradingagents.strategies.intraday_momentum.strategies import (
    NoiseAreaParams,
    half_hour_momentum,
    noise_area_momentum,
)
from tradingagents.strategies.opening_reversal.data import load_alpaca_minutes
from tradingagents.strategies.qqq_gld_pair import A_FIRST, LOOKBACK, simulate_day, z_anchor

START, END = date(2018, 9, 1), date(2026, 12, 7)
YEARS = list(range(2019, 2027))
PRIOR = list(range(2019, 2026))
CACHE = Path(__file__).resolve().parents[1] / "dataflows" / "data_cache" / "intraday"
OUT = Path(__file__).resolve().parents[2] / "results" / "opening_reversal" / "GLD_MOMENTUM.md"
COLS = ("open", "high", "low", "close", "volume")
FILL_COST = 0.5e-4
Z_INS = (1.5, 2.0, 2.5)


# ---------------------------------------------------------------- data


def build_mat(symbol: str) -> dict:
    df = load_alpaca_minutes(symbol, START, END, cache_dir=CACHE, verbose=False)
    t = df.index.time
    rth = df[(t >= time(9, 30)) & (t < time(16, 0))]
    mins = rth.index.hour * 60 + rth.index.minute - 570
    days = pd.to_datetime(rth.index.date)
    raw = {}
    for col in COLS:
        f = pd.DataFrame({"day": days, "m": mins, "v": rth[col].to_numpy()})
        raw[col] = f.pivot_table(index="day", columns="m", values="v", aggfunc="last").reindex(columns=range(390))
    keep = raw["close"].notna().sum(axis=1) >= 300
    raw = {k: v.loc[keep] for k, v in raw.items()}
    c = raw["close"].ffill(axis=1).bfill(axis=1)
    o = raw["open"].fillna(c.shift(1, axis=1)).fillna(c)
    return {"open": o, "high": raw["high"].fillna(c), "low": raw["low"].fillna(c), "close": c,
            "volume": raw["volume"].fillna(0.0)}


def sharpe(x: pd.Series) -> float:
    x = x.dropna()
    sd = x.std()
    return float(x.mean() / sd * np.sqrt(252)) if len(x) > 20 and sd > 0 else float("nan")


# ---------------------------------------------------------------- rules -> daily P&L (net)


def rule_anchor_z(mat: dict, z_in: float) -> tuple[pd.Series, pd.DataFrame]:
    close = mat["close"]
    L = np.log(close.to_numpy())
    r1 = np.diff(L, axis=1)
    zeros = np.zeros(390)
    daily, trades = {}, []
    for d in range(LOOKBACK, len(L)):
        sigma1 = r1[d - LOOKBACK : d].std()
        z = z_anchor(L[d], zeros, 0.0, sigma1)
        pnl = 0.0
        for e, x, pos, ret in simulate_day(z, L[d], zeros, 0.0, z_in, A_FIRST, None):
            net = -ret - 2 * FILL_COST  # simulate_day trades reversion; momentum is the other side
            pnl += net
            trades.append({"day": close.index[d], "entry_min": e, "exit_min": x, "side": "long" if -pos > 0 else "short",
                           "net": net})
        daily[close.index[d]] = pnl
    return pd.Series(daily), pd.DataFrame(trades)


def rule_noise_area(mat: dict, vol_target: bool) -> pd.Series:
    res = noise_area_momentum(mat, NoiseAreaParams(vol_target=vol_target))
    return res["ret"].reindex(mat["close"].index).iloc[LOOKBACK:].fillna(0.0)


def rule_last_half_hour(mat: dict) -> pd.Series:
    res = half_hour_momentum(mat)
    return res["ret"].reindex(mat["close"].index).iloc[LOOKBACK:].fillna(0.0)


def addon_frame(mat: dict) -> pd.DataFrame:
    o0 = mat["open"][0].to_numpy()
    seg = mat["close"].iloc[:, :30].to_numpy()
    path = np.abs(np.diff(seg, axis=1)).sum(axis=1) + np.abs(seg[:, 0] - o0)
    net = seg[:, -1] - o0
    eff = np.where(path > 0, np.abs(net) / path, 0.0)
    ret = np.sign(net) * (mat["close"][149].to_numpy() / seg[:, -1] - 1.0)
    f = pd.DataFrame({"eff": eff, "dir": np.sign(net), "ret": ret}, index=mat["close"].index)
    thr = pd.Series(np.nan, index=f.index)
    for y in sorted(set(f.index.year)):
        prior = f.loc[f.index.year < y, "eff"]
        if len(prior) >= 60:
            thr[f.index.year == y] = prior.quantile(2 / 3)
    f["thr"] = thr
    return f


def rule_addon(mat: dict, side: str) -> pd.Series:
    f = addon_frame(mat)
    take = f["eff"] >= f["thr"]
    if side == "long":
        take &= f["dir"] > 0
    elif side == "short":
        take &= f["dir"] < 0
    pnl = np.where(take, f["ret"] - 2 * FILL_COST, 0.0)
    return pd.Series(pnl, index=f.index)[f["thr"].notna()]


def all_rules(mat: dict) -> dict[str, pd.Series]:
    out = {}
    for z in Z_INS:
        out[f"R1 anchor-z {z}"] = rule_anchor_z(mat, z)[0]
    out["R2 noise-area 1x"] = rule_noise_area(mat, False)
    out["R2 noise-area vol-target"] = rule_noise_area(mat, True)
    out["R3 last-30-min"] = rule_last_half_hour(mat)
    for side in ("long", "short", "both"):
        out[f"R4 add-on {side}"] = rule_addon(mat, side)
    return out


# ---------------------------------------------------------------- regimes


def regimes(gld: dict, qqq: dict) -> pd.DataFrame:
    close = gld["close"][389]
    r = np.log(close).diff()
    vol20 = r.rolling(20).std().shift(1)
    lo = vol20.expanding(min_periods=250).quantile(1 / 3).shift(1)
    hi = vol20.expanding(min_periods=250).quantile(2 / 3).shift(1)
    vol_reg = pd.Series(np.where(vol20 <= lo, "vol low", np.where(vol20 <= hi, "vol mid", "vol high")), index=close.index)
    vol_reg[lo.isna() | vol20.isna()] = None
    sma50 = close.rolling(50).mean().shift(1)
    trend = pd.Series(np.where(close.shift(1) > sma50, "above 50d", "below 50d"), index=close.index)
    trend[sma50.isna()] = None

    days = gld["close"].index.intersection(qqq["close"].index)
    lg = np.log(gld["close"].loc[days].to_numpy())
    lq = np.log(qqq["close"].loc[days].to_numpy())
    idx = np.arange(4, 390, 5)
    rg, rq = np.diff(lg[:, idx], axis=1), np.diff(lq[:, idx], axis=1)
    rho = pd.Series(np.nan, index=days)
    for d in range(20, len(days)):
        rho.iloc[d] = np.corrcoef(rg[d - 20 : d].ravel(), rq[d - 20 : d].ravel())[0, 1]
    rho = rho.reindex(close.index)
    corr = pd.Series(np.where(rho >= 0.3, "QQQ corr >= 0.3", "QQQ corr < 0.3"), index=close.index)
    corr[rho.isna()] = None
    return pd.DataFrame({"vol": vol_reg, "trend": trend, "corr": corr, "vol20": vol20, "rho": rho})


# ---------------------------------------------------------------- report


def period_mask(idx: pd.DatetimeIndex, period) -> np.ndarray:
    if period == "2019-2025":
        return (idx.year >= 2019) & (idx.year <= 2025)
    return idx.year == period


def fmt(df: pd.DataFrame, digits: int = 2) -> str:
    return df.to_markdown(floatfmt=f".{digits}f")


def main():
    mats = {s: build_mat(s) for s in ("GLD", "SPY", "QQQ")}
    rules = {s: all_rules(m) for s, m in mats.items()}
    lines = ["# GLD intraday momentum (2019-01 .. 2026-12-07)", "",
             "Pre-registered rules: module docstring of `tradingagents/strategies/gld_momentum.py`.", ""]

    # Q1
    lines += ["## Q1. Net Sharpe by year", ""]
    for sym in ("GLD", "SPY", "QQQ"):
        tab = {}
        for name, s in rules[sym].items():
            row = {str(y): sharpe(s[period_mask(s.index, y)]) for y in YEARS}
            row["2019-2025"] = sharpe(s[period_mask(s.index, "2019-2025")])
            row["years>0 (of 7)"] = sum(s[period_mask(s.index, y)].sum() > 0 for y in PRIOR)
            tab[name] = row
        lines += [f"**{sym}**", "", fmt(pd.DataFrame(tab).T), ""]
    g = rules["GLD"]
    ann = pd.DataFrame({name: {str(y): 100 * s[s.index.year == y].sum() for y in YEARS}
                        for name, s in g.items()}).T
    lines += ["**GLD, net return per year (%, sum of daily P&L, unlevered except vol-target)**", "", fmt(ann, 1), ""]

    # Q2
    reg = regimes(mats["GLD"], mats["QQQ"])
    lines += ["## Q2. GLD rules by regime (net Sharpe; sessions in brackets)", ""]
    reg_rows = {}
    for name, s in g.items():
        for col in ("vol", "trend", "corr"):
            lab = reg[col].reindex(s.index)
            for val in sorted(v for v in lab.dropna().unique()):
                for per in ("2019-2025", 2026):
                    m = (lab == val).to_numpy() & period_mask(s.index, per)
                    reg_rows.setdefault((name, val), {})[f"{per} Sharpe"] = sharpe(s[m])
                    reg_rows[(name, val)][f"{per} days"] = int(m.sum())
    rt = pd.DataFrame(reg_rows).T
    lines += [fmt(rt), ""]
    cur = reg.dropna(subset=["vol20"]).iloc[-1]
    lines += [f"Latest session in the sample ({reg.dropna(subset=['vol20']).index[-1].date()}): "
              f"{cur['vol']}, {cur['trend']}, {cur['corr']} (20d vol {cur['vol20'] * np.sqrt(252) * 100:.0f}% "
              f"annualized, trailing QQQ corr {cur['rho']:.2f}).", ""]
    vol_share = reg[reg.index.year == 2026]["vol"].value_counts(normalize=True).mul(100).round(0)
    lines += [f"2026 sessions by GLD vol regime (%): {vol_share.to_dict()}", ""]

    # Q3
    lines += ["## Q3. 2026 anatomy", ""]
    s1, tr1 = rule_anchor_z(mats["GLD"], 2.0)
    tr26 = tr1[pd.to_datetime(tr1["day"]).dt.year == 2026].copy()
    s26 = s1[s1.index.year == 2026]
    s2 = g["R2 noise-area 1x"]
    s2_26 = s2[s2.index.year == 2026]
    monthly = pd.DataFrame({
        "R1 z2.0 net %": s26.groupby(s26.index.month).sum() * 100,
        "R1 trades": tr26.groupby(pd.to_datetime(tr26["day"]).dt.month).size(),
        "R2 1x net %": s2_26.groupby(s2_26.index.month).sum() * 100,
        "GLD open-close %": (np.log(mats["GLD"]["close"][389] / mats["GLD"]["open"][0])
                             .loc[lambda x: x.index.year == 2026].groupby(lambda d: d.month).sum() * 100),
    })
    monthly.index.name = "month"
    lines += ["**By month**", "", fmt(monthly), ""]
    side = tr26.groupby("side")["net"].agg(["count", "mean", "sum"])
    side["mean"] *= 1e4
    side["sum"] *= 100
    side.columns = ["trades", "avg net bp", "total net %"]
    lines += ["**R1 long vs short, 2026**", "", fmt(side), ""]
    top5 = s26.sort_values(ascending=False).head(5)
    lines += [f"R1 2026 total {100 * s26.sum():.1f}%; best 5 days {100 * top5.sum():.1f}% "
              f"({', '.join(f'{d.date()} {100 * v:+.1f}%' for d, v in top5.items())}); "
              f"without them {100 * (s26.sum() - top5.sum()):.1f}%, Sharpe {sharpe(s26.drop(top5.index)):.2f}.", ""]
    tr26["entry_hour"] = (570 + tr26["entry_min"]) // 60
    hours = tr26.groupby("entry_hour")["net"].agg(["count", "mean", "sum"])
    hours["mean"] *= 1e4
    hours["sum"] *= 100
    hours.columns = ["trades", "avg net bp", "total net %"]
    lines += ["**R1 by entry hour (ET), 2026**", "", fmt(hours), ""]

    # Q4
    spy_addon = rules["SPY"]["R4 add-on long"]
    spy_ret = mats["SPY"]["close"][389].pct_change()
    corr_rows = {}
    for name in ("R1 anchor-z 2.0", "R2 noise-area 1x", "R3 last-30-min", "R4 add-on both"):
        s = g[name]
        for per in ("2019-2025", 2026):
            m = period_mask(s.index, per)
            x = s[m]
            corr_rows.setdefault(name, {})[f"{per} vs SPY add-on"] = x.corr(spy_addon.reindex(x.index))
            corr_rows[name][f"{per} vs same rule on SPY"] = x.corr(rules["SPY"][name].reindex(x.index))
            corr_rows[name][f"{per} vs SPY daily return"] = x.corr(spy_ret.reindex(x.index))
    lines += ["## Q4. Correlation of daily P&L", "", fmt(pd.DataFrame(corr_rows).T), ""]

    # adoption
    adopt = {}
    for name, s in g.items():
        sp, s26_ = sharpe(s[period_mask(s.index, "2019-2025")]), sharpe(s[period_mask(s.index, 2026)])
        yrs = sum(s[period_mask(s.index, y)].sum() > 0 for y in PRIOR)
        adopt[(name, "no gate")] = {"2019-2025 Sharpe": sp, "2026 Sharpe": s26_, "years>0": yrs,
                                    "gated days 2019-2025": np.nan,
                                    "passes": bool(sp >= 0.5 and s26_ >= 0.5 and yrs >= 5)}
        for col in ("vol", "trend", "corr"):
            lab = reg[col].reindex(s.index)
            for val in sorted(v for v in lab.dropna().unique()):
                m = (lab == val).to_numpy()
                a = s[m & period_mask(s.index, "2019-2025")]
                b = s[m & period_mask(s.index, 2026)]
                adopt[(name, val)] = {"2019-2025 Sharpe": sharpe(a), "2026 Sharpe": sharpe(b), "years>0": np.nan,
                                      "gated days 2019-2025": len(a),
                                      "passes": bool(len(a) >= 150 and sharpe(a) >= 0.8 and sharpe(b) >= 0.5)}
    ad = pd.DataFrame(adopt).T
    lines += ["## Adoption test (pre-registered)", "", fmt(ad), "",
              f"Passing: {int(ad['passes'].sum())} of {len(ad)} "
              f"({', '.join(' / '.join(k) for k in ad.index[ad['passes'].astype(bool)]) or 'none'}).", ""]

    OUT.write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
