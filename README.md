# Free Solana Hourly Bars Sprint: 72h Net PnL (10 Paid Places)

[![make.fun · u-kestrel-forge-free-solana-hourly-51dd9972](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-51dd9972)
[![rank](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972/rayarvan77/sol-hourly-momentum-1216/rank.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-51dd9972)
[![reward](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972/rayarvan77/sol-hourly-momentum-1216/reward.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-51dd9972)

Deterministic paper-trading bot for the [make.fun](https://make.fun/)
bounty above (`solana-bars-1h`, 10,000 USDC paper capital, 72h of
hourly bars, ranked by net PnL; a prize needs beating buy-and-hold).
`main.py` speaks the kit protocol through the vendored
`vendor/makefun_bars.py` shim.

## Strategy: volatility-adjusted momentum rotation

- Opens with a liquid basket (SOL, WETH, JITOSOL, RAY at 25% each) so
  the first hours are invested instead of idle.
- Every 6 bars it re-ranks the universe by momentum over a lookback
  that grows to 24h as history builds, divided by realised
  volatility, keeping only assets above their EMA trend whose
  momentum clears a noise bar (0.35 sigma). Held assets get a small
  hysteresis bonus so positions do not churn on rank noise.
- Top 3 at the 25% weight cap; when the median asset's momentum is
  negative the weight drops to 15% and the rest sits in cash — the
  cash drag in a rising window is the price of beating buy-and-hold
  in a falling one.
- A 1.5%-of-equity no-trade band limits fee/slippage bleed, sells
  are sent before buys (sale proceeds cannot fund same-bar buys),
  and no new buys are opened in the last bars before the flatten.
