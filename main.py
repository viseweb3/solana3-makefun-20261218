"""Solana hourly bars bot: momentum rotation with a cash brake.

Buy-and-hold owns all seven symbols equally, memecoins included, through
whatever the next 72 hours do. This bot tries to beat it two ways: own more
of what has actually been rising over the past 12 hours (and less of what
has not), and step into cash when nothing is rising, instead of riding
the whole basket down. It rebalances every 12 bars, keeps each position
under the 25% weight cap, and only trades when a position is meaningfully
away from its target, so fees and slippage stay small next to the moves it
is chasing. With too little history to judge momentum it starts as a plain
equal basket, close to the baseline it has to beat.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars  # noqa: E402

REBALANCE_EVERY = 12        # bars between rebalances
LOOKBACK = 12               # hours of momentum
MIN_HISTORY = 6             # bars needed before momentum means anything
TOP_N = 3
TOP_WEIGHTS = (0.25, 0.25, 0.25)
EQUAL_WEIGHT = 0.13         # starting basket, per symbol
DEFENSIVE = {}              # nothing rising: hold cash, not the basket
VOL_PENALTY = 0.5
MIN_TRADE_SHARE = 0.02      # ignore drifts under 2% of equity
BUY_SLIPPAGE_BPS = 300
SELL_SLIPPAGE_BPS = 300

history = {}                # symbol -> [close, ...]
last_seq = -1


def record(state):
    global last_seq
    if state.seq == last_seq:
        return
    last_seq = state.seq
    for symbol in state.symbols:
        close = state.close(symbol)
        if close:
            history.setdefault(symbol, []).append(close)


def momentum_score(closes):
    lookback = min(LOOKBACK, len(closes) - 1)
    if lookback < MIN_HISTORY:
        return None
    window = closes[-(lookback + 1):]
    total = window[-1] / window[0] - 1.0
    hourly = [window[i + 1] / window[i] - 1.0 for i in range(len(window) - 1)]
    mean = sum(hourly) / len(hourly)
    variance = sum((r - mean) ** 2 for r in hourly) / len(hourly)
    volatility = math.sqrt(variance) * math.sqrt(lookback)
    return total - VOL_PENALTY * volatility


def target_weights(state):
    scored = []
    for symbol in sorted(state.symbols):
        closes = history.get(symbol, [])
        score = momentum_score(closes)
        if score is not None:
            scored.append((score, symbol))
    if not scored:
        return {symbol: EQUAL_WEIGHT for symbol in sorted(state.symbols)
                if state.close(symbol)}
    scored.sort(key=lambda item: (-item[0], item[1]))
    winners = [(score, symbol) for score, symbol in scored[:TOP_N] if score > 0]
    if not winners:
        return dict(DEFENSIVE)
    return {symbol: TOP_WEIGHTS[i] for i, (_score, symbol) in enumerate(winners)}


def on_batch(state, batch):
    record(state)
    if state.warming_up:
        return []
    if state.seq % REBALANCE_EVERY != 0:
        return []
    targets = target_weights(state)
    equity = state.equity
    if equity <= 0:
        return []
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    orders = []

    # Sells first, so a rotation out of a loser is never blocked by cash.
    for symbol in sorted(state.positions):
        holding = state.positions[symbol]
        value = state.value(symbol, holding.qty)
        if value <= 0:
            continue
        target_value = int(targets.get(symbol, 0.0) * equity)
        excess = value - target_value
        if excess < max(min_notional, int(MIN_TRADE_SHARE * equity)):
            continue
        qty = holding.qty if target_value <= 0 else holding.qty * excess // value
        if qty > 0:
            orders.append({"side": "sell", "symbol": symbol, "qty": qty,
                           "max_slippage_bps": SELL_SLIPPAGE_BPS})

    cash = state.cash
    for symbol in sorted(targets):
        if state.close(symbol) is None:
            continue
        holding = state.positions.get(symbol)
        value = state.value(symbol, holding.qty) if holding else 0
        target_value = int(targets[symbol] * equity)
        deficit = target_value - value
        amount = min(deficit, cash, state.weight_room(symbol))
        if amount < max(min_notional, int(MIN_TRADE_SHARE * equity)):
            continue
        orders.append({"side": "buy", "symbol": symbol,
                       "notional_quote_units": amount,
                       "max_slippage_bps": BUY_SLIPPAGE_BPS})
        cash -= amount
    return orders[:state.hello["caps"]["max_orders_per_bar"]]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
