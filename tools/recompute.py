"""Audit results JSON independently of paper_desk (standard library only).

Usage: python3 tools/recompute.py /path/to/results.json

The engine currently omits qty and rounds displayed prices to cents. Without
qty, a positive integer multiple of the fee-adjusted price difference is only
a consistency check, not an independent verification of the recorded P&L.
Assumes the standard multiplier (100) and commission ($0.65 per side).
"""
import argparse
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

CENT = Decimal("0.01")
FEE = Decimal("0.65")
MULTIPLIER = Decimal(100)


def money(value):
    return Decimal(str(value))


def per_contract(trade):
    """An open year-end mark incurs only the entry commission."""
    sides = 1 if trade["close_date"] is None else 2
    return (money(trade["close_price"]) - money(trade["premium"])) * MULTIPLIER - FEE * sides


def scale_matches(unit, recorded):
    """Does any positive integer qty explain the recorded P&L to a cent?

    This uses the displayed prices; sub-cent source prices can cause a
    discrepancy even when the engine's original arithmetic was correct.
    """
    if not unit:
        return abs(recorded) <= CENT
    candidate = max(1, (recorded / unit).to_integral_value(rounding=ROUND_HALF_UP))
    return abs(unit * candidate - recorded) <= CENT


def recompute(results):
    """Return one audit summary per learning arm, without modifying results."""
    summaries = {}
    for name, arm in results["learn"]["arms"].items():
        checked = unchecked_qty = mismatches = scale_mismatches = 0
        recorded_sum = recomputed_sum = Decimal(0)
        for trade in arm["trades"]:
            recorded = money(trade["pnl"])
            recorded_sum += recorded
            unit = per_contract(trade)
            qty = trade.get("qty")
            if qty is None:
                unchecked_qty += 1
                if not scale_matches(unit, recorded):
                    scale_mismatches += 1
                    mismatches += 1
                continue

            quantity = money(qty)
            if not quantity.is_finite() or quantity < 1 or quantity != quantity.to_integral_value():
                raise ValueError(f"{name}: qty must be a positive integer")
            expected = (unit * quantity).quantize(CENT, rounding=ROUND_HALF_UP)
            checked += 1
            recomputed_sum += expected
            if abs(expected - recorded) > CENT:
                mismatches += 1

        arm_total = money(arm["pnl"])
        summaries[name] = {
            "checked": checked,
            "mismatches": mismatches,
            "unchecked_qty": unchecked_qty,
            "scale_checked": unchecked_qty,
            "scale_mismatches": scale_mismatches,
            "total_recorded": float(arm_total),
            "total_recomputed": None if unchecked_qty else float(recomputed_sum),
            "recorded_trade_sum": float(recorded_sum),
            "recorded_total_matches": abs(recorded_sum - arm_total) <= CENT,
            "recomputed_total_matches": (
                None if unchecked_qty else abs(recomputed_sum - arm_total) <= CENT
            ),
        }
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    with args.results.open(encoding="utf-8") as source:
        results = json.load(source, parse_float=Decimal)
    print(json.dumps(recompute(results), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
