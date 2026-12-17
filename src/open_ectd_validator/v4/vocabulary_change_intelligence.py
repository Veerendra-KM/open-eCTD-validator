"""Auditable reports for explicitly compared eCTD v4.0 vocabulary releases.

Changes are descriptive observations. Reviewer decisions are recorded separately
and never converted into regulatory interpretations or migration instructions.
"""
from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Mapping

from .controlled_vocabulary import Vocabulary
from .oid_registry import VocabularyComparison, compare_vocabularies


DECISIONS = frozenset({"pending", "accepted", "rejected", "needs_investigation"})


@dataclass(frozen=True, slots=True)
class ReviewDecision:
    change_type: str
    code: str
    decision: str = "pending"
    rationale: str = ""
    evidence_reference: str | None = None
    reviewer: str | None = None

    def __post_init__(self) -> None:
        if self.decision not in DECISIONS:
            raise ValueError(f"Decision must be one of: {', '.join(sorted(DECISIONS))}.")
        if not self.change_type.strip() or not self.code.strip():
            raise ValueError("A review decision requires change_type and code.")
        if self.decision != "pending" and not self.rationale.strip():
            raise ValueError("A non-pending review decision requires a rationale.")


def _source(vocabulary: Vocabulary) -> dict[str, str | None]:
    return {
        "file": vocabulary.source_file,
        "sha256": vocabulary.source_sha256,
        "code_system_oid": vocabulary.code_system_oid,
    }


def build_vocabulary_change_report(
    before: Vocabulary,
    after: Vocabulary,
    *,
    authority: str,
    region: str,
    before_oid: str | None = None,
    after_oid: str | None = None,
    decisions: Iterable[ReviewDecision] = (),
) -> dict:
    """Build a deterministic, provenance-aware report for two releases."""
    if not authority.strip() or not region.strip():
        raise ValueError("Authority and region are required report metadata.")
    effective_before_oid = before_oid if before_oid is not None else before.code_system_oid
    effective_after_oid = after_oid if after_oid is not None else after.code_system_oid
    comparison: VocabularyComparison = compare_vocabularies(
        before, after, before_oid=effective_before_oid, after_oid=effective_after_oid
    )
    decision_map: dict[tuple[str, str], ReviewDecision] = {}
    valid_keys = {(item.change_type, item.code) for item in comparison.changes}
    for decision in decisions:
        key = (decision.change_type, decision.code)
        if key not in valid_keys:
            raise ValueError(
                f"Review decision does not match a detected change: {key[0]}/{key[1]}."
            )
        if key in decision_map:
            raise ValueError(f"Duplicate review decision for {key[0]}/{key[1]}.")
        decision_map[key] = decision

    changes = []
    for item in comparison.changes:
        decision = decision_map.get((item.change_type, item.code))
        changes.append({
            **asdict(item),
            "review": asdict(decision) if decision else asdict(
                ReviewDecision(item.change_type, item.code)
            ),
        })

    return {
        "report_schema": "open-ectd-v4-vocabulary-change-report/1.0",
        "authority": authority,
        "region": region,
        "vocabulary_id": comparison.vocabulary_id,
        "before": {
            "version": before.version,
            "source": _source(before),
            "oid": effective_before_oid,
        },
        "after": {
            "version": after.version,
            "source": _source(after),
            "oid": effective_after_oid,
        },
        "oid_change": {
            "changed": comparison.oid_changed,
            "before": effective_before_oid,
            "after": effective_after_oid,
        },
        "summary": {
            "added": len(comparison.added),
            "removed": len(comparison.removed),
            "label_modified": len(comparison.modified),
            "status_changed": len(comparison.status_changed),
            "total_code_changes": len(comparison.changes),
        },
        "changes": changes,
        "interpretation_boundary": (
            "Descriptive comparison only. No regulatory impact, semantic equivalence, "
            "submission applicability, or migration instruction is inferred."
        ),
    }


def export_change_report_json(report: Mapping, destination: str | Path) -> Path:
    """Write stable UTF-8 JSON with sorted object keys and a trailing newline."""
    path = Path(destination)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def export_change_report_csv(report: Mapping, destination: str | Path) -> Path:
    """Write one row per code change plus a separate OID-change row."""
    path = Path(destination)
    fields = [
        "record_type", "authority", "region", "vocabulary_id",
        "before_version", "after_version", "change_type", "code",
        "before_label", "after_label", "before_status", "after_status",
        "oid_before", "oid_after", "oid_changed", "review_decision",
        "reviewer", "rationale", "evidence_reference",
    ]
    before, after = report["before"], report["after"]
    common = {
        "authority": report["authority"],
        "region": report["region"],
        "vocabulary_id": report["vocabulary_id"],
        "before_version": before["version"],
        "after_version": after["version"],
        "oid_before": report["oid_change"]["before"],
        "oid_after": report["oid_change"]["after"],
        "oid_changed": str(report["oid_change"]["changed"]).lower(),
    }
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for change in report["changes"]:
            review = change["review"]
            writer.writerow({
                **common,
                "record_type": "code_change",
                "change_type": change["change_type"],
                "code": change["code"],
                "before_label": change["before_label"],
                "after_label": change["after_label"],
                "before_status": change["before_status"],
                "after_status": change["after_status"],
                "review_decision": review["decision"],
                "reviewer": review["reviewer"],
                "rationale": review["rationale"],
                "evidence_reference": review["evidence_reference"],
            })
        if report["oid_change"]["changed"]:
            writer.writerow({
                **common,
                "record_type": "oid_change",
                "change_type": "oid_changed",
            })
    return path
