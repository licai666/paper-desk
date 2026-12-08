"""Validate synthetic snapshots. Missing fields stay missing."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation

from paper_desk.models import SYNTHETIC, Snapshot

class LiveModeOff(RuntimeError):
    """Raised when a caller tries to leave demo mode."""


@dataclass(frozen=True)
class IngestBatch:
    snapshots: tuple[Snapshot, ...]
    gaps: tuple[dict, ...]


def ingest_records(records: list[dict], *, demo_mode: bool = True) -> IngestBatch:
    if not demo_mode:
        raise LiveModeOff("live mode is off")
    snapshots: list[Snapshot] = []
    gaps: list[dict] = []
    seen: set[str] = set()
    for index, record in enumerate(records):
        snapshot, reason = _one(record, seen)
        if snapshot is None:
            gaps.append({"index": index, "reason": reason, "snapshot_id": _text(record, "snapshot_id")})
            continue
        seen.add(snapshot.snapshot_id)
        snapshots.append(snapshot)
    return IngestBatch(tuple(snapshots), tuple(gaps))


def _one(record: dict, seen: set[str]) -> tuple[Snapshot | None, str]:
    if not isinstance(record, dict):
        return None, "record is not an object"
    snapshot_id = _text(record, "snapshot_id")
    if not snapshot_id:
        return None, "missing snapshot id"
    if snapshot_id in seen:
        return None, "duplicate snapshot id"
    if _text(record, "label") != SYNTHETIC:
        return None, "demo mode accepts synthetic records only"
    if not _text(record, "source") or not _text(record, "contract"):
        return None, "missing source or contract"
    observed_at = _time(record.get("observed_at"))
    if observed_at is None:
        return None, "missing or invalid observation time"
    numbers: dict[str, Decimal | None] = {}
    for key in ("bid", "ask", "dealer_gex", "unusual_flow"):
        parsed, invalid = _decimal(record.get(key))
        if invalid:
            return None, f"invalid {key.replace('_', ' ')}"
        numbers[key] = parsed
    if numbers["bid"] is None:
        return None, "missing bid"
    if numbers["ask"] is None:
        return None, "missing ask"
    if numbers["dealer_gex"] is None or numbers["unusual_flow"] is None:
        return None, "missing feed reading"
    snapshot = Snapshot(
        snapshot_id=snapshot_id,
        label=SYNTHETIC,
        source=_text(record, "source"),
        observed_at=observed_at,
        contract=_text(record, "contract"),
        bid=numbers["bid"],
        ask=numbers["ask"],
        dealer_gex=numbers["dealer_gex"],
        unusual_flow=numbers["unusual_flow"],
    )
    if not snapshot.quote_complete:
        return None, "quote is not usable"
    return snapshot, ""


def _text(record: dict, key: str) -> str:
    value = record.get(key)
    if value is None:
        return ""
    return str(value).strip()


def _time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed


def _decimal(value: object) -> tuple[Decimal | None, bool]:
    if value is None or value == "":
        return None, False
    try:
        return Decimal(str(value)), False
    except InvalidOperation:
        return None, True
