# Free Solana Hourly Bars Sprint: 72h Net PnL

An offline, deterministic hourly Solana trading strategy for make.fun's
`solana-bars-1h` template, ranked by net PnL over a 72-hour forward
window. A prize requires finishing strictly above the house buy-and-hold
baseline, with at least 8 trades and drawdown at most 25%.

[![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/viseweb3/solana3-makefun-20261218/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e/leaderboard)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/viseweb3/solana3-makefun-20261218/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e)

## Strategy

Buy-and-hold owns all seven symbols equally, memecoins included, through
whatever the next 72 hours do. This bot rebalances every 12 bars toward
the three symbols with the best volatility-adjusted 12-hour momentum
(25% of equity each, the weight cap), and holds cash when no symbol's
momentum score is positive instead of riding the whole basket down. With
too little history to judge momentum it starts as a plain equal basket,
close to the baseline it has to beat. It only trades drifts over 2% of
equity, so fees and slippage stay small next to the moves it chases.

Tuned on the kit's dev bars with a local simulator approximating the
harness (next-bar-open fills, 10 bps fee + 5 bps slippage, flatten at
the end): it beat buy-and-hold in three of four rolling 72-hour dev
windows and over the full dev window, with drawdown in single digits.

## Run

The grader runs `python3 -P -s main.py`; `vendor/makefun_bars.py` is the
kit's Python SDK shim, copied unchanged. The bot is deterministic: it
reads no clock, environment, or randomness.
