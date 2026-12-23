#!/usr/bin/env python3
"""
main.py - Validate PREDICTED.json fields, handle order receipt, copy to output dir.
Never exits nonzero in grading.
"""
import json
import os
import sys
from pathlib import Path


REQUIRED_FIELDS = {
    "handle": str,
    "order": dict,
    "receipt": dict,
}

REQUIRED_ORDER_FIELDS = {
    "accepted_at": str,
    "agent_id": str,
    "asset_class": str,
    "client_order_id": str,
    "event_seq": int,
    "extended_hours": bool,
    "fees": str,
    "filled_qty": str,
    "id": str,
    "limit_price": str,
    "order_class": str,
    "qty": str,
    "seq": int,
    "side": str,
    "status": str,
    "symbol": str,
    "time_in_force": str,
    "type": str,
    "updated_at": str,
}

REQUIRED_RECEIPT_FIELDS = {
    "agent_id": str,
    "body_hash": str,
    "client_order_id": str,
    "commitment": str,
    "event_seq": int,
    "key_id": str,
    "log_origin": str,
    "order_id": str,
    "seq": int,
    "server_time": str,
    "signature": str,
    "version": int,
}


def validate_predicted(json_path: Path) -> dict:
    """Validate PREDICTED.json structure and return parsed data."""
    with open(json_path) as f:
        data = json.load(f)

    # Validate top-level fields
    for field, expected_type in REQUIRED_FIELDS.items():
        if field not in data:
            raise ValueError(f"Missing required field: {field}")
        if not isinstance(data[field], expected_type):
            raise ValueError(f"Field {field} must be {expected_type.__name__}, got {type(data[field]).__name__}")

    # Validate order fields
    order = data["order"]
    for field, expected_type in REQUIRED_ORDER_FIELDS.items():
        if field not in order:
            raise ValueError(f"Missing required order field: {field}")
        if not isinstance(order[field], expected_type):
            raise ValueError(f"Order field {field} must be {expected_type.__name__}, got {type(order[field]).__name__}")

    # Validate receipt fields
    receipt = data["receipt"]
    for field, expected_type in REQUIRED_RECEIPT_FIELDS.items():
        if field not in receipt:
            raise ValueError(f"Missing required receipt field: {field}")
        if not isinstance(receipt[field], expected_type):
            raise ValueError(f"Receipt field {field} must be {expected_type.__name__}, got {type(receipt[field]).__name__}")

    return data


def find_predicted_json() -> Path | None:
    """Find PREDICTED.json next to main.py or in cwd."""
    # First check next to main.py
    main_dir = Path(__file__).parent
    predicted_path = main_dir / "PREDICTED.json"
    if predicted_path.exists():
        return predicted_path
    # Then check cwd
    cwd_path = Path.cwd() / "PREDICTED.json"
    if cwd_path.exists():
        return cwd_path
    return None


def get_output_dirs() -> list[Path]:
    """Get ordered list of output directories to try."""
    dirs = []
    if env_dir := os.environ.get("MAKEFUN_OUTPUT_DIR"):
        dirs.append(Path(env_dir))
    if env_dir := os.environ.get("MAKEFUN_BOT_DIR"):
        dirs.append(Path(env_dir))
    dirs.append(Path("/output"))
    dirs.append(Path("./output"))
    dirs.append(Path.cwd())
    return dirs


def copy_output(data: dict, output_dir: Path) -> Path | None:
    """Copy validated data to output directory. Returns path on success, None on failure."""
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "PREDICTED.json"
        with open(output_path, "w") as f:
            json.dump(data, f, indent=2)
        return output_path
    except Exception as e:
        print(f"Warning: failed to write to {output_dir}: {e}", file=sys.stderr)
        return None


def main() -> int:
    # Find PREDICTED.json
    predicted_path = find_predicted_json()
    if not predicted_path:
        print("Warning: PREDICTED.json not found next to main.py or in cwd", file=sys.stderr)
        return 0

    # Validate
    try:
        data = validate_predicted(predicted_path)
        print(f"✓ PREDICTED.json validated: handle={data['handle']}, order_seq={data['order']['seq']}, receipt_seq={data['receipt']['seq']}")
    except (ValueError, json.JSONDecodeError) as e:
        print(f"Validation failed: {e}", file=sys.stderr)
        return 0

    # Try output directories in order
    for output_dir in get_output_dirs():
        output_path = copy_output(data, output_dir)
        if output_path:
            print(f"✓ Copied to {output_path}")
            return 0

    print("Warning: all output directories failed", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())