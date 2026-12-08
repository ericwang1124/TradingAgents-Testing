"""QQQ / GLD intraday co-movement and pairs-trade study, 2025-01-02 .. 2026-12-07.

    python -m tradingagents.strategies.qqq_gld_pair

Question: QQQ and GLD seem to move together intraday. Is there an intraday arbitrage?

Fixed before the first run on these data (every variant is reported, none picked afterwards):

Data      Alpaca SIP 1-minute bars, split/dividend adjusted. Regular session 09:30-15:59 (390
          minute slots), closes forward-filled within the day. A day is kept when both symbols
          have >= 300 regular-session bars (drops half days). QQQ-SPY is run through the same
          code as a reference pair that really does co-move.
Halves    H1 = 2025, H2 = 2026-01-01 .. 2026-12-07.
Part 1    Pearson correlation of non-overlapping 1-, 5- and 30-minute log returns (pooled within
          the group of days) and of open->close returns, by month and by half. Macro days =
          FOMC decision, CPI and jobs-report days; compared with the other days.
Part 2    Lead-lag: correlation of QQQ's 1-minute return with GLD's return k minutes earlier,
          k = -5..5 (negative k = QQQ leads). Predictive regression on non-overlapping 5-minute
          returns, each symbol's next 5 minutes on the other's last 5 minutes, per half.
Part 3    Pairs trade on the spread s = ln Q - beta * ln G.
          beta, corr  OLS slope and correlation of QQQ on GLD 5-minute returns over the previous
                      20 sessions (no look-ahead).
          Variant A (day anchor)  s measured from the 09:45 close; z = s / (sigma1 * sqrt(minutes
                      since 09:45)), sigma1 = std of 1-minute spread changes over the previous 20
                      sessions. Signals 10:00-15:30.
          Variant B (rolling)     z = (s - mean) / std of s over the last 60 minutes.
                      Signals 10:30-15:30; also exits after 60 minutes in the trade.
          Entry       |z| >= z_in, z_in in {1.5, 2.0, 2.5}; mean reversion: short the spread when
                      z > 0 (short $1 QQQ, long $beta GLD), long it when z < 0. One position at a
                      time; re-entry allowed after an exit.
          Exit        z crosses zero, or the 15:55 bar.
          Fills       one minute after the signal (signal on a bar's close, fill at the next
                      bar's close).
          Day filter  "all days", and "corr >= 0.3" (trade only when the trailing correlation
                      says the two actually move together).
          Returns     per $1 of gross notional: pos * (rQ - beta * rG) / (1 + |beta|).
          Costs       c per $ traded per fill: base 0.5 bp, stress 1.5 bp; a round trip costs 2c.
                      The opposite (momentum) side is reported too: its gross is minus the gross.
          Sharpe      daily P&L over every day of the half (no-trade days count as 0), x sqrt(252).
Adoption  a variant is worth taking further only if, on QQQ-GLD with base costs, its daily Sharpe
          is > 1.0 in BOTH halves with >= 50 trades in each, and its stress-cost average is > 0
          in both halves. Same test for the momentum side.
"""

from __future__ import annotations

from datetime import date, time
from pathlib import Path

import numpy as np
import pandas as pd

from tradingagents.strategies.opening_reversal.data import load_alpaca_minutes

START, END = date(2025, 1, 2), date(2026, 12, 7)
SPLIT = date(2026, 1, 1)
CACHE = Path(__file__).resolve().parents[1] / "dataflows" / "data_cache" / "intraday"
OUT = Path(__file__).resolve().parents[2] / "results" / "opening_reversal" / "QQQ_GLD_PAIR.md"

LOOKBACK = 20
ANCHOR, A_FIRST, LAST_SIGNAL, FLAT = 15, 30, 360, 385  # minute slots: 09:45, 10:00, 15:30, 15:55
B_WINDOW, B_FIRST, B_MAX_HOLD = 60, 60, 60
Z_INS = (1.5, 2.0, 2.5)
CORR_MIN = 0.3
COST_BASE, COST_STRESS = 0.5e-4, 1.5e-4


# ---------------------------------------------------------------- data


def rth_matrix(symbol: str) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    df = load_alpaca_minutes(symbol, START, END, cache_dir=CACHE, verbose=False)
    t = df.index.time
    df = df[(t >= time(9, 30)) & (t < time(16, 0))]
    frame = pd.DataFrame(
        {
            "day": df.index.date,
            "m": df.index.hour * 60 + df.index.minute - 570,
            "c": df["close"].to_numpy(),
            "o": df["open"].to_numpy(),
        }
    )
    closes = frame.pivot(index="day", columns="m", values="c").reindex(columns=range(390))
    closes = closes.ffill(axis=1).bfill(axis=1)
    opens = frame.groupby("day")["o"].first()
    counts = frame.groupby("day").size()
    return closes, opens, counts


def load_pair(a: str, b: str):
    ca, oa, na = rth_matrix(a)
    cb, ob, nb = rth_matrix(b)
    days = sorted(d for d in ca.index.intersection(cb.index) if na[d] >= 300 and nb[d] >= 300)
    la = np.log(ca.loc[days].to_numpy())
    lb = np.log(cb.loc[days].to_numpy())
    oc_a = la[:, -1] - np.log(oa.loc[days].to_numpy())
    oc_b = lb[:, -1] - np.log(ob.loc[days].to_numpy())
    return np.array(days), la, lb, oc_a, oc_b


def kmin_returns(logp: np.ndarray, k: int) -> np.ndarray:
    """Non-overlapping k-minute returns within each day (days x n)."""
    return np.diff(logp[:, np.arange(k - 1, 390, k)], axis=1)


def macro_days() -> set:
    out = set()
    for name in ("fomc_days.csv", "fred_cpi_days.csv", "fred_jobs_days.csv"):
        out |= set(pd.to_datetime(pd.read_csv(CACHE / name)["date"]).dt.date)
    return out


def corr(x: np.ndarray, y: np.ndarray) -> float:
    x, y = np.ravel(x), np.ravel(y)
    if len(x) < 10:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


# ---------------------------------------------------------------- part 1 and 2


def comovement_table(days, la, lb, oc_a, oc_b, mask_fn) -> dict:
    r1a, r1b = kmin_returns(la, 1), kmin_returns(lb, 1)
    r5a, r5b = kmin_returns(la, 5), kmin_returns(lb, 5)
    r30a, r30b = kmin_returns(la, 30), kmin_returns(lb, 30)
    rows = {}
    for label, m in mask_fn(days):
        if m.sum() == 0:
            continue
        rows[label] = {
            "days": int(m.sum()),
            "corr_1m": corr(r1a[m], r1b[m]),
            "corr_5m": corr(r5a[m], r5b[m]),
            "corr_30m": corr(r30a[m], r30b[m]),
            "corr_open_close": corr(oc_a[m], oc_b[m]) if m.sum() >= 10 else float("nan"),
            "same_sign_days_%": 100 * float(np.mean(np.sign(oc_a[m]) == np.sign(oc_b[m]))),
        }
    return rows


def by_month(days):
    months = np.array([f"{d:%Y-%m}" for d in days])
    for mo in sorted(set(months)):
        yield mo, months == mo


def by_half(days):
    h2 = np.array([d >= SPLIT for d in days])
    yield "H1 2025", ~h2
    yield "H2 2026", h2
    yield "all", np.ones(len(days), bool)


def lead_lag(la, lb, mask) -> dict:
    ra, rb = kmin_returns(la, 1)[mask], kmin_returns(lb, 1)[mask]
    out = {}
    n = ra.shape[1]
    for k in range(-5, 6):
        # k > 0: corr(QQQ_t, GLD_{t-k}) -> GLD leads; k < 0 -> QQQ leads
        if k >= 0:
            out[k] = corr(ra[:, k:], rb[:, : n - k])
        else:
            out[k] = corr(ra[:, : n + k], rb[:, -k:])
    return out


def predictive(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """OLS of y_{i+1} on x_i, non-overlapping 5-minute returns within the day. (slope, t)."""
    xs, ys = np.ravel(x[:, :-1]), np.ravel(y[:, 1:])
    xs = xs - xs.mean()
    slope = float((xs * (ys - ys.mean())).sum() / (xs**2).sum())
    resid = ys - ys.mean() - slope * xs
    se = np.sqrt((resid**2).sum() / (len(xs) - 2) / (xs**2).sum())
    return slope, slope / se


# ---------------------------------------------------------------- part 3


def trailing_stats(la, lb):
    """beta, corr and sigma1 per day from the previous LOOKBACK sessions."""
    r5a, r5b = kmin_returns(la, 5), kmin_returns(lb, 5)
    r1a, r1b = kmin_returns(la, 1), kmin_returns(lb, 1)
    n = len(la)
    beta, rho, sigma1 = (np.full(n, np.nan) for _ in range(3))
    for d in range(LOOKBACK, n):
        x, y = r5b[d - LOOKBACK : d].ravel(), r5a[d - LOOKBACK : d].ravel()
        cov = np.cov(y, x)
        beta[d] = cov[0, 1] / cov[1, 1]
        rho[d] = cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])
        sigma1[d] = (r1a[d - LOOKBACK : d] - beta[d] * r1b[d - LOOKBACK : d]).std()
    return beta, rho, sigma1


def z_anchor(sa, sb, beta, sigma1):
    s = (sa - sa[ANCHOR]) - beta * (sb - sb[ANCHOR])
    z = np.full(390, np.nan)
    mins = np.arange(390) - ANCHOR
    z[ANCHOR + 1 :] = s[ANCHOR + 1 :] / (sigma1 * np.sqrt(mins[ANCHOR + 1 :]))
    return z


def z_rolling(sa, sb, beta):
    s = pd.Series((sa - sa[0]) - beta * (sb - sb[0]))
    roll = s.rolling(B_WINDOW)
    sd = roll.std().to_numpy()
    z = (s.to_numpy() - roll.mean().to_numpy()) / np.where(sd > 0, sd, np.nan)
    return z


def simulate_day(z, sa, sb, beta, z_in, first, max_hold):
    trades = []
    pos, entry_t, entry_sign = 0, None, 0
    t = first
    while t <= FLAT:
        if pos == 0:
            if t <= LAST_SIGNAL and np.isfinite(z[t]) and abs(z[t]) >= z_in:
                entry_sign = np.sign(z[t])
                pos, entry_t = -entry_sign, t + 1
            t += 1
            continue
        crossed = np.isfinite(z[t]) and np.sign(z[t]) != entry_sign
        timed_out = max_hold is not None and t - entry_t >= max_hold
        if crossed or timed_out or t >= FLAT - 1:
            exit_t = min(t + 1, FLAT)
            ret = (sa[exit_t] - sa[entry_t]) - beta * (sb[exit_t] - sb[entry_t])
            trades.append((entry_t, exit_t, pos, pos * ret / (1 + abs(beta))))
            pos = 0
            t = exit_t + 1
            continue
        t += 1
    return trades


def backtest(days, la, lb, stats, variant, z_in, corr_filter):
    beta, rho, sigma1 = stats
    rows = []
    for d in range(LOOKBACK, len(days)):
        if corr_filter and not rho[d] >= CORR_MIN:
            continue
        if variant == "A":
            z = z_anchor(la[d], lb[d], beta[d], sigma1[d])
            trades = simulate_day(z, la[d], lb[d], beta[d], z_in, A_FIRST, None)
        else:
            z = z_rolling(la[d], lb[d], beta[d])
            trades = simulate_day(z, la[d], lb[d], beta[d], z_in, B_FIRST, B_MAX_HOLD)
        for e, x, p, r in trades:
            rows.append({"day": days[d], "entry": e, "exit": x, "pos": p, "beta": beta[d], "gross": r})
    return pd.DataFrame(rows, columns=["day", "entry", "exit", "pos", "beta", "gross"])


def summarize(trades: pd.DataFrame, all_days, side: int) -> dict:
    """side=+1 mean reversion as defined, -1 the opposite (momentum)."""
    n_days = len(all_days)
    if trades.empty:
        return {"trades": 0, "days_traded": 0}
    g = side * trades["gross"]
    out = {
        "trades": len(trades),
        "days_traded": trades["day"].nunique(),
        "win_%": 100 * float((g - 2 * COST_BASE > 0).mean()),
        "avg_hold_min": float((trades["exit"] - trades["entry"]).mean()),
        "gross_bp": 1e4 * float(g.mean()),
        "net_bp": 1e4 * float((g - 2 * COST_BASE).mean()),
        "net_stress_bp": 1e4 * float((g - 2 * COST_STRESS).mean()),
    }
    daily = (g - 2 * COST_BASE).groupby(trades["day"]).sum().reindex(all_days, fill_value=0.0)
    sd = daily.std()
    out["sharpe_net"] = float(daily.mean() / sd * np.sqrt(252)) if sd > 0 else float("nan")
    out["total_net_%"] = 100 * float(daily.sum())
    return out


# ---------------------------------------------------------------- report


def fmt(df: pd.DataFrame, digits=2) -> str:
    return df.to_markdown(floatfmt=f".{digits}f")


def main():
    mdays = macro_days()
    lines = ["# QQQ / GLD intraday co-movement and pairs trade (2025-01 .. 2026-12-07)", ""]
    lines += ["Pre-registered rules: see the module docstring of `tradingagents/strategies/qqq_gld_pair.py`.", ""]

    pairs = {}
    for a, b in (("QQQ", "GLD"), ("QQQ", "SPY")):
        pairs[f"{a}-{b}"] = load_pair(a, b)
    days_qg = pairs["QQQ-GLD"][0]
    lines += [f"Sessions used: {len(days_qg)} ({days_qg[0]} .. {days_qg[-1]}).", ""]

    # Part 1
    lines += ["## 1. How similar are they?", ""]
    for name, (days, la, lb, oca, ocb) in pairs.items():
        t = pd.DataFrame(comovement_table(days, la, lb, oca, ocb, by_half)).T
        lines += [f"**{name}, by half**", "", fmt(t), ""]
    days, la, lb, oca, ocb = pairs["QQQ-GLD"]
    monthly = pd.DataFrame(comovement_table(days, la, lb, oca, ocb, by_month)).T
    ref = pd.DataFrame(comovement_table(*pairs["QQQ-SPY"], by_month)).T
    monthly["QQQ-SPY corr_5m"] = ref["corr_5m"]
    lines += ["**QQQ-GLD by month** (last column: QQQ-SPY for reference)", "", fmt(monthly), ""]

    def macro_split(ds):
        is_macro = np.array([d in mdays for d in ds])
        h2 = np.array([d >= SPLIT for d in ds])
        for hl, hm in (("H1 2025", ~h2), ("H2 2026", h2), ("all", np.ones(len(ds), bool))):
            yield f"{hl} macro", hm & is_macro
            yield f"{hl} other", hm & ~is_macro

    macro = pd.DataFrame(comovement_table(days, la, lb, oca, ocb, macro_split)).T
    lines += ["**QQQ-GLD on macro days (FOMC / CPI / jobs) vs other days**", "", fmt(macro), ""]

    # Part 2
    lines += ["## 2. Does one lead the other?", ""]
    h2 = np.array([d >= SPLIT for d in days])
    ll = pd.DataFrame({h: lead_lag(la, lb, m) for h, m in (("H1 2025", ~h2), ("H2 2026", h2))})
    ll.index.name = "k (GLD leads by k min; <0 QQQ leads)"
    lines += ["Correlation of QQQ 1-minute return at t with GLD 1-minute return at t-k:", "", fmt(ll, 3), ""]
    r5a, r5b = kmin_returns(la, 5), kmin_returns(lb, 5)
    pred = {}
    for h, m in (("H1 2025", ~h2), ("H2 2026", h2)):
        s1, t1 = predictive(r5b[m], r5a[m])
        s2, t2 = predictive(r5a[m], r5b[m])
        pred[h] = {"GLD last 5m -> QQQ next 5m: slope": s1, "t-stat": t1,
                   "QQQ last 5m -> GLD next 5m: slope": s2, "t-stat (2)": t2}
    lines += ["Predictive regressions on non-overlapping 5-minute returns:", "", fmt(pd.DataFrame(pred).T, 3), ""]

    # Part 3
    lines += ["## 3. Pairs trade (spread mean reversion), costs included", ""]
    results = []
    adoption = []
    for name, (ds, a_, b_, _, _) in pairs.items():
        stats = trailing_stats(a_, b_)
        hmask = np.array([d >= SPLIT for d in ds])
        half_days = {"H1 2025": list(ds[LOOKBACK:][~hmask[LOOKBACK:]]), "H2 2026": list(ds[hmask])}
        if name == "QQQ-GLD":
            beta_s = pd.Series(stats[0][LOOKBACK:], index=ds[LOOKBACK:])
            rho_s = pd.Series(stats[1][LOOKBACK:], index=ds[LOOKBACK:])
            lines += [
                f"QQQ-GLD trailing hedge ratio beta: median {beta_s.median():.2f}, "
                f"5-95% {beta_s.quantile(.05):.2f}..{beta_s.quantile(.95):.2f}; trailing 5-min correlation: "
                f"median {rho_s.median():.2f}, share of days >= {CORR_MIN}: {100 * (rho_s >= CORR_MIN).mean():.0f}%.",
                "",
            ]
        for variant in ("A", "B"):
            for z_in in Z_INS:
                for cf in (False, True):
                    if name == "QQQ-SPY" and cf:
                        continue
                    tr = backtest(ds, a_, b_, stats, variant, z_in, cf)
                    for side, side_name in ((1, "reversion"), (-1, "momentum")):
                        ok = True
                        for h, hd in half_days.items():
                            sub = tr[tr["day"].isin(hd)] if not tr.empty else tr
                            s = summarize(sub, hd, side)
                            results.append(
                                {"pair": name, "variant": variant, "z_in": z_in,
                                 "filter": f"corr>={CORR_MIN}" if cf else "all days",
                                 "side": side_name, "half": h, **s}
                            )
                            ok &= (
                                s.get("trades", 0) >= 50
                                and s.get("sharpe_net", -9) > 1.0
                                and s.get("net_stress_bp", -9) > 0
                            )
                        if name == "QQQ-GLD":
                            adoption.append(
                                {"variant": variant, "z_in": z_in, "filter": "corr" if cf else "all",
                                 "side": side_name, "passes": ok}
                            )
    res = pd.DataFrame(results)
    cols = ["pair", "variant", "z_in", "filter", "side", "half", "trades", "days_traded", "win_%",
            "avg_hold_min", "gross_bp", "net_bp", "net_stress_bp", "sharpe_net", "total_net_%"]
    res = res[cols]
    res.to_csv(OUT.with_name("QQQ_GLD_PAIR_results.csv"), index=False)
    rev = res[res["side"] == "reversion"].drop(columns="side")
    lines += [
        "Mean-reversion side (the momentum side's gross is the negative of this; its net is in the csv "
        "and in the adoption table). bp are per $1 of gross notional per trade; base cost 1 bp, stress "
        "3 bp per round trip.",
        "",
        fmt(rev.set_index(["pair", "variant", "z_in", "filter", "half"])),
        "",
    ]
    ad = pd.DataFrame(adoption)
    lines += ["**Adoption test (QQQ-GLD, pre-registered)**", "", fmt(ad.set_index(["variant", "z_in", "filter", "side"])), ""]
    lines += [f"Variants passing: {int(ad['passes'].sum())} of {len(ad)}.", ""]

    lines += post_hoc_decomposition(pairs["QQQ-GLD"], ad)

    OUT.write_text("\n".join(lines))
    print("\n".join(lines))


def post_hoc_decomposition(pair, ad) -> list[str]:
    """Added AFTER the first run: is a passing variant a pair effect, or one leg's own trend?

    For each passing variant: split its P&L into the QQQ leg and the GLD leg, and run the same
    rule on each symbol alone (spread = the symbol's own log price, beta = 0).
    """
    ds, la, lb, _, _ = pair
    passing = ad[ad["passes"]]
    out = ["## 4. Post-hoc check of the passing variant(s) (added after the first run)", ""]
    if passing.empty:
        return out + ["Nothing passed.", ""]
    stats = trailing_stats(la, lb)
    zeros = np.zeros_like(la)
    r1a, r1b = kmin_returns(la, 1), kmin_returns(lb, 1)
    solo_sigma = {
        "QQQ": np.array([np.nan] * LOOKBACK + [r1a[d - LOOKBACK : d].std() for d in range(LOOKBACK, len(la))]),
        "GLD": np.array([np.nan] * LOOKBACK + [r1b[d - LOOKBACK : d].std() for d in range(LOOKBACK, len(lb))]),
    }
    hmask = np.array([d >= SPLIT for d in ds])
    half_days = {"H1 2025": list(ds[LOOKBACK:][~hmask[LOOKBACK:]]), "H2 2026": list(ds[hmask])}
    rows = []
    for _, p in passing.iterrows():
        side = 1 if p["side"] == "reversion" else -1
        cf = p["filter"] == "corr"
        tr = backtest(ds, la, lb, stats, p["variant"], p["z_in"], cf)
        day_idx = {d: i for i, d in enumerate(ds)}
        q_leg, g_leg = [], []
        for _, t in tr.iterrows():
            i = day_idx[t["day"]]
            scale = side * t["pos"] / (1 + abs(t["beta"]))
            q_leg.append(scale * (la[i, t["exit"]] - la[i, t["entry"]]))
            g_leg.append(-scale * t["beta"] * (lb[i, t["exit"]] - lb[i, t["entry"]]))
        tr["q_leg"], tr["g_leg"] = q_leg, g_leg
        label = f"{p['variant']} z>={p['z_in']} {p['filter']} {p['side']}"
        for h, hd in half_days.items():
            sub = tr[tr["day"].isin(hd)]
            rows.append({"rule": label, "run": "pair: QQQ leg only", "half": h,
                         "trades": len(sub), "gross_bp": 1e4 * sub["q_leg"].mean()})
            rows.append({"rule": label, "run": "pair: GLD leg only", "half": h,
                         "trades": len(sub), "gross_bp": 1e4 * sub["g_leg"].mean()})
        for sym, series in (("QQQ", la), ("GLD", lb)):
            solo_stats = (np.zeros(len(ds)), np.ones(len(ds)), solo_sigma[sym])
            st = backtest(ds, series, zeros, solo_stats, p["variant"], p["z_in"], False)
            for h, hd in half_days.items():
                s = summarize(st[st["day"].isin(hd)], hd, side)
                rows.append({"rule": label, "run": f"{sym} alone, same rule", "half": h,
                             "trades": s.get("trades", 0), "gross_bp": s.get("gross_bp"),
                             "net_bp": s.get("net_bp"), "net_stress_bp": s.get("net_stress_bp"),
                             "sharpe_net": s.get("sharpe_net")})
        for h, hd in half_days.items():
            s = summarize(tr[tr["day"].isin(hd)], hd, side)
            rows.append({"rule": label, "run": "pair as tested", "half": h, "trades": s["trades"],
                         "gross_bp": s["gross_bp"], "net_bp": s["net_bp"],
                         "net_stress_bp": s["net_stress_bp"], "sharpe_net": s["sharpe_net"]})
    df = pd.DataFrame(rows).set_index(["rule", "run", "half"]).sort_index()
    out += [
        "Per-trade gross split into the two legs (bp per $1 of the pair's gross notional), and the same "
        "rule run on each symbol by itself ($1 notional, beta = 0, sigma from that symbol's own 1-minute "
        "returns over the previous 20 sessions).",
        "",
        fmt(df),
        "",
    ]
    return out


if __name__ == "__main__":
    main()
