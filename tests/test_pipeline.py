"""Gates for the synthetic Paper Desk demo."""

from __future__ import annotations

import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from paper_desk.arms import review
from paper_desk.demo import SAMPLE, format_report, run_demo
from paper_desk.flow_data import FlowDataError, load_synthetic_file
from paper_desk.ingest import LiveModeOff, ingest_records
from paper_desk.models import Proposal, Snapshot
from paper_desk.risk import evaluate
from paper_desk.writer import PaperWriter

ROOT = Path(__file__).resolve().parents[1]


def _write(tmp_path: Path, snapshots: list[dict], *, dataset: str = "synthetic") -> Path:
    path = tmp_path / "synthetic_flow.json"
    path.write_text(
        json.dumps(
            {
                "dataset": dataset,
                "notice": "SYNTHETIC SAMPLE",
                "snapshots": snapshots,
            }
        ),
        encoding="utf-8",
    )
    return path


def _record(**overrides: object) -> dict:
    base = {
        "snapshot_id": "syn-100",
        "label": "SYNTHETIC",
        "source": "sample-flow-data",
        "observed_at": "2026-06-01T14:30:00Z",
        "contract": "SYN-20260619-C-100",
        "bid": "1.20",
        "ask": "1.35",
        "dealer_gex": "0.15",
        "unusual_flow": "1.00",
    }
    base.update(overrides)
    return base


def test_sample_file_is_labeled_synthetic():
    raw = load_synthetic_file(SAMPLE)
    assert raw["dataset"] == "synthetic"
    assert "SYNTHETIC SAMPLE" in raw["notice"]
    assert raw["snapshots"]
    assert {row["label"] for row in raw["snapshots"]} == {"SYNTHETIC"}


def test_demo_records_one_fill_and_a_later_mark():
    report = run_demo(SAMPLE)
    text = format_report(report)
    assert report.dataset == "synthetic"
    assert len(report.fills) == 1
    assert report.fills[0]["limit_price"] == "1.35"
    assert report.fills[0]["label"] == "SYNTHETIC"
    assert len(report.marks) == 1
    assert report.marks[0]["mark"] == "1.10"
    assert report.marks[0]["mark_snapshot_id"] == "syn-002"
    assert [item.action for item in report.families] == ["propose", "abstain"]
    assert "SYNTHETIC SAMPLE" in text
    assert "Live routing is off" in text
    fill_events = [event for event in report.events if event["kind"] == "paper_fill"]
    assert len(fill_events) == 1


def test_missing_ask_is_not_invented(tmp_path: Path):
    report = run_demo(_write(tmp_path, [_record(ask=None)]))
    assert report.fills == ()
    assert report.gaps[0]["reason"] == "missing ask"
    assert not any(event["kind"] == "paper_fill" for event in report.events)


def test_unlabeled_record_is_rejected(tmp_path: Path):
    report = run_demo(_write(tmp_path, [_record(label="other")]))
    assert report.fills == ()
    assert report.gaps[0]["reason"] == "demo mode accepts synthetic records only"


def test_file_without_synthetic_dataset_is_refused(tmp_path: Path):
    path = _write(tmp_path, [_record()], dataset="other")
    with pytest.raises(FlowDataError, match="labeled synthetic"):
        run_demo(path)


def test_remote_source_is_refused():
    with pytest.raises(FlowDataError, match="local synthetic file"):
        load_synthetic_file("https://example.test/feed.json")


def test_live_mode_is_off():
    with pytest.raises(LiveModeOff, match="live mode is off"):
        ingest_records([_record()], demo_mode=False)


def test_stale_snapshot_and_live_flag_reject():
    batch = ingest_records([_record()])
    snapshot = batch.snapshots[0]
    proposal = Proposal(
        proposal_id="debit_family:syn-100",
        family="debit_family",
        snapshot_id=snapshot.snapshot_id,
        contract=snapshot.contract,
        structure="long 1 synthetic call",
        max_loss=snapshot.ask,
    )
    views = review(proposal, snapshot)
    stale = evaluate(
        proposal,
        snapshot,
        views,
        now=snapshot.observed_at + timedelta(minutes=31),
        paper_only=True,
        live=False,
        already_written=False,
    )
    assert not stale.accepted
    assert "snapshot is outside the freshness window" in stale.reasons
    live = evaluate(
        proposal,
        snapshot,
        views,
        now=snapshot.observed_at,
        paper_only=True,
        live=True,
        already_written=False,
    )
    assert not live.accepted
    assert "live mode is off" in live.reasons


def test_missing_arm_rejects():
    batch = ingest_records([_record()])
    snapshot = batch.snapshots[0]
    proposal = Proposal(
        proposal_id="debit_family:syn-100",
        family="debit_family",
        snapshot_id=snapshot.snapshot_id,
        contract=snapshot.contract,
        structure="long 1 synthetic call",
        max_loss=snapshot.ask,
    )
    only_a = (review(proposal, snapshot)[0],)
    decision = evaluate(
        proposal,
        snapshot,
        only_a,
        now=snapshot.observed_at,
        paper_only=True,
        live=False,
        already_written=False,
    )
    assert not decision.accepted
    assert "Arm B is missing" in decision.reasons


def test_writer_records_a_proposal_once():
    batch = ingest_records([_record()])
    snapshot = batch.snapshots[0]
    proposal = Proposal(
        proposal_id="debit_family:syn-100",
        family="debit_family",
        snapshot_id=snapshot.snapshot_id,
        contract=snapshot.contract,
        structure="long 1 synthetic call",
        max_loss=Decimal("1.35"),
    )
    writer = PaperWriter()
    first = writer.write(proposal, snapshot)
    second = writer.write(proposal, snapshot)
    assert first["status"] == "recorded"
    assert second["status"] == "duplicate"
    assert second["fill"] is first["fill"]


def test_single_snapshot_stays_unmarked(tmp_path: Path):
    report = run_demo(_write(tmp_path, [_record()]))
    assert len(report.fills) == 1
    assert report.marks[0]["mark"] is None
    assert report.marks[0]["note"] == "unmarked"


def test_arm_b_rejects_when_max_loss_is_missing():
    batch = ingest_records([_record()])
    snapshot = batch.snapshots[0]
    proposal = Proposal(
        proposal_id="debit_family:syn-100",
        family="debit_family",
        snapshot_id=snapshot.snapshot_id,
        contract=snapshot.contract,
        structure="long 1 synthetic call",
        max_loss=None,
    )
    views = review(proposal, snapshot)
    assert views[1].arm == "Arm B"
    assert views[1].accept is False
    decision = evaluate(
        proposal,
        snapshot,
        views,
        now=snapshot.observed_at,
        paper_only=True,
        live=False,
        already_written=False,
    )
    assert not decision.accepted
    assert any("Arm B rejected" == reason or "max loss" in reason for reason in decision.reasons)
