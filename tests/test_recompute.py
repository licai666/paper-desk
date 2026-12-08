"""Independent trade-accounting fixtures matching engine.py's result layout."""
import json
import subprocess
import sys
from pathlib import Path

from tools.recompute import recompute


def trade(pnl=297.40, **changes):
    result = {
        "date": "2024-01-02",
        "action": "buy",
        "kind": "call",
        "strike": 450.0,
        "expiry": "2024-02-02",
        "premium": 3.50,
        "close_date": "2024-01-10",
        "close_price": 5.00,
        "pnl": pnl,
        "reason": "fixture",
    }
    result.update(changes)
    return result


def fixture(trades, pnl):
    return {"learn": {"arms": {"trend": {"pnl": pnl, "trades": trades}}}}


def audit(trades, pnl):
    return recompute(fixture(trades, pnl))["trend"]


def test_known_quantity_profit():
    result = audit([trade(qty=2)], 297.40)
    assert result["checked"] == 1
    assert result["mismatches"] == 0
    assert result["total_recomputed"] == 297.40
    assert result["recomputed_total_matches"] is True


def test_known_quantity_loss():
    result = audit([trade(-152.60, qty=2, close_price=2.75)], -152.60)
    assert result["total_recomputed"] == -152.60
    assert result["mismatches"] == 0


def test_open_mark_only_pays_entry_fee():
    result = audit([trade(298.70, qty=2, close_date=None)], 298.70)
    assert result["total_recomputed"] == 298.70
    assert result["mismatches"] == 0


def test_cent_tolerance_and_mismatch():
    result = audit([trade(297.41, qty=2), trade(297.42, qty=2)], 594.83)
    assert result["checked"] == 2
    assert result["mismatches"] == 1
    assert result["recorded_total_matches"] is True
    assert result["recomputed_total_matches"] is False


def test_missing_quantity_only_checks_scale():
    result = audit([trade(), trade(100), trade(-297.40)], 100)
    assert result["checked"] == 0
    assert result["unchecked_qty"] == 3
    assert result["scale_checked"] == 3
    assert result["scale_mismatches"] == 2
    assert result["mismatches"] == 2
    assert result["total_recomputed"] is None
    assert result["recomputed_total_matches"] is None
    assert result["recorded_total_matches"] is True


def test_mixed_quantities_and_inconsistent_arm_total():
    result = audit([trade(qty=2), trade()], 600)
    assert result["checked"] == 1
    assert result["unchecked_qty"] == 1
    assert result["recorded_trade_sum"] == 594.8
    assert result["recorded_total_matches"] is False
    assert result["total_recomputed"] is None


def test_empty_arm():
    result = audit([], 0)
    assert result["checked"] == 0
    assert result["total_recomputed"] == 0
    assert result["recomputed_total_matches"] is True


def test_cli(tmp_path):
    source = tmp_path / "results.json"
    source.write_text(json.dumps(fixture([trade(qty=2)], 297.40)))
    script = Path(__file__).resolve().parents[1] / "tools" / "recompute.py"
    process = subprocess.run([sys.executable, str(script), str(source)],
                             check=True, capture_output=True, text=True)
    assert json.loads(process.stdout)["trend"]["total_recomputed"] == 297.40
