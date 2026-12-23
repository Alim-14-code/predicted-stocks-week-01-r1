#!/usr/bin/env python3
"""
main.py - Validate PREDICTED.json fields, handle order receipt, copy to MAKEFUN_OUTPUT_DIR or /output.
Updated comment: validates handle, order, receipt structure; copies to output dir.
"""
import json
import os
import shutil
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


def copy_output(data: dict, output_dir: Path) -> Path:
    """Copy validated data to output directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "PREDICTED.json"
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)
    return output_path


def main():
    predicted_path = Path("PREDICTED.json")
    if not predicted_path.exists():
        print(f"Error: {predicted_path} not found", file=sys.stderr)
        sys.exit(1)

    # Validate
    try:
        data = validate_predicted(predicted_path)
        print(f"✓ PREDICTED.json validated: handle={data['handle']}, order_seq={data['order']['seq']}, receipt_seq={data['receipt']['seq']}")
    except (ValueError, json.JSONDecodeError) as e:
        print(f"Validation failed: {e}", file=sys.stderr)
        sys.exit(1)

    # Determine output directory
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output_path = copy_output(data, output_dir)
    print(f"✓ Copied to {output_path}")


if __name__ == "__main__":
    main()