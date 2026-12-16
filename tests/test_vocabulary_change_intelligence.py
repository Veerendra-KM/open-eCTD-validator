from __future__ import annotations

import csv
import json

import pytest

from open_ectd_validator.v4.controlled_vocabulary import Vocabulary
from open_ectd_validator.v4.vocabulary_change_intelligence import (
    ReviewDecision,
    build_vocabulary_change_report,
    export_change_report_csv,
    export_change_report_json,
)


def releases():
    before = Vocabulary(
        "example", "1", frozenset({"KEEP", "REMOVE", "LABEL", "STATUS"}),
        labels={"KEEP": "Keep", "REMOVE": "Old", "LABEL": "Before", "STATUS": "State"},
        statuses={"STATUS": "Active"}, source_file="before.gc",
        source_sha256="a" * 64, code_system_oid="1.2.3",
    )
    after = Vocabulary(
        "example", "2", frozenset({"KEEP", "ADD", "LABEL", "STATUS"}),
        labels={"KEEP": "Keep", "ADD": "Added", "LABEL": "After", "STATUS": "State"},
        statuses={"STATUS": "Retired"}, source_file="after.gc",
        source_sha256="b" * 64, code_system_oid="1.2.4",
    )
    return before, after


def test_report_separates_code_and_oid_changes_and_preserves_provenance():
    before, after = releases()
    report = build_vocabulary_change_report(
        before, after, authority="ICH", region="GLOBAL"
    )
    assert report["summary"] == {
        "added": 1, "removed": 1, "label_modified": 1,
        "status_changed": 1, "total_code_changes": 4,
    }
    assert report["oid_change"] == {
        "changed": True, "before": "1.2.3", "after": "1.2.4"
    }
    assert report["before"]["source"]["sha256"] == "a" * 64
    assert [row["change_type"] for row in report["changes"]] == [
        "added", "removed", "modified", "status_changed"
    ]


def test_reviewer_decision_requires_rationale_and_matches_detected_change():
    with pytest.raises(ValueError, match="rationale"):
        ReviewDecision("added", "NEW", "accepted")
    before, after = releases()
    report = build_vocabulary_change_report(
        before, after, authority="ICH", region="GLOBAL",
        decisions=[ReviewDecision(
            "added", "ADD", "needs_investigation",
            rationale="Confirm source release note.",
            evidence_reference="docs/release-notes.pdf#page=2",
            reviewer="Reviewer A",
        )],
    )
    assert report["changes"][0]["review"]["decision"] == "needs_investigation"
    assert report["changes"][0]["review"]["evidence_reference"].endswith("#page=2")


def test_report_rejects_unmatched_or_duplicate_review_decisions():
    before, after = releases()
    with pytest.raises(ValueError, match="does not match"):
        build_vocabulary_change_report(
            before, after, authority="ICH", region="GLOBAL",
            decisions=[ReviewDecision("added", "NOT-THERE")],
        )
    with pytest.raises(ValueError, match="Duplicate review"):
        build_vocabulary_change_report(
            before, after, authority="ICH", region="GLOBAL",
            decisions=[
                ReviewDecision("added", "ADD"),
                ReviewDecision("added", "ADD"),
            ],
        )


def test_json_export_is_stable_and_csv_has_distinct_oid_row(tmp_path):
    before, after = releases()
    report = build_vocabulary_change_report(
        before, after, authority="ICH", region="GLOBAL"
    )
    first = export_change_report_json(report, tmp_path / "one.json").read_bytes()
    second = export_change_report_json(report, tmp_path / "two.json").read_bytes()
    assert first == second
    assert json.loads(first)["vocabulary_id"] == "example"

    path = export_change_report_csv(report, tmp_path / "changes.csv")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5
    assert rows[-1]["record_type"] == "oid_change"
    assert rows[-1]["change_type"] == "oid_changed"


def test_report_requires_authority_and_region():
    before, after = releases()
    with pytest.raises(ValueError, match="Authority and region"):
        build_vocabulary_change_report(
            before, after, authority="", region="GLOBAL"
        )
