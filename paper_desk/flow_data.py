"""Read a local synthetic stand-in for Flow Data.

Flow Data, in this demo, is a third-party dealer-GEX / unusual-flow API.
Demo mode does not open a socket. It only reads a file labeled synthetic.
"""

from __future__ import annotations

import json
from pathlib import Path


class FlowDataError(ValueError):
    """The demo file is missing, remote, or not labeled synthetic."""


def load_synthetic_file(path: str | Path) -> dict:
    raw = path if isinstance(path, str) else str(path)
    if "://" in raw:
        raise FlowDataError("demo mode reads a local synthetic file only")
    source = Path(path)
    if not source.is_file():
        raise FlowDataError("synthetic file was not found")
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise FlowDataError("synthetic file is not valid json") from exc
    if not isinstance(data, dict):
        raise FlowDataError("synthetic file must be an object")
    if data.get("dataset") != "synthetic":
        raise FlowDataError("demo mode requires a file labeled synthetic")
    snapshots = data.get("snapshots")
    if not isinstance(snapshots, list):
        raise FlowDataError("synthetic file is missing a snapshots list")
    return data
