"""Deterministic JSON export for FDA eCTD v4.0 sample archive inspections."""
from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .fda_sample_archive import FDAArchiveInspection


FDA_SAMPLE_INVENTORY_SCHEMA = "open-ectd-fda-sample-inventory/1.0"


def export_fda_sample_inventory_json(
    inspection: "FDAArchiveInspection",
    destination: str | Path,
) -> Path:
    """Write an evidence-preserving, deterministic JSON inventory.

    The export contains archive and member fingerprints, parsed message and
    declaration provenance, issues, and explicit interpretation boundaries.
    It never upgrades an unevaluable lifecycle classification.
    """
    if not hasattr(inspection, "to_dict"):
        raise TypeError("inspection must be an FDAArchiveInspection report.")
    payload = {
        "schema": FDA_SAMPLE_INVENTORY_SCHEMA,
        "inventory": inspection.to_dict(),
    }
    path = Path(destination)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path
