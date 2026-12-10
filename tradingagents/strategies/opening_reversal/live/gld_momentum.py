"""GLD intraday momentum sleeve (day-anchored z, |z| >= 2.5), GLD shares long or short, Alpaca paper.

Rule (backtest: results/opening_reversal/GLD_MOMENTUM.md, rule R1 at z 2.5; 2019-2025 net Sharpe
0.74 with 6 of 7 years positive, 2026 1.83):
  anchor  GLD close of the 09:45 bar.
  sigma1  std of GLD 1-minute returns over the previous 20 full sessions (SIP history).
  z_t     ln(P_t / anchor) / (sigma1 * sqrt(minutes since 09:45)), on each completed 1-minute bar.
  entry   flat and |z| >= 2.5 on a bar from 10:00 to 15:30: go long (z > 0) or short (z < 0) for
          NOTIONAL x account equity, whole shares, capped by BP_USE x buying power.
  exit    z changes sign (price back through the anchor), or at 15:55. One position at a time;
          re-entry allowed until 15:30 (the next check is two bars after an exit, as in the
          backtest).
Execution: market orders. While a position is open a day stop at the anchor sits at the broker, so
  the exit holds even while this process is down. Signals use IEX real-time bars (the free feed);
  sigma1 uses SIP history.
Runs on every full session whatever the morning GO/NO_GO (most of the edge comes from a handful of
  trend days, so it must not be filtered). Half days and closed days are skipped.
The core book holds its gold through IAU (core_rebalance.EXEC_TICKER), so GLD belongs to this
  sleeve alone; a GLD position found at the start of a day is a leftover and is closed first.
Process budget: one run lasts at most MAX_RUN_MIN minutes (the 2-hour background limit), keeps its
  state in journal/<date>/gld_momentum.json, and prints CONTINUE; run it again until it prints DONE.
"""

from __future__ import annotations

import math
import time as _time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ..data import NY, load_alpaca_minutes
from . import journal
from .alpaca_trading import AlpacaClient

SYMBOL = "GLD"
Z_IN = 2.5
NOTIONAL = 1.0              # x account equity
BP_USE = 0.9
LOOKBACK = 20               # sessions for sigma1
MIN_BARS = 300              # a session counts for sigma1 with at least this many regular-session bars
ANCHOR_SLOT = 15            # 09:45 bar
FIRST_SIGNAL = 30           # 10:00 bar
LAST_SIGNAL = 360           # 15:30 bar
FLAT_SLOT = 384             # after the 15:54 bar closes (15:55:00) -> flat
FIRST_LAUNCH = time(9, 44)
MAX_RUN_MIN = 115
POLL_OFFSET_S = 4           # seconds after the minute to read the bar that just closed
ORDER_PREFIX = "gldmom"
FLATTEN_AT = time(15, 57)


# ---------------------------------------------------------------- pure rule


def decide(pos: int, entry_sign: int, slot: int, z: float, cooldown_until: int = -1) -> Optional[str]:
    """Action after bar ``slot`` closes: 'long', 'short', 'exit' or None."""
    if pos == 0:
        if slot < cooldown_until or not (FIRST_SIGNAL <= slot <= LAST_SIGNAL) or not np.isfinite(z):
            return None
        if abs(z) >= Z_IN:
            return "long" if z > 0 else "short"
        return None
    if slot >= FLAT_SLOT:
        return "exit"
    if np.isfinite(z) and np.sign(z) != entry_sign:
        return "exit"
    return None


def zscores(closes: np.ndarray, anchor: float, sigma1: float) -> np.ndarray:
    """z for each slot (NaN up to and including the anchor slot and where closes are NaN)."""
    z = np.full(len(closes), np.nan)
    mins = np.arange(len(closes)) - ANCHOR_SLOT
    ok = mins > 0
    z[ok] = np.log(closes[ok] / anchor) / (sigma1 * np.sqrt(mins[ok]))
    return z


def z_at(price: float, anchor: float, sigma1: float, slot: int) -> float:
    if slot <= ANCHOR_SLOT or not np.isfinite(price) or not anchor or not sigma1:
        return float("nan")
    return float(math.log(price / anchor) / (sigma1 * math.sqrt(slot - ANCHOR_SLOT)))


def replay(closes: np.ndarray, sigma1: float) -> List[Tuple[int, int, int]]:
    """Run the rule over one day of 390 slot closes; returns (entry decision slot, exit decision slot,
    side). Fills happen one slot later in the backtest."""
    z = zscores(closes, closes[ANCHOR_SLOT], sigma1)
    pos, sign, cool, out, entry = 0, 0, -1, [], None
    for t in range(FIRST_SIGNAL, FLAT_SLOT + 1):
        act = decide(pos, sign, t, z[t], cool)
        if act in ("long", "short"):
            pos = sign = 1 if act == "long" else -1
            entry = t
            cool = -1
        elif act == "exit":
            out.append((entry, t, pos))
            pos, sign, cool = 0, 0, t + 2
    return out


def session_closes(bars: pd.DataFrame, day: date) -> np.ndarray:
    """390 regular-session slot closes for ``day`` (forward-filled; NaN before the first bar and for
    slots not closed yet)."""
    out = np.full(390, np.nan)
    if bars.empty:
        return out
    b = bars[bars.index.date == day]
    t = b.index.time
    b = b[(t >= time(9, 30)) & (t < time(16, 0))]
    slots = (b.index.hour * 60 + b.index.minute - 570).to_numpy()
    out[slots] = b["close"].to_numpy(dtype=float)
    return pd.Series(out).ffill().to_numpy(copy=True)


def sigma1_from_history(day: date) -> Tuple[float, List[str]]:
    minutes = load_alpaca_minutes(SYMBOL, day - timedelta(days=45), day - timedelta(days=1), verbose=False)
    t = minutes.index.time
    rth = minutes[(t >= time(9, 30)) & (t < time(16, 0))]
    days = [d for d, n in rth.groupby(rth.index.date).size().items() if n >= MIN_BARS and d < day][-LOOKBACK:]
    if len(days) < LOOKBACK:
        raise RuntimeError(f"only {len(days)} full sessions of GLD history")
    rets = []
    for d in days:
        c = pd.Series(session_closes(rth, d)).bfill().to_numpy()
        rets.append(np.diff(np.log(c)))
    return float(np.concatenate(rets).std()), [d.isoformat() for d in days]


# ---------------------------------------------------------------- live state


@dataclass
class State:
    sigma1: Optional[float] = None
    sigma_days: List[str] = field(default_factory=list)
    anchor: Optional[float] = None
    pos: int = 0                    # +1 long, -1 short, 0 flat
    entry_sign: int = 0
    qty: int = 0
    entry_price: Optional[float] = None
    entry_time: Optional[str] = None
    entry_slot: Optional[int] = None
    stop_id: Optional[str] = None
    cooldown_until: int = -1
    last_slot: int = -1
    n_orders: int = 0


def _now() -> pd.Timestamp:
    return pd.Timestamp.now(tz=NY)


def _slot_of(ts: pd.Timestamp) -> int:
    """Last completed bar slot at ``ts``."""
    return int((ts.hour * 60 + ts.minute) - 570 - 1)


def _sleep_until(ts: pd.Timestamp) -> None:
    while (rem := (ts - _now()).total_seconds()) > 0:
        _time.sleep(min(rem, 20))


class Sleeve:
    def __init__(self, day: date, client: Optional[AlpacaClient] = None, dry_run: bool = False,
                 notional: float = NOTIONAL):
        self.day, self.client, self.dry_run, self.notional = day, client or AlpacaClient(), dry_run, notional
        self.name = "gld_momentum_dry" if dry_run else "gld_momentum"
        self.rec: Dict[str, Any] = journal.read(day, self.name) or {
            "date": day.isoformat(), "rule": {"z_in": Z_IN, "notional_x_equity": notional, "symbol": SYMBOL},
            "status": "running", "dry_run": dry_run, "events": [], "trades": [], "state": asdict(State()),
            "pnl_usd": 0.0}
        self.st = State(**self.rec["state"])

    def reload(self) -> None:
        """Re-read the journal, picking up what another process (the intraday run) wrote meanwhile."""
        rec = journal.read(self.day, self.name)
        if rec:
            self.rec = rec
            self.st = State(**rec["state"])

    # --- bookkeeping ---------------------------------------------------------------------
    def save(self) -> None:
        self.rec["state"] = asdict(self.st)
        self.rec["pnl_usd"] = round(sum(t.get("pnl_usd") or 0.0 for t in self.rec["trades"]), 2)
        journal.write(self.day, self.name, self.rec)

    def log(self, msg: str, **kw) -> None:
        ev = {"time": _now().strftime("%H:%M:%S"), "msg": msg, **kw}
        self.rec["events"].append(ev)
        print(ev, flush=True)
        self.save()

    def finish(self, status: str = "done", **kw) -> str:
        self.rec["status"] = status
        self.rec.update(kw)
        self.save()
        return "DONE"

    # --- broker helpers ------------------------------------------------------------------
    def held_qty(self) -> int:
        if self.dry_run:
            return self.st.pos * self.st.qty
        for p in self.client.positions():
            if p.get("symbol") == SYMBOL:
                return int(float(p["qty"]))
        return 0

    def _coid(self, kind: str) -> str:
        self.st.n_orders += 1
        return f"{ORDER_PREFIX}-{self.day:%Y%m%d}-{kind}-{self.st.n_orders}"

    def market(self, qty: int, side: str, kind: str) -> Dict[str, Any]:
        if self.dry_run:
            px = self.client.latest_trade_price(SYMBOL)
            return {"status": "filled", "filled_qty": qty, "filled_avg_price": px, "filled_at": _now().isoformat()}
        o = self.client.submit_order(SYMBOL, qty, side, client_order_id=self._coid(kind))
        o = self.client.wait_filled(o["id"], 60)
        if o["status"] != "filled":
            try:
                self.client.cancel_order(o["id"])
            except Exception:
                pass
            o = self.client.get_order(o["id"])
        return o

    def place_stop(self) -> None:
        if self.dry_run or self.st.pos == 0 or self.st.anchor is None:
            return
        side = "sell" if self.st.pos > 0 else "buy"
        try:
            o = self.client.submit_order(SYMBOL, self.st.qty, side, order_type="stop",
                                         stop_price=round(self.st.anchor, 2), client_order_id=self._coid("stop"))
            self.st.stop_id = o["id"]
            self.log("protective stop placed", side=side, qty=self.st.qty, stop=round(self.st.anchor, 2))
        except Exception as exc:  # e.g. price already through the anchor; the loop exits instead
            self.st.stop_id = None
            self.log("stop not placed", error=str(exc)[:200])

    def cancel_stop(self) -> Optional[Dict[str, Any]]:
        """Cancel the protective stop; returns the order if it had filled instead."""
        if not self.st.stop_id or self.dry_run:
            return None
        sid, self.st.stop_id = self.st.stop_id, None
        try:
            self.client.cancel_order(sid)
        except Exception:
            pass
        for _ in range(20):
            o = self.client.get_order(sid)
            if o["status"] in ("canceled", "filled", "expired", "rejected"):
                break
            _time.sleep(0.5)
        return o if float(o.get("filled_qty") or 0) > 0 else None

    def cancel_open_sleeve_orders(self) -> int:
        if self.dry_run:
            return 0
        after = datetime.combine(self.day, datetime.min.time())
        n = 0
        for o in self.client.orders(after, status="open"):
            if o.get("symbol") == SYMBOL and str(o.get("client_order_id", "")).startswith(ORDER_PREFIX):
                try:
                    self.client.cancel_order(o["id"])
                    n += 1
                except Exception:
                    pass
        return n

    # --- trade records ---------------------------------------------------------------------
    def record_entry(self, side: int, order: Dict[str, Any], slot: int, z: float) -> None:
        qty = int(float(order.get("filled_qty") or 0))
        self.st.pos, self.st.entry_sign, self.st.qty = side, side, qty
        self.st.entry_price = float(order.get("filled_avg_price") or 0)
        self.st.entry_time, self.st.entry_slot = str(order.get("filled_at")), slot
        self.log("entry", side="long" if side > 0 else "short", qty=qty, price=self.st.entry_price,
                 z=round(float(z), 2), anchor=self.st.anchor)

    def record_exit(self, price: float, when: str, reason: str, slot: int) -> None:
        pnl = (price - self.st.entry_price) * self.st.qty * self.st.pos
        trade = {"side": "long" if self.st.pos > 0 else "short", "qty": self.st.qty,
                 "entry_price": self.st.entry_price, "entry_time": self.st.entry_time, "entry_slot": self.st.entry_slot,
                 "exit_price": price, "exit_time": when, "exit_slot": slot, "exit_reason": reason,
                 "pnl_usd": round(pnl, 2), "ret_pct": round(100 * self.st.pos * (price / self.st.entry_price - 1), 3)}
        self.rec["trades"].append(trade)
        self.st.pos = self.st.entry_sign = self.st.qty = 0
        self.st.entry_price = self.st.entry_time = self.st.entry_slot = None
        self.st.cooldown_until = slot + 2
        self.log("exit", **trade)

    # --- actions ---------------------------------------------------------------------------
    def enter(self, side: int, slot: int, z: float) -> None:
        acct = self.client.account()
        equity = float(acct["equity"])
        price = self.client.latest_trade_price(SYMBOL)
        bp = float(acct.get("daytrading_buying_power") or 0.0) or float(acct.get("buying_power") or 0.0)
        want = self.notional * equity
        if bp > 0:
            want = min(want, BP_USE * bp)
        qty = int(want // price)
        if qty <= 0:
            self.log("zero size; no entry", equity=equity, buying_power=bp)
            return
        o = self.market(qty, "buy" if side > 0 else "sell", "entry")
        if int(float(o.get("filled_qty") or 0)) <= 0:
            self.log("entry not filled", status=o.get("status"))
            return
        self.record_entry(side, o, slot, z)
        self.place_stop()
        self.save()

    def exit(self, slot: int, reason: str) -> None:
        stop_fill = self.cancel_stop()
        if stop_fill is not None and int(float(stop_fill["filled_qty"])) >= self.st.qty:
            self.record_exit(float(stop_fill["filled_avg_price"]), str(stop_fill.get("filled_at")), "stop at anchor", slot)
            return
        qty = abs(self.held_qty()) if not self.dry_run else self.st.qty
        if qty == 0:
            self.log("exit: already flat at the broker")
            self.record_exit(self.st.entry_price, _now().isoformat(), reason + " (already flat)", slot)
            return
        o = self.market(qty, "sell" if self.st.pos > 0 else "buy", "exit")
        self.record_exit(float(o.get("filled_avg_price") or 0), str(o.get("filled_at")), reason, slot)

    def check_stop_filled(self, slot: int) -> None:
        if self.dry_run or self.st.pos == 0 or not self.st.stop_id:
            return
        o = self.client.get_order(self.st.stop_id)
        if o["status"] == "filled":
            self.st.stop_id = None
            self.record_exit(float(o["filled_avg_price"]), str(o.get("filled_at")), "stop at anchor", slot)

    # --- main --------------------------------------------------------------------------------
    def session_ok(self) -> Optional[str]:
        cal = self.client.calendar(self.day, self.day)
        if not cal or cal[0]["date"] != self.day.isoformat():
            return "market closed"
        if cal[0].get("close", "16:00")[:5] != "16:00":
            return "half day"
        return None

    def run(self, max_minutes: float = MAX_RUN_MIN) -> str:
        if self.rec.get("status") in ("done", "skipped"):
            return "DONE"
        started = _now()
        why = self.session_ok()
        if why:
            self.log(f"skipped: {why}")
            return self.finish("skipped")
        first = pd.Timestamp(datetime.combine(self.day, FIRST_LAUNCH), tz=NY)
        if started < first - pd.Timedelta(minutes=4):
            _sleep_until(min(first, started + pd.Timedelta(minutes=max_minutes)))
            return "CONTINUE"
        if self.st.sigma1 is None:
            self.st.sigma1, self.st.sigma_days = sigma1_from_history(self.day)
            self.log("sigma1", sigma1=self.st.sigma1, sessions=f"{self.st.sigma_days[0]}..{self.st.sigma_days[-1]}")
            left = self.held_qty()
            if left != 0 and self.st.pos == 0:
                self.log("GLD position found at the start of the day; closing it", qty=left)
                self.cancel_open_sleeve_orders()
                self.market(abs(left), "sell" if left > 0 else "buy", "leftover")
        deadline = started + pd.Timedelta(minutes=max_minutes)
        while True:
            now = _now()
            slot = _slot_of(now)
            if slot >= FLAT_SLOT and self.st.pos == 0:
                return self.finish("done")
            if now >= deadline:
                self.save()
                return "CONTINUE"
            if slot > self.st.last_slot and slot >= ANCHOR_SLOT:
                try:
                    self.step(slot)
                except Exception as exc:  # keep running; an exit that failed is retried next bar
                    self.st.last_slot = slot
                    self.log("error", slot=slot, error=f"{type(exc).__name__}: {str(exc)[:300]}")
            nxt = now.floor("min") + pd.Timedelta(minutes=1, seconds=POLL_OFFSET_S)
            _sleep_until(min(nxt, deadline))

    def step(self, slot: int) -> None:
        self.st.last_slot = slot
        self.check_stop_filled(slot)
        bars = self.client.bars_today(SYMBOL, self.day)
        closes = session_closes(bars, self.day)
        closes[slot + 1:] = np.nan
        if self.st.anchor is None:
            a = closes[ANCHOR_SLOT]
            if not np.isfinite(a):
                a = self.client.latest_trade_price(SYMBOL)
                self.log("no IEX bar by 09:45; anchor from the latest trade", anchor=a)
            self.st.anchor = float(a)
            self.log("anchor", anchor=self.st.anchor)
        px = float(closes[slot])
        z = z_at(px, self.st.anchor, self.st.sigma1, slot)
        act = decide(self.st.pos, self.st.entry_sign, slot, z, self.st.cooldown_until)
        if act in ("long", "short"):
            self.enter(1 if act == "long" else -1, slot, z)
        elif act == "exit":
            self.exit(slot, "15:55 flat" if slot >= FLAT_SLOT else "back through the anchor")
        elif slot % 30 == 0:
            self.log("check", slot=slot, price=px, z=None if not np.isfinite(z) else round(z, 2), pos=self.st.pos)
        self.save()

    def flatten(self) -> str:
        """Safety net for the close routine: at 15:57, cancel sleeve orders and close any GLD left."""
        if self.session_ok():
            return "DONE"
        _sleep_until(pd.Timestamp(datetime.combine(self.day, FLATTEN_AT), tz=NY))
        # The intraday run keeps writing the journal while this process sleeps (it usually closes the
        # position at 15:55); start from its latest state, or the write below would erase its exit.
        self.reload()
        n = self.cancel_open_sleeve_orders()
        left = self.held_qty()
        if left != 0:
            o = self.market(abs(left), "sell" if left > 0 else "buy", "flatten")
            if self.st.pos != 0:
                self.st.stop_id = None
                self.record_exit(float(o.get("filled_avg_price") or 0), str(o.get("filled_at")), "15:57 safety flatten",
                                 FLAT_SLOT + 2)
            else:
                self.log("safety flatten of an untracked GLD position", qty=left, price=o.get("filled_avg_price"))
        self.log("flatten check", canceled_orders=n, gld_qty_before=left)
        return self.finish("done")


def run(day: date, dry_run: bool = False, max_minutes: float = MAX_RUN_MIN, flatten: bool = False) -> str:
    s = Sleeve(day, dry_run=dry_run)
    return s.flatten() if flatten else s.run(max_minutes)


# ---------------------------------------------------------------- shadow (after the fact, SIP)


def shadow(day: date) -> Dict[str, Any]:
    """What the rule did on ``day`` on SIP bars (fills one bar after each decision, 0.5 bp per fill)."""
    try:
        sigma1, _ = sigma1_from_history(day)
    except RuntimeError as exc:
        return {"available": False, "reason": str(exc)}
    m = load_alpaca_minutes(SYMBOL, day, day, verbose=False)
    t = m.index.time
    n_bars = int(((t >= time(9, 30)) & (t < time(16, 0)) & (m.index.date == day)).sum())
    closes = session_closes(m, day)
    if n_bars < MIN_BARS or np.isnan(closes[ANCHOR_SLOT]):
        return {"available": False, "reason": f"no full session ({n_bars} bars)"}
    closes = pd.Series(closes).bfill().to_numpy()
    trades = []
    for e, x, side in replay(closes, sigma1):
        pe, px = closes[min(e + 1, 389)], closes[min(x + 1, 389)]
        trades.append({"side": "long" if side > 0 else "short", "entry_slot": e + 1, "exit_slot": x + 1,
                       "net_bp": round(1e4 * (side * math.log(px / pe) - 2 * 0.5e-4), 1)})
    return {"available": True, "sigma1": sigma1, "anchor": float(closes[ANCHOR_SLOT]), "trades": trades,
            "net_bp": round(sum(t["net_bp"] for t in trades), 1)}
