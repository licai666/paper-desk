"""The one recorder of paper trades. Each suggestion is recorded once."""

from __future__ import annotations

from paper_desk.models import Proposal, Snapshot


class PaperWriter:
    def __init__(self) -> None:
        self._fills: dict[str, dict] = {}

    def contains(self, proposal_id: str) -> bool:
        return proposal_id in self._fills

    def write(self, proposal: Proposal, snapshot: Snapshot) -> dict:
        existing = self._fills.get(proposal.proposal_id)
        if existing is not None:
            return {"status": "duplicate", "fill": existing}
        if snapshot.ask is None or proposal.max_loss is None:
            raise ValueError("writer refuses a fill without an ask and a max loss")
        fill = {
            "proposal_id": proposal.proposal_id,
            "family": proposal.family,
            "contract": snapshot.contract,
            "snapshot_id": snapshot.snapshot_id,
            "limit_price": format(snapshot.ask, "f"),
            "max_loss": format(proposal.max_loss, "f"),
            "label": "SYNTHETIC",
        }
        self._fills[proposal.proposal_id] = fill
        return {"status": "recorded", "fill": fill}
