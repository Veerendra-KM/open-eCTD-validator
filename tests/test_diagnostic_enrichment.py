from open_ectd_validator.diagnostics import analyze_findings
from open_ectd_validator.diagnostic_enrichment import enrich_finding_record_with_knowledge
from open_ectd_validator.models import Finding


def test_exact_code_enriches_without_overwriting_finding_fields():
    original = {"rule_id": "UNSAFE_ARCHIVE_PATH", "severity": "ERROR", "message": "Unsafe path.", "category": "Archive inspection", "recommendation": "Reject it."}
    enriched = enrich_finding_record_with_knowledge(original)
    assert enriched["diagnostic_knowledge"]["status"] == "matched"
    assert enriched["diagnostic_knowledge"]["code"] == "UNSAFE_ARCHIVE_PATH"
    assert enriched["diagnostic_knowledge"]["knowledge_severity"] == "critical"
    assert enriched["severity"] == "ERROR"
    assert enriched["category"] == "Archive inspection"
    assert enriched["recommendation"] == "Reject it."
    assert "diagnostic_knowledge" not in original


def test_explicit_diagnostic_code_takes_precedence():
    record = {"rule_id": "XML-WF-001", "diagnostic_code": "MESSAGE_PARSE_FAILED", "severity": "ERROR"}
    enriched = enrich_finding_record_with_knowledge(record)
    assert enriched["diagnostic_knowledge"]["code"] == "MESSAGE_PARSE_FAILED"


def test_near_matches_are_not_enriched():
    for code in ("UNSAFE_ARCHIVE", "unsafe_archive_path", "UNSAFE_ARCHIVE_PATH_EXTRA"):
        enriched = enrich_finding_record_with_knowledge({"rule_id": code})
        assert enriched["diagnostic_knowledge"]["status"] == "unmapped"


def test_report_analysis_marks_unmapped_rule_without_changing_it():
    finding = Finding(rule_id="XML-WF-001", severity="ERROR", message="Malformed XML.")
    enriched = analyze_findings([finding])["findings"][0]
    assert enriched["rule_id"] == "XML-WF-001"
    assert enriched["severity"] == "ERROR"
    assert enriched["diagnostic_knowledge"]["status"] == "unmapped"
