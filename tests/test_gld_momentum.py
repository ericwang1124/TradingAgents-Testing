import copy
from datetime import date

import numpy as np
import pandas as pd
import pytest

from tradingagents.strategies import core_portfolio as cp
from tradingagents.strategies.opening_reversal.live import core_rebalance as cr
from tradingagents.strategies.opening_reversal.live import gld_momentum as gm
from tradingagents.strategies.qqq_gld_pair import simulate_day, z_anchor


def _day(seed: int, drift: float = 0.0, sigma: float = 1e-3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    r = rng.normal(drift, sigma, 390)
    return 400 * np.exp(np.cumsum(r))


@pytest.mark.parametrize("seed,drift", [(s, d) for s in range(8) for d in (0.0, 2e-4, -2e-4)])
def test_live_rule_matches_the_backtest(seed, drift):
    """Decisions one bar before the backtest's fills, same sides (momentum = backtest's reversion
    trades flipped)."""
    closes = _day(seed, drift)
    sigma1 = 1e-3
    L = np.log(closes)
    zeros = np.zeros(390)
    z = z_anchor(L, zeros, 0.0, sigma1)
    bt = [(e, x, -int(p)) for e, x, p, _ in simulate_day(z, L, zeros, 0.0, gm.Z_IN, gm.FIRST_SIGNAL, None)]
    live = [(e + 1, x + 1, s) for e, x, s in gm.replay(closes, sigma1)]
    assert live == bt


def test_some_synthetic_days_trade():
    n = sum(len(gm.replay(_day(s, d), 1e-3)) for s in range(8) for d in (2e-4, -2e-4))
    assert n > 5


def test_decide_rules():
    assert gm.decide(0, 0, 30, 2.6) == "long"
    assert gm.decide(0, 0, 30, -2.6) == "short"
    assert gm.decide(0, 0, 29, 3.0) is None          # before 10:00
    assert gm.decide(0, 0, 361, 3.0) is None         # after 15:30
    assert gm.decide(0, 0, 100, 2.4) is None
    assert gm.decide(0, 0, 100, 3.0, cooldown_until=101) is None
    assert gm.decide(1, 1, 100, 0.5) is None         # still on the right side of the anchor
    assert gm.decide(1, 1, 100, -0.1) == "exit"
    assert gm.decide(-1, -1, 100, 0.1) == "exit"
    assert gm.decide(-1, -1, 384, -3.0) == "exit"    # 15:55


def test_session_closes_forward_fills_and_drops_extended_hours():
    idx = pd.DatetimeIndex(["2026-12-09 09:20", "2026-12-09 09:30", "2026-12-09 09:33", "2026-12-09 16:05"],
                           tz="America/New_York")
    bars = pd.DataFrame({"close": [1.0, 2.0, 3.0, 9.0]}, index=idx)
    c = gm.session_closes(bars, date(2026, 12, 9))
    assert c[0] == 2.0 and c[1] == 2.0 and c[3] == 3.0 and c[389] == 3.0


class _Client:
    def __init__(self, closes_by_slot, equity=100_000.0):
        self.closes, self.equity = closes_by_slot, equity
        self.orders_sent, self.canceled, self.qty = [], [], 0
        self.price = None

    def bars_today(self, symbol, day):
        idx = pd.DatetimeIndex([pd.Timestamp(f"{day} 09:30", tz="America/New_York") + pd.Timedelta(minutes=s)
                                for s in sorted(self.closes)])
        return pd.DataFrame({"close": [self.closes[s] for s in sorted(self.closes)]}, index=idx)

    def latest_trade_price(self, symbol):
        return self.price

    def account(self):
        return {"equity": str(self.equity), "buying_power": "400000"}

    def positions(self):
        return [{"symbol": "GLD", "qty": str(self.qty)}] if self.qty else []

    def submit_order(self, symbol, qty, side, order_type="market", stop_price=None, client_order_id=None, **k):
        oid = f"o{len(self.orders_sent)}"
        self.orders_sent.append((symbol, qty, side, order_type, stop_price))
        if order_type == "market":
            self.qty += qty if side == "buy" else -qty
            return {"id": oid, "status": "filled", "filled_qty": qty, "filled_avg_price": self.price, "filled_at": "t"}
        return {"id": oid, "status": "new", "filled_qty": 0}

    def wait_filled(self, oid, timeout):
        return {"id": oid, "status": "filled", "filled_qty": self.orders_sent[int(oid[1:])][1],
                "filled_avg_price": self.price, "filled_at": "t"}

    def get_order(self, oid):
        if oid in self.canceled:
            return {"id": oid, "status": "canceled", "filled_qty": 0}
        return {"id": oid, "status": "new", "filled_qty": 0}

    def cancel_order(self, oid):
        self.canceled.append(oid)


def test_sleeve_enters_short_with_stop_then_exits_through_the_anchor(monkeypatch):
    monkeypatch.setattr(gm.journal, "write", lambda *a, **k: None)
    monkeypatch.setattr(gm.journal, "read", lambda *a, **k: None)
    closes = {s: 400.0 for s in range(16)}
    c = _Client(closes)
    s = gm.Sleeve(date(2026, 12, 9), client=c)
    s.st.sigma1 = 1e-3
    # 10:00 bar: 2.7 sigma*sqrt(15) below the 09:45 anchor -> short
    closes[30] = 400.0 * np.exp(-2.7 * 1e-3 * np.sqrt(15))
    c.price = closes[30]
    s.step(30)
    assert s.st.anchor == 400.0 and s.st.pos == -1
    qty = int(100_000 // c.price)
    assert c.orders_sent[0] == ("GLD", qty, "sell", "market", None)
    assert c.orders_sent[1] == ("GLD", qty, "buy", "stop", 400.0)          # protective stop at the anchor
    # 10:01 still below the anchor: hold
    closes[31] = 399.0
    s.step(31)
    assert s.st.pos == -1 and len(c.orders_sent) == 2
    # 10:02 back above the anchor: cancel the stop, buy back at market
    closes[32] = 400.5
    c.price = 400.5
    s.step(32)
    assert c.canceled == ["o1"] and c.orders_sent[2] == ("GLD", qty, "buy", "market", None)
    assert s.st.pos == 0 and c.qty == 0 and s.st.cooldown_until == 34
    t = s.rec["trades"][0]
    assert t["side"] == "short" and t["pnl_usd"] == pytest.approx((closes[30] - 400.5) * qty, abs=0.01)


def test_flatten_keeps_the_exit_the_intraday_run_wrote_while_it_slept(monkeypatch):
    # The close routine starts the flatten safety net while the intraday run still holds the position;
    # the intraday run then exits at 15:55 and writes the journal. The flatten's write at 15:57 must
    # not replace that with the state it read at start.
    store = {}
    monkeypatch.setattr(gm.journal, "read", lambda day, name: copy.deepcopy(store.get(name)))
    monkeypatch.setattr(gm.journal, "write", lambda day, name, rec: store.__setitem__(name, copy.deepcopy(rec)))
    day = date(2026, 12, 10)
    c = _Client({})
    c.calendar = lambda a, b: [{"date": day.isoformat(), "close": "16:00"}]
    c.orders = lambda after, status="open": []
    intraday = gm.Sleeve(day, client=c)
    intraday.st.pos, intraday.st.entry_sign, intraday.st.qty, intraday.st.entry_price = -1, -1, 10, 100.0
    intraday.save()

    safety = gm.Sleeve(day, client=c)                     # reads pos=-1, then sleeps until 15:57

    def intraday_exits_meanwhile(_until):
        intraday.st.pos = 0
        intraday.rec["trades"].append({"side": "short", "pnl_usd": 20.0})
        intraday.save()

    monkeypatch.setattr(gm, "_sleep_until", intraday_exits_meanwhile)
    assert safety.flatten() == "DONE"
    rec = store["gld_momentum"]
    assert rec["trades"] == [{"side": "short", "pnl_usd": 20.0}] and rec["pnl_usd"] == 20.0
    assert rec["state"]["pos"] == 0 and rec["status"] == "done" and c.orders_sent == []


def test_core_holds_gold_through_iau_and_never_plans_gld_orders():
    E = pd.Series({"GLD": 0.05, "SPY": 0.2, "BTC-USD": 0.03})
    t = cr.exec_targets(E, 100_000)
    assert t == {"IAU": 5000.0, "SPY": 20000.0, cp.LIVE_TICKER["BTC-USD"]: 3000.0}
    prices = {"GLD": 345.0, "IAU": 70.0, "SPY": 700.0, "IBIT": 50.0}
    held = {"GLD": -290.0, "SPY": 28.0}     # the sleeve is short GLD at the time of the rebalance
    orders = cr.plan_orders(t, held, {k: v for k, v in prices.items() if k not in cr.EXEC_TICKER})
    assert all(o["symbol"] != "GLD" for o in orders)
    assert {"symbol": "IAU", "side": "buy", "qty": 71, "est_usd": 4970.0} in orders
