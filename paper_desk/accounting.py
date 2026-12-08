"""Paper premium and marks. A missing later quote stays unmarked."""

from __future__ import annotations

from paper_desk.models import Snapshot


def premium_entry(fill: dict) -> dict:
    return {
        "entry": "premium",
        "proposal_id": fill["proposal_id"],
        "contract": fill["contract"],
        "premium": fill["limit_price"],
        "label": "SYNTHETIC",
    }


def mark_entry(fill: dict, later: Snapshot | None) -> dict:
    base = {
        "entry": "mark",
        "proposal_id": fill["proposal_id"],
        "contract": fill["contract"],
        "label": "SYNTHETIC",
    }
    if later is None or later.bid is None or later.contract != fill["contract"]:
        return {**base, "mark": None, "mark_snapshot_id": None, "note": "unmarked"}
    return {
        **base,
        "mark": format(later.bid, "f"),
        "mark_snapshot_id": later.snapshot_id,
        "note": "later synthetic quote",
    }
