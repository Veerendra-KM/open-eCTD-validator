from open_ectd_validator.diagnostic_coverage import build_diagnostic_coverage


def test_diagnostic_coverage_counts_exact_matches_and_unmapped_records():
    findings = [
        {"diagnostic_knowledge": {
            "status": "matched", "code": "UNSAFE_ARCHIVE_PATH",
            "title": "Unsafe archive path", "knowledge_severity": "critical",
            "authorities": ["FDA"], "ectd_versions": ["4.0"],
        }},
        {"diagnostic_knowledge": {
            "status": "matched", "code": "UNSAFE_ARCHIVE_PATH",
            "title": "Unsafe archive path", "knowledge_severity": "critical",
            "authorities": ["FDA"], "ectd_versions": ["4.0"],
        }},
        {"diagnostic_knowledge": {
            "status": "unmapped", "requested_code": "US-eCTD4-532",
        }},
    ]

    result = build_diagnostic_coverage(findings)

    assert result["total_findings"] == 3
    assert result["matched_findings"] == 2
    assert result["unmapped_findings"] == 1
    assert result["match_rate_percent"] == 66.7
    assert result["by_code"] == [
        {
            "code": "UNSAFE_ARCHIVE_PATH", "count": 2,
            "title": "Unsafe archive path", "knowledge_severity": "critical",
            "authorities": ["FDA"], "ectd_versions": ["4.0"],
        },
        {"code": "US-eCTD4-532", "count": 1},
    ]
    assert result["by_authority"] == [{"authority": "FDA", "count": 2}]
    assert result["by_ectd_version"] == [{"ectd_version": "4.0", "count": 2}]


def test_empty_diagnostic_coverage_has_no_division_by_zero():
    result = build_diagnostic_coverage([])
    assert result["total_findings"] == 0
    assert result["matched_findings"] == 0
    assert result["unmapped_findings"] == 0
    assert result["match_rate_percent"] is None
