#!/usr/bin/env python3
"""
bot.py - predicted.gg paper trading bot.
Env: CT_API_KEY, RACE_COMMIT8, SEQ_FILE
Universe: SPY QQQ AAPL MSFT NVDA momentum Yahoo closes
Gross max 12% caps, stop equity below 99400 close all
--live --close flags, client_order_id mf1.<commit8>.<seq>
Dry-run default prints plan.
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import requests
import yfinance as yf


UNIVERSE = ["SPY", "QQQ", "AAPL", "MSFT", "NVDA"]
GROSS_CAP_PCT = 0.12  # 12% max gross exposure
STOP_EQUITY = 99400  # Close all if equity drops below this
BASE_EQUITY = 100000  # Starting equity for paper trading


def load_seq(seq_file: Path) -> int:
    """Load sequence number from file."""
    if seq_file.exists():
        with open(seq_file) as f:
            return int(f.read().strip())
    return 1


def save_seq(seq_file: Path, seq: int):
    """Save sequence number to file."""
    with open(seq_file, "w") as f:
        f.write(str(seq))


def get_momentum_signals() -> Dict[str, float]:
    """Fetch Yahoo closes and compute momentum signals."""
    signals = {}
    for symbol in UNIVERSE:
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="60d", interval="1d")
            if len(hist) < 20:
                print(f"Warning: insufficient data for {symbol}", file=sys.stderr)
                signals[symbol] = 0.0
                continue
            # Momentum: 20-day return
            close_now = hist["Close"].iloc[-1]
            close_20d = hist["Close"].iloc[-20]
            momentum = (close_now - close_20d) / close_20d
            signals[symbol] = momentum
            print(f"{symbol}: momentum={momentum:.4f} (close={close_now:.2f})")
        except Exception as e:
            print(f"Error fetching {symbol}: {e}", file=sys.stderr)
            signals[symbol] = 0.0
    return signals


def compute_target_weights(signals: Dict[str, float]) -> Dict[str, float]:
    """Compute target portfolio weights from momentum signals."""
    # Rank by momentum, long top, short bottom
    ranked = sorted(signals.items(), key=lambda x: x[1], reverse=True)
    n = len(ranked)
    weights = {}

    # Simple long/short: top half long, bottom half short
    long_count = n // 2
    for i, (symbol, mom) in enumerate(ranked):
        if i < long_count:
            weights[symbol] = 1.0 / long_count
        else:
            weights[symbol] = -1.0 / (n - long_count)

    # Scale to gross cap
    gross = sum(abs(w) for w in weights.values())
    if gross > GROSS_CAP_PCT:
        scale = GROSS_CAP_PCT / gross
        weights = {k: v * scale for k, v in weights.items()}

    return weights


def get_current_prices() -> Dict[str, float]:
    """Get current prices for universe."""
    prices = {}
    for symbol in UNIVERSE:
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1d", interval="1m")
            if len(hist) > 0:
                prices[symbol] = hist["Close"].iloc[-1]
            else:
                # Fallback to daily
                hist = ticker.history(period="1d")
                prices[symbol] = hist["Close"].iloc[-1]
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}", file=sys.stderr)
            prices[symbol] = 0.0
    return prices


def compute_equity(positions: Dict[str, float], prices: Dict[str, float], cash: float) -> float:
    """Compute total equity."""
    equity = cash
    for symbol, qty in positions.items():
        if symbol in prices:
            equity += qty * prices[symbol]
    return equity


def place_order(api_key: str, symbol: str, qty: float, side: str, client_order_id: str, live: bool) -> Optional[dict]:
    """Place order via predicted.gg API (paper trading)."""
    if not live:
        print(f"[DRY-RUN] Would place order: {side} {abs(qty):.4f} {symbol} (client_order_id={client_order_id})")
        return {"status": "dry-run", "client_order_id": client_order_id}

    url = "https://api.predicted.gg/v1/orders"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "symbol": symbol,
        "qty": str(abs(qty)),
        "side": side,
        "type": "market",
        "time_in_force": "day",
        "client_order_id": client_order_id,
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=10)
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"Order failed: {resp.status_code} {resp.text}", file=sys.stderr)
            return None
    except Exception as e:
        print(f"Order error: {e}", file=sys.stderr)
        return None


def close_all_positions(api_key: str, positions: Dict[str, float], commit8: str, seq: int, seq_file: Path, live: bool) -> int:
    """Close all positions."""
    prices = get_current_prices()
    new_seq = seq
    for symbol, qty in positions.items():
        if qty == 0:
            continue
        side = "sell" if qty > 0 else "buy"
        client_order_id = f"mf1.{commit8}.{new_seq}"
        place_order(api_key, symbol, abs(qty), side, client_order_id, live)
        new_seq += 1
    save_seq(seq_file, new_seq)
    return new_seq


def main():
    parser = argparse.ArgumentParser(description="predicted.gg paper trading bot")
    parser.add_argument("--live", action="store_true", help="Execute live orders (default: dry-run)")
    parser.add_argument("--close", action="store_true", help="Close all positions and exit")
    args = parser.parse_args()

    # Load env vars
    api_key = os.environ.get("CT_API_KEY")
    commit8 = os.environ.get("RACE_COMMIT8")
    seq_file_str = os.environ.get("SEQ_FILE")

    if not api_key:
        print("Error: CT_API_KEY not set", file=sys.stderr)
        sys.exit(1)
    if not commit8:
        print("Error: RACE_COMMIT8 not set", file=sys.stderr)
        sys.exit(1)
    if not seq_file_str:
        print("Error: SEQ_FILE not set", file=sys.stderr)
        sys.exit(1)

    commit8 = commit8[:8]  # Ensure 8 chars
    seq_file = Path(seq_file_str)
    seq = load_seq(seq_file)

    print(f"Bot starting: commit8={commit8}, seq={seq}, live={args.live}, close={args.close}")

    # Load or initialize positions
    positions_file = Path("positions.json")
    if positions_file.exists():
        with open(positions_file) as f:
            positions = json.load(f)
    else:
        positions = {symbol: 0.0 for symbol in UNIVERSE}

    cash = BASE_EQUITY  # Simplified: track cash separately

    if args.close:
        print("Closing all positions...")
        seq = close_all_positions(api_key, positions, commit8, seq, seq_file, args.live)
        print(f"Done. Final seq={seq}")
        return

    # Check stop equity
    prices = get_current_prices()
    equity = compute_equity(positions, prices, cash)
    print(f"Current equity: ${equity:.2f}")
    if equity < STOP_EQUITY:
        print(f"Equity ${equity:.2f} below stop ${STOP_EQUITY}, closing all positions...")
        seq = close_all_positions(api_key, positions, commit8, seq, seq_file, args.live)
        print(f"Done. Final seq={seq}")
        return

    # Compute signals and target weights
    signals = get_momentum_signals()
    target_weights = compute_target_weights(signals)

    print("\nTarget weights:")
    for symbol, weight in target_weights.items():
        print(f"  {symbol}: {weight:.4f}")

    # Compute target quantities
    target_qty = {}
    for symbol, weight in target_weights.items():
        if prices[symbol] > 0:
            target_qty[symbol] = (equity * weight) / prices[symbol]
        else:
            target_qty[symbol] = 0.0

    print("\nTarget quantities:")
    for symbol, qty in target_qty.items():
        print(f"  {symbol}: {qty:.4f}")

    # Execute trades to reach target
    print("\nExecuting trades...")
    for symbol in UNIVERSE:
        current_qty = positions.get(symbol, 0.0)
        target = target_qty.get(symbol, 0.0)
        diff = target - current_qty

        if abs(diff) < 0.0001:
            continue

        side = "buy" if diff > 0 else "sell"
        client_order_id = f"mf1.{commit8}.{seq}"
        result = place_order(api_key, symbol, abs(diff), side, client_order_id, args.live)

        if result:
            positions[symbol] = target
            seq += 1
            print(f"  {symbol}: {side} {abs(diff):.4f} -> {result.get('status', 'ok')}")

    # Save updated positions and sequence
    with open(positions_file, "w") as f:
        json.dump(positions, f, indent=2)
    save_seq(seq_file, seq)

    print(f"\nDone. Final seq={seq}")


if __name__ == "__main__":
    main()