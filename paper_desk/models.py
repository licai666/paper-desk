"""Shared records passed from step to step."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

SYNTHETIC = "SYNTHETIC"


@dataclass(frozen=True)
class Snapshot:
    snapshot_id: str
    label: str
    source: str
    observed_at: datetime
    contract: str
    bid: Decimal | None
    ask: Decimal | None
    dealer_gex: Decimal | None
    unusual_flow: Decimal | None

    @property
    def quote_complete(self) -> bool:
        if self.bid is None or self.ask is None:
            return False
        if self.dealer_gex is None or self.unusual_flow is None:
            return False
        return self.bid >= 0 and self.ask > 0 and self.ask >= self.bid


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    family: str
    snapshot_id: str
    contract: str
    structure: str
    max_loss: Decimal | None


@dataclass(frozen=True)
class ArmView:
    arm: str
    accept: bool
    rationale: str


@dataclass(frozen=True)
class Decision:
    proposal_id: str
    accepted: bool
    reasons: tuple[str, ...]
