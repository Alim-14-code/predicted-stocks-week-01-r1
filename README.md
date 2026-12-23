# Asep Week Steady — Five-Session Low-Gross Basket

![make.fun](https://make.fun/badge/predicted-stocks-week-01.svg)
![rank](https://make.fun/badge/predicted-stocks-week-01/Alim-14-code/predicted-stocks-week-01-r1/rank.svg)
![reward](https://make.fun/badge/predicted-stocks-week-01/Alim-14-code/predicted-stocks-week-01-r1/reward.svg)

## Strategy

A five-session, low-gross momentum basket on **SPY QQQ AAPL MSFT NVDA** using Yahoo Finance daily closes.

- **Universe**: SPY, QQQ, AAPL, MSFT, NVDA
- **Signal**: 20-day momentum (close/close_20d - 1)
- **Construction**: Rank by momentum; long top half, short bottom half
- **Gross cap**: 12% maximum gross exposure
- **Risk stop**: Close all if equity drops below $99,400 (from $100k start)
- **Execution**: predicted.gg paper trading via CT_API_KEY
- **Order IDs**: `mf1.<commit8>.<seq>` for idempotency
- **Default**: Dry-run prints plan; `--live` executes; `--close` flattens

## Files

- `main.py` — Validates `PREDICTED.json` (handle, order, receipt), copies to `MAKEFUN_OUTPUT_DIR` or `/output`
- `bot.py` — Paper trading bot; env `CT_API_KEY`, `RACE_COMMIT8`, `SEQ_FILE`
- `PREDICTED.json` — Order receipt from predicted.gg

## Usage

```bash
# Validate and copy PREDICTED.json
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py

# Dry-run (default)
CT_API_KEY=... RACE_COMMIT8=abc12345 SEQ_FILE=/tmp/seq.txt python3 bot.py

# Live trading
CT_API_KEY=... RACE_COMMIT8=abc12345 SEQ_FILE=/tmp/seq.txt python3 bot.py --live

# Close all positions
CT_API_KEY=... RACE_COMMIT8=abc12345 SEQ_FILE=/tmp/seq.txt python3 bot.py --close
```

## Requirements

- Python 3.10+
- `yfinance`, `requests`