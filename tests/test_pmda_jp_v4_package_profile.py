from pathlib import Path

import yaml


def test_pmda_profile_registers_twenty_two_source_backed_package_checks():
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
    checks = profile["package_checks"]
    ids = {item["rule_id"] for item in checks["checks"]}

    expected = {
        "JP-eCTD4-002", "JP-eCTD4-003", "JP-eCTD4-004", "JP-eCTD4-005",
        "JP-eCTD4-007", "JP-eCTD4-008",
        *{f"JP-eCTD4-{number:03d}" for number in range(16, 32)},
    }
    assert ids == expected
    assert len(checks["checks"]) == 22
    assert checks["implementation_status"] == "implemented_independent_precheck"
    assert checks["source_version"] == "JP Check Items List v1.6.0.0"


def test_pmda_package_precheck_wrapper_is_not_double_counted_as_a_criterion():
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
    wrapper = next(
        item for item in profile["rules"]
        if item["rule_id"] == "JP-ECTD4-PKG-PRECHECK"
    )

    assert wrapper["status"] == "implemented_generic"
    assert wrapper["regulatory_criterion"] is False
