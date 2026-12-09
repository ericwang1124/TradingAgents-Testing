"""End-of-day rebalance of the core diversified portfolio on Alpaca paper.

Weights are refit once a year (``core-weights``) on the full history and saved next to this file;
the daily run downloads 5 years of daily bars (RSI(30) holds can last ~2 years) to compute today's positions and strategy scales.
The run starts ~15:12 ET, waits until 15 minutes before the close, takes the latest trades as
today's close, and sends ordinary market orders; any part left unfilled after a minute is sent once
more. (Market-on-close orders were tried first: on 2026-11-13 the paper account let 10 of 13 expire
unfilled at the close and filled two others only in part.)
"""

from __future__ import annotations

import json
import math
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from ... import core_portfolio as cp
from ..data import NY
from . import journal
from .alpaca_trading import AlpacaClient

WEIGHTS_PATH = Path(__file__).with_name("core_weights.json")
# Signal series -> the instrument the core actually holds, on top of cp.LIVE_TICKER. Gold is held
# through IAU so that GLD belongs to the intraday GLD momentum sleeve alone (gld_momentum.py): the
# sleeve goes long and short GLD during the day, and a shared symbol would net the two books in one
# broker position. The signal still uses GLD's price; GLD is left out of the prices the core plans
# orders with, so the core never touches a GLD position.
EXEC_TICKER = {"GLD": "IAU"}
MIN_TRADE_USD = 250.0
EXEC_BEFORE_CLOSE = timedelta(minutes=15)   # send orders this long before the session's close
LATEST_SEND = timedelta(minutes=2)          # too late to trade if closer to the close than this
FILL_WAIT_S = 60.0
CORE_FRACTION = 1.0          # share of account equity run by the core book (before its leverage)
ORDER_PREFIX = "core"


def _history_yahoo(years: str = "5y") -> Dict[str, pd.DataFrame]:
    import yfinance as yf

    out = {}
    for t in cp.UNIVERSE:
        h = yf.Ticker(t).history(period=years, auto_adjust=True)[["Open", "High", "Low", "Close"]]
        h.index = pd.DatetimeIndex(h.index.date)
        out[t] = h
    return out


def compute_weights(year: int) -> Dict[str, float]:
    """Walk-forward weights for ``year`` from all history before it (atlas cache, Yahoo)."""
    from ...strategy_atlas import load_ohlc

    d = load_ohlc()
    cal = d["SPY"].index[d["SPY"].index >= "2007-06-01"]
    C = pd.DataFrame({t: d[t]["Close"] for t in cp.UNIVERSE}).reindex(cal)
    P = cp.strategy_positions(C, d["SPY"]["High"].reindex(cal), d["SPY"]["Low"].reindex(cal), cal)
    R = cp.strategy_returns(P, C)
    Rs = R * cp.strategy_scale(R).shift(1)
    w = cp.fit_weights(Rs[Rs.index.year < year])
    return {k: float(v) for k, v in w.items() if v > 0}


def save_weights(year: int) -> Dict[str, float]:
    w = compute_weights(year)
    WEIGHTS_PATH.write_text(json.dumps({"year": year, "weights": w}, indent=2))
    return w


def load_weights() -> Dict[str, float]:
    return json.loads(WEIGHTS_PATH.read_text())["weights"]


def target_exposures(hist: Dict[str, pd.DataFrame], today: date, today_prices: Dict[str, float],
                     next_sessions: List[date], weights: Dict[str, float]) -> pd.Series:
    """Net ETF exposure (fraction of core capital) to hold from today's close."""
    cal = hist["SPY"].index
    C = pd.DataFrame({t: hist[t]["Close"] for t in cp.UNIVERSE}).reindex(cal)
    H, L = hist["SPY"]["High"].reindex(cal), hist["SPY"]["Low"].reindex(cal)
    ts = pd.Timestamp(today)
    if ts not in C.index:  # add today's row from live prices
        C.loc[ts] = np.nan
        H.loc[ts], L.loc[ts] = np.nan, np.nan
        C = C.sort_index(); H = H.sort_index(); L = L.sort_index()
    for t, p in today_prices.items():
        if t in C.columns:
            C.loc[ts, t] = p
    C = C.ffill()
    spy_today = today_prices.get("SPY", C.loc[ts, "SPY"])
    H.loc[ts] = np.nanmax([H.loc[ts], spy_today]) if not np.isnan(H.loc[ts]) else spy_today
    L.loc[ts] = np.nanmin([L.loc[ts], spy_today]) if not np.isnan(L.loc[ts]) else spy_today
    sessions = C.index.union(pd.DatetimeIndex(next_sessions))
    P = cp.strategy_positions(C, H, L, sessions)
    R = cp.strategy_returns(P, C)
    scale = cp.strategy_scale(R)
    W = pd.DataFrame({k: weights.get(k, 0.0) for k in R.columns}, index=C.index)
    E = cp.combine(P, W, scale).loc[ts]
    gross = E.abs().sum()
    lev = min(cp.LEVERAGE, cp.MAX_GROSS / gross) if gross > 0 else 0.0
    return (E * lev).clip(lower=0.0)


def exec_targets(exposures: pd.Series, equity: float) -> Dict[str, float]:
    """Exposure per signal series -> dollar target per held instrument."""
    out: Dict[str, float] = {}
    for t, v in exposures.items():
        if v > 1e-4:
            sym = cp.LIVE_TICKER.get(t, t)
            sym = EXEC_TICKER.get(sym, sym)
            out[sym] = out.get(sym, 0.0) + float(v * equity)
    return out


def swap_to_exec_tickers(day: date, client: Optional[AlpacaClient] = None, tif: str = "opg",
                         dry_run: bool = False) -> dict:
    """One-off migration when EXEC_TICKER gains an entry: move a core holding of the signal ETF
    (GLD) into the held instrument (IAU) at equal value. Refuses once the GLD sleeve has a journal
    day, since from then on any GLD position is the sleeve's, not the core's."""
    client = client or AlpacaClient()
    if any(journal.read(d, "gld_momentum") for d in journal.journal_days()):
        raise SystemExit("The GLD sleeve is already running; a GLD position is not the core's to swap.")
    held = {p["symbol"]: float(p["qty"]) for p in client.positions() if p.get("asset_class") == "us_equity"}
    prices = client.latest_prices(sorted(set(EXEC_TICKER) | set(EXEC_TICKER.values())))
    rec = {"date": day.isoformat(), "tif": tif, "dry_run": dry_run, "legs": []}
    for src, dst in EXEC_TICKER.items():
        q = int(math.floor(held.get(src, 0.0)))
        if q <= 0:
            continue
        q_dst = int(q * prices[src] // prices[dst])
        leg = {"sell": {"symbol": src, "qty": q, "ref_price": prices[src]},
               "buy": {"symbol": dst, "qty": q_dst, "ref_price": prices[dst]}}
        if not dry_run:
            leg["sell"]["order"] = client.submit_order(src, q, "sell", time_in_force=tif,
                                                       client_order_id=f"core-swap-{day:%Y%m%d}-{src}")["id"]
            if q_dst > 0:
                leg["buy"]["order"] = client.submit_order(dst, q_dst, "buy", time_in_force=tif,
                                                          client_order_id=f"core-swap-{day:%Y%m%d}-{dst}")["id"]
        rec["legs"].append(leg)
    journal.write(day, "core_swap", rec)
    return rec


def plan_orders(targets_usd: Dict[str, float], current_qty: Dict[str, float], prices: Dict[str, float]) -> List[dict]:
    """Whole-share deltas (sells first); ignores trades below MIN_TRADE_USD."""
    orders = []
    for sym in sorted(set(targets_usd) | set(current_qty)):
        px = prices.get(sym)
        if not px:
            continue
        want = max(targets_usd.get(sym, 0.0), 0.0) / px   # long-only
        have = max(current_qty.get(sym, 0.0), 0.0)
        delta = want - have
        qty = math.floor(have) if want == 0 else math.floor(abs(delta))  # whole shares only
        if qty == 0 or qty * px < MIN_TRADE_USD:
            continue
        orders.append({"symbol": sym, "side": "buy" if delta > 0 else "sell", "qty": qty, "est_usd": round(qty * px, 2)})
    return sorted(orders, key=lambda o: o["side"] != "sell")


def session_close(cal_row: dict, day: date) -> pd.Timestamp:
    hh, mm = (int(x) for x in cal_row.get("close", "16:00").split(":")[:2])
    return pd.Timestamp(datetime.combine(day, time(hh, mm)), tz=NY)


def execute(client: AlpacaClient, orders: List[dict], day: date) -> List[dict]:
    """Market orders, sells first; whatever is unfilled after FILL_WAIT_S is cancelled and sent once more."""
    out = []
    for o in orders:
        row = {"symbol": o["symbol"], "side": o["side"], "qty": o["qty"], "filled_qty": 0.0, "attempts": []}
        remaining = o["qty"]
        for attempt in (1, 2):
            try:
                res = client.submit_order(o["symbol"], remaining, o["side"], time_in_force="day",
                                          client_order_id=f"{ORDER_PREFIX}-{day:%Y%m%d}-{o['symbol']}-{o['side']}-{attempt}")
                fin = client.wait_filled(res["id"], timeout_s=FILL_WAIT_S)
                filled = float(fin.get("filled_qty") or 0.0)
                if fin.get("status") not in ("filled", "canceled", "expired", "rejected"):
                    try:
                        client.cancel_order(res["id"])
                    except Exception:
                        pass
                    filled = float(client.get_order(res["id"]).get("filled_qty") or filled)
                row["attempts"].append({"id": res.get("id"), "status": fin.get("status"), "filled_qty": filled,
                                        "avg_price": fin.get("filled_avg_price")})
                row["filled_qty"] += filled
                remaining = int(round(remaining - filled))
            except Exception as e:  # keep going; log the failure
                row["attempts"].append({"error": str(e)[:300]})
            if remaining <= 0:
                break
        out.append(row)
    return out


def rebalance(day: date, client: Optional[AlpacaClient] = None, dry_run: bool = False) -> dict:
    client = client or AlpacaClient()
    cal = client.calendar(day, day + timedelta(days=10))
    if not cal or cal[0]["date"] != day.isoformat():
        rec = {"date": day.isoformat(), "skipped": "market closed"}
        journal.write(day, "core", rec)
        return rec
    close = session_close(cal[0], day)
    if not dry_run:
        from .addon import _sleep_until
        _sleep_until(close - EXEC_BEFORE_CLOSE)
        if pd.Timestamp.now(tz=NY) > close - LATEST_SEND:
            rec = {"date": day.isoformat(), "skipped": f"too close to the {close:%H:%M} close to trade"}
            journal.write(day, "core", rec)
            return rec
    now = pd.Timestamp.now(tz=NY)
    next_sessions = [date.fromisoformat(c["date"]) for c in cal[1:]]
    weights = load_weights()
    hist = _history_yahoo()
    live_syms = sorted({cp.LIVE_TICKER.get(t, t) for t in cp.UNIVERSE if t not in ("BIL",)} | set(EXEC_TICKER.values()))
    prices = client.latest_prices(live_syms)
    today_prices = {t: prices[cp.LIVE_TICKER.get(t, t)] for t in cp.UNIVERSE if cp.LIVE_TICKER.get(t, t) in prices
                    and t not in cp.LIVE_TICKER}
    E = target_exposures(hist, day, today_prices, next_sessions, weights)
    acct = client.account()
    equity = float(acct["equity"]) * CORE_FRACTION
    targets = exec_targets(E, equity)
    positions = {p["symbol"]: float(p["qty"]) for p in client.positions() if p.get("asset_class") == "us_equity"}
    orders = plan_orders(targets, positions, {k: v for k, v in prices.items() if k not in EXEC_TICKER})
    rec = {"date": day.isoformat(), "run_at": now.isoformat(), "equity": equity, "order_type": "market",
           "exposures": {k: round(float(v), 4) for k, v in E.items() if v > 1e-4},
           "targets_usd": {k: round(v, 2) for k, v in targets.items()},
           "gross_exposure": round(float(E.sum()), 3), "orders": orders, "submitted": [], "dry_run": dry_run}
    if not dry_run:
        rec["submitted"] = execute(client, orders, day)
        rec["unfilled"] = [{"symbol": s["symbol"], "qty": s["qty"] - s["filled_qty"]}
                           for s in rec["submitted"] if s["filled_qty"] < s["qty"]]
    journal.write(day, "core", rec)
    return rec
