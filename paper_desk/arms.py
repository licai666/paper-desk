"""Arm A and Arm B. Demo checks are local and deterministic."""

from __future__ import annotations

from paper_desk.models import SYNTHETIC, ArmView, Proposal, Snapshot


def review(proposal: Proposal, snapshot: Snapshot) -> tuple[ArmView, ArmView]:
    return (arm_a(proposal, snapshot), arm_b(proposal, snapshot))


def arm_a(proposal: Proposal, snapshot: Snapshot) -> ArmView:
    del proposal
    if snapshot.label != SYNTHETIC:
        return ArmView("Arm A", False, "record is not synthetic")
    if not snapshot.quote_complete:
        return ArmView("Arm A", False, "quote is incomplete")
    return ArmView("Arm A", True, "synthetic quote is complete")


def arm_b(proposal: Proposal, snapshot: Snapshot) -> ArmView:
    del snapshot
    if not proposal.structure or proposal.max_loss is None or proposal.max_loss <= 0:
        return ArmView("Arm B", False, "max loss is not defined")
    return ArmView("Arm B", True, "max loss is defined")
