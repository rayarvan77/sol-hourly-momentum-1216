"""Solana hourly momentum rotation (72h net PnL, paper only).

Opens with a liquid 4-asset basket so the first hours are invested,
then every 6 bars re-ranks the universe by volatility-adjusted
momentum (lookback grows to 24h as history builds), keeping only
assets above their EMA trend whose momentum clears a noise bar.
Top 3 at the 25% weight cap; when the median asset's momentum is
negative the weight is cut to 15% and the rest sits in cash, which
is what lets it beat buy-and-hold in a falling window while staying
invested in a rising one. A 1.5%-of-equity no-trade band keeps
turnover (and the 10bp fee + slippage) down; no new buys in the
last bars, positions flatten at the end.
"""
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

BASKET = ("SOL", "WETH", "JITOSOL", "RAY")
hist = {}
targets = None
orders_sent = 0


def _ema(xs, span):
    a = 2.0 / (span + 1)
    v = xs[0]
    for x in xs[1:]:
        v = a * x + (1 - a) * v
    return v


def _rank(state):
    scores, moms = {}, []
    for sym, h in hist.items():
        look = min(24, len(h) - 1)
        if look < 4:
            continue
        mom = h[-1] / h[-1 - look] - 1
        moms.append(mom)
        rets = [math.log(h[i] / h[i - 1]) for i in range(len(h) - look, len(h))]
        vol = statistics.pstdev(rets) if len(rets) > 2 else 0.01
        span = min(24, len(h))
        if mom > 0.35 * vol * math.sqrt(look) and h[-1] > _ema(h[-2 * span:], span):
            bonus = 1.15 if sym in state.positions else 1.0  # hysteresis
            scores[sym] = mom / (vol + 0.002) * bonus
    top = sorted(scores, key=scores.get, reverse=True)[:3]
    weight = 0.15 if moms and statistics.median(moms) < 0 else 0.25
    return {s: weight for s in top}


def on_batch(state, batch):
    global targets, orders_sent
    for bar in batch["bars"]:
        hist.setdefault(bar["symbol"], []).append(int(bar["c"]))
    if state.warming_up:
        return []
    t = state.seq - state.warmup_bars
    if t < 2:
        targets = {s: 0.25 for s in BASKET if s in state.symbols}
    elif t % 6 == 0 or targets is None:
        targets = _rank(state)
    equity = state.equity
    if equity <= 0:
        return []
    orders, cash = [], state.cash
    # Sells first; their proceeds cannot fund this reply's buys.
    for sym, held in list(state.positions.items()):
        want = targets.get(sym, 0.0) * equity
        have = state.value(sym, held.qty)
        if have - want > 0.015 * equity and have > 0:
            qty = held.qty if want <= 0 else int(held.qty * (have - want) / have)
            if qty > 0:
                orders.append({"side": "sell", "symbol": sym, "qty": qty,
                               "max_slippage_bps": 250})
    if t < 68:  # no fresh exposure that only pays fees into the flatten
        for sym, w in targets.items():
            want = w * equity
            held = state.positions.get(sym)
            have = state.value(sym, held.qty) if held else 0
            spend = int(min(want - have, cash, state.weight_room(sym)))
            if want - have > 0.015 * equity and spend >= 1_000_000:
                orders.append({"side": "buy", "symbol": sym,
                               "notional_quote_units": spend,
                               "max_slippage_bps": 250})
                cash -= spend
    orders = orders[:16]
    orders_sent += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
