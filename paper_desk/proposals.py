"""Sample strategy families. A proposal is not an order."""

from __future__ import annotations

from dataclasses import dataclass

from paper_desk.models import Proposal, Snapshot


@dataclass(frozen=True)
class FamilyResult:
    family: str
    action: str
    proposal: Proposal | None


def collect_proposals(snapshot: Snapshot) -> tuple[FamilyResult, ...]:
    return (debit_family(snapshot), abstain_family(snapshot))


def debit_family(snapshot: Snapshot) -> FamilyResult:
    if not snapshot.quote_complete or snapshot.ask is None:
        return FamilyResult("debit_family", "abstain", None)
    proposal = Proposal(
        proposal_id=f"debit_family:{snapshot.snapshot_id}",
        family="debit_family",
        snapshot_id=snapshot.snapshot_id,
        contract=snapshot.contract,
        structure="long 1 synthetic call, debit limited to the ask",
        max_loss=snapshot.ask,
    )
    return FamilyResult("debit_family", "propose", proposal)


def abstain_family(snapshot: Snapshot) -> FamilyResult:
    del snapshot
    return FamilyResult("abstain_family", "abstain", None)
