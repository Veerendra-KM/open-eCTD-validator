from pathlib import Path

from open_ectd_validator.profile_evidence_audit import audit_profile_traceability, main
from open_ectd_validator.profile_registry import ValidationProfileRegistry


ROOT = Path(__file__).resolve().parents[1]


def test_profile_audit_reports_source_rule_evidence_without_promoting_compliance():
    registry = ValidationProfileRegistry.from_directory(ROOT / "profiles")
    report = audit_profile_traceability(registry.require("FDA-ECTD-4.0"))

    assert report["profile"]["profile_id"] == "FDA-ECTD-4.0"
    assert report["summary"]["total_rules"] > 0
    assert report["summary"]["regulatory_rules"] > 0
    assert report["summary"]["regulatory_completeness_claimed"] is False
    assert report["summary"]["assessment"] == "review_required"
    assert any(item["code"] == "source_artifact_hash_not_pinned" for item in report["issues"])
    assert any(item["code"] == "runtime_handler_evidence_mapping_required" for item in report["issues"])


def test_profile_audit_preserves_unimplemented_rules_as_unimplemented():
    registry = ValidationProfileRegistry.from_directory(ROOT / "profiles")
    report = audit_profile_traceability(registry.require("FDA-ECTD-4.0"))

    rule = next(item for item in report["rules"] if item["rule_id"] == "FDA-ECTD4-M1-001")
    assert rule["status"] == "not_implemented"
    assert rule["regulatory_criterion"] is True


def test_profile_audit_cli_writes_json_for_one_profile(tmp_path):
    destination = tmp_path / "audit.json"
    result = main([
        "--profiles", str(ROOT / "profiles"),
        "--profile", "FDA-ECTD-4.0",
        "--output", str(destination),
    ])

    assert result == 0
    text = destination.read_text(encoding="utf-8")
    assert '"FDA-ECTD-4.0"' in text
    assert '"regulatory_completeness_claimed": false' in text
