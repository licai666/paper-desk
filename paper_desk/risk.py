"""Yes/no checks before a trade is recorded. Anything missing or failing means no."""

from __future__ import annotations

from datetime import datetime, timedelta

from paper_desk.models import SYNTHETIC, ArmView, Decision, Proposal, Snapshot

FRESHNESS_WINDOW = timedelta(minutes=30)


def evaluate(
    proposal: Proposal,
    snapshot: Snapshot,
    views: tuple[ArmView, ...] | list[ArmView],
    *,
    now: datetime,
    paper_only: bool,
    live: bool,
    already_written: bool,
) -> Decision:
    reasons: list[str] = []
    if not paper_only:
        reasons.append("paper mode is off")
    if live:
        reasons.append("live mode is off")
    if snapshot.label != SYNTHETIC:
        reasons.append("record is not synthetic")
    if snapshot.snapshot_id != proposal.snapshot_id:
        reasons.append("proposal does not match the snapshot")
    if not snapshot.quote_complete:
        reasons.append("quote is incomplete")
    age = now - snapshot.observed_at
    if age < timedelta(0) or age > FRESHNESS_WINDOW:
        reasons.append("snapshot is outside the freshness window")
    by_arm = {view.arm: view for view in views}
    for name in ("Arm A", "Arm B"):
        view = by_arm.get(name)
        if view is None:
            reasons.append(f"{name} is missing")
        elif not view.accept:
            reasons.append(f"{name} rejected")
    if proposal.max_loss is None or proposal.max_loss <= 0:
        reasons.append("max loss is not defined")
    if already_written:
        reasons.append("proposal was already recorded")
    return Decision(proposal.proposal_id, not reasons, tuple(reasons))
