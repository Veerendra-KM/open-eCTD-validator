from __future__ import annotations

from open_ectd_validator.v4.package_validation import V4PackageFinding


def test_v4_package_finding_exposes_serializable_unmapped_issue_record():
    finding = V4PackageFinding(
        rule_id="eCTD4-063",
        severity="error",
        category="Business Rule",
        message="Package placement is invalid.",
        path="1/submissionunit.xml",
    )

    record = finding.issue_record

    assert record["rule_id"] == "eCTD4-063"
    assert record["severity"] == "error"
    assert record["category"] == "Business Rule"
    assert record["message"] == "Package placement is invalid."
    assert record["path"] == "1/submissionunit.xml"
    assert record["diagnostic_knowledge"]["status"] == "unmapped"


def test_v4_package_issue_record_does_not_mutate_finding_severity():
    finding = V4PackageFinding(
        rule_id="JP-eCTD4-027",
        severity="warning",
        category="PMDA JP Package",
        message="Unsupported document format.",
    )

    record = finding.issue_record

    assert record["severity"] == "warning"
    assert finding.severity == "warning"
    assert record["diagnostic_knowledge"]["status"] == "unmapped"
