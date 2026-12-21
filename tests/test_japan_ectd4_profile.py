from pathlib import Path

import yaml


def test_japan_profile_tracks_pmda_checklist_implementation_separately():
    path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(path.read_text(encoding="utf-8"))
    checks = profile["package_checks"]
    rule_ids = {item["rule_id"] for item in checks["checks"]}

    assert rule_ids == {
        "JP-eCTD4-002", "JP-eCTD4-003", "JP-eCTD4-004", "JP-eCTD4-005",
        "JP-eCTD4-007", "JP-eCTD4-008", "JP-eCTD4-016", "JP-eCTD4-017",
        "JP-eCTD4-018", "JP-eCTD4-019", "JP-eCTD4-020", "JP-eCTD4-021",
        "JP-eCTD4-022", "JP-eCTD4-023", "JP-eCTD4-024", "JP-eCTD4-025",
        "JP-eCTD4-026", "JP-eCTD4-027", "JP-eCTD4-028", "JP-eCTD4-029",
        "JP-eCTD4-030", "JP-eCTD4-031",
    }
    assert checks["implementation_status"] == "in_progress"
    statuses = {item["rule_id"]: item["status"] for item in checks["checks"]}
    verified = {f"JP-eCTD4-{number:03d}" for number in range(25, 32)}
    pending = {
        "JP-eCTD4-002", "JP-eCTD4-003", "JP-eCTD4-004", "JP-eCTD4-005",
        "JP-eCTD4-007", "JP-eCTD4-008",
        *(f"JP-eCTD4-{number:03d}" for number in range(16, 25)),
    }
    assert all(statuses[rule_id] == "implemented_independent_precheck" for rule_id in verified)
    assert all(statuses[rule_id] == "implemented_pending_ci" for rule_id in pending)
    assert checks["translation_status"] == "provisional_english_reference_japanese_original_prevails"


def test_japan_profile_and_cv_manifest_are_aligned_to_december_2026_release():
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    cv_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_v4_0_cv_manifest.yaml"
    profile = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
    manifest = yaml.safe_load(cv_path.read_text(encoding="utf-8"))["manifest"]

    assert "1.6.0.5 (2026-12-18)" in profile["module_1_version"]
    assert profile["sources"]["pmda_cv"]["version"] == "2026-12"
    assert manifest["package_version"] == "1.6.0.5"



def test_pmda_profile_maps_checklist_rules_to_official_tool_rule_ids():
    path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(path.read_text(encoding="utf-8"))
    checks = {item["rule_id"]: item for item in profile["package_checks"]["checks"]}

    expected = {
        "JP-eCTD4-002": ((11,), ("Error",)),
        "JP-eCTD4-003": ((7, 8), ("Error", "NG")),
        "JP-eCTD4-004": ((6,), ("NG",)),
        "JP-eCTD4-005": ((4,), ("NG",)),
        "JP-eCTD4-007": ((1,), ("NG",)),
        "JP-eCTD4-008": ((2,), ("NG",)),
        "JP-eCTD4-016": ((15, 16), ("NG",)),
        "JP-eCTD4-017": ((14,), ("NG",)),
        "JP-eCTD4-018": ((12,), ("NG",)),
        "JP-eCTD4-019": ((13,), ("NG",)),
        "JP-eCTD4-020": ((19,), ("NG",)),
        "JP-eCTD4-021": ((20,), ("NG",)),
        "JP-eCTD4-022": ((17,), ("NG",)),
        "JP-eCTD4-023": ((18,), ("NG",)),
        "JP-eCTD4-024": ((22,), ("NG",)),
        "JP-eCTD4-025": ((23,), ("NG",)),
        "JP-eCTD4-026": ((21,), ("NG",)),
        "JP-eCTD4-027": ((3,), ("Warning",)),
        "JP-eCTD4-028": ((559,), ("NG",)),
        "JP-eCTD4-029": ((561,), ("Warning",)),
        "JP-eCTD4-030": ((635,), ("NG",)),
        "JP-eCTD4-031": ((560,), ("NG",)),
    }
    actual = {
        key: (
            tuple(value.get("pmda_tool_rule_ids", [value.get("pmda_tool_rule_id")])),
            tuple(value.get("pmda_tool_error_classes", [value.get("pmda_tool_error_class")])),
        )
        for key, value in checks.items()
    }
    assert actual == expected
    assert profile["sources"]["pmda_tool"]["version"] == "1.7.0"
    assert profile["sources"]["pmda_tool_configuration"]["version"] == "2026-11-05"


def test_pmda_profile_registers_package_precheck_entrypoint_without_double_counting():
    path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(path.read_text(encoding="utf-8"))
    wrapper = next(rule for rule in profile["rules"] if rule["rule_id"] == "JP-ECTD4-PKG-PRECHECK")

    assert wrapper["status"] == "implemented_generic"
    assert wrapper["regulatory_criterion"] is False
    assert len(profile["package_checks"]["checks"]) == 22
