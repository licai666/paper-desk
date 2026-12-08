"""Demo mode. The bundled input is a synthetic sample, not a live feed."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

from paper_desk.accounting import mark_entry, premium_entry
from paper_desk.arms import review
from paper_desk.flow_data import FlowDataError, load_synthetic_file
from paper_desk.ingest import ingest_records
from paper_desk.ledger import Ledger
from paper_desk.models import Decision
from paper_desk.proposals import FamilyResult, collect_proposals
from paper_desk.risk import evaluate
from paper_desk.writer import PaperWriter

SAMPLE = Path(__file__).resolve().parents[1] / "sample" / "synthetic_flow.json"


@dataclass(frozen=True)
class Report:
    source_name: str
    dataset: str
    notice: str
    gaps: tuple[dict, ...]
    families: tuple[FamilyResult, ...]
    decisions: tuple[Decision, ...]
    fills: tuple[dict, ...]
    marks: tuple[dict, ...]
    events: tuple[dict, ...]


def run_demo(path: str | Path = SAMPLE) -> Report:
    source = Path(path)
    raw = load_synthetic_file(source)
    batch = ingest_records(list(raw["snapshots"]), demo_mode=True)
    ledger = Ledger()
    for gap in batch.gaps:
        ledger.append("gap", gap)
    ordered = tuple(sorted(batch.snapshots, key=lambda item: item.observed_at))
    for snapshot in ordered:
        ledger.append("snapshot", {"snapshot_id": snapshot.snapshot_id, "label": snapshot.label})

    families: list[FamilyResult] = []
    decisions: list[Decision] = []
    fills: list[dict] = []
    marks: list[dict] = []
    if ordered:
        entry = ordered[0]
        later = next((item for item in ordered[1:] if item.contract == entry.contract), None)
        writer = PaperWriter()
        families = list(collect_proposals(entry))
        for result in families:
            ledger.append(
                "family",
                {"family": result.family, "action": result.action, "snapshot_id": entry.snapshot_id},
            )
            if result.proposal is None:
                continue
            views = review(result.proposal, entry)
            for view in views:
                ledger.append(
                    "arm",
                    {"arm": view.arm, "accept": view.accept, "proposal_id": result.proposal.proposal_id},
                )
            decision = evaluate(
                result.proposal,
                entry,
                views,
                now=entry.observed_at,
                paper_only=True,
                live=False,
                already_written=writer.contains(result.proposal.proposal_id),
            )
            decisions.append(decision)
            ledger.append(
                "decision",
                {
                    "proposal_id": decision.proposal_id,
                    "accepted": decision.accepted,
                    "reasons": list(decision.reasons),
                },
            )
            if not decision.accepted:
                continue
            written = writer.write(result.proposal, entry)
            if written["status"] != "recorded":
                continue
            fills.append(written["fill"])
            ledger.append("paper_fill", written["fill"])
            premium = premium_entry(written["fill"])
            mark = mark_entry(written["fill"], later)
            marks.append(mark)
            ledger.append("accounting_entry", premium)
            ledger.append("accounting_entry", mark)

    notice = str(raw.get("notice") or "SYNTHETIC SAMPLE")
    return Report(
        source_name=source.name,
        dataset="synthetic",
        notice=notice,
        gaps=batch.gaps,
        families=tuple(families),
        decisions=tuple(decisions),
        fills=tuple(fills),
        marks=tuple(marks),
        events=ledger.events,
    )


def format_report(report: Report) -> str:
    lines = [
        "Paper Desk demo",
        "Dataset: SYNTHETIC SAMPLE",
        f"File: {report.source_name}",
        report.notice,
        f"Gaps: {len(report.gaps)}",
    ]
    for result in report.families:
        lines.append(f"Family {result.family}: {result.action}")
    for decision in report.decisions:
        state = "accept" if decision.accepted else "reject"
        detail = ", ".join(decision.reasons) if decision.reasons else "all checks passed"
        lines.append(f"Risk {decision.proposal_id}: {state} ({detail})")
    if not report.fills:
        lines.append("Paper fills: 0")
    for fill in report.fills:
        lines.append(
            f"Paper fill {fill['proposal_id']} {fill['contract']} "
            f"limit {fill['limit_price']} ({fill['label']})"
        )
    for mark in report.marks:
        if mark["mark"] is None:
            lines.append(f"Mark {mark['proposal_id']}: unmarked")
        else:
            lines.append(
                f"Mark {mark['proposal_id']}: {mark['mark']} from {mark['mark_snapshot_id']} (synthetic quote)"
            )
    lines.append("Live routing is off. No account figure is computed.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    path = Path(args[0]) if args else SAMPLE
    try:
        report = run_demo(path)
    except FlowDataError as exc:
        print(f"Paper Desk demo stopped: {exc}")
        return 1
    print(format_report(report))
    return 0
