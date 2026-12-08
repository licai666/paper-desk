"""The paper book. New lines are added; earlier lines are not changed."""

from __future__ import annotations


class Ledger:
    def __init__(self) -> None:
        self._events: list[dict] = []

    def append(self, kind: str, payload: dict) -> dict:
        event = {"kind": kind, "payload": dict(payload)}
        self._events.append(event)
        return event

    @property
    def events(self) -> tuple[dict, ...]:
        return tuple(self._events)

    def of(self, kind: str) -> tuple[dict, ...]:
        return tuple(event for event in self._events if event["kind"] == kind)
