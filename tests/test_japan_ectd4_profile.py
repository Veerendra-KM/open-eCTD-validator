from pathlib import Path

import yaml


def test_japan_profile_tracks_pmda_checklist_implementation_separately():
    path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(path.read_text(encoding="utf-8"))
    checks = profile["package_checks"]
    implemented = {item["rule_id"] for item in checks["checks"]}

    assert implemented == {
        "JP-eCTD4-025", "JP-eCTD4-026", "JP-eCTD4-027",
        "JP-eCTD4-028", "JP-eCTD4-029", "JP-eCTD4-030", "JP-eCTD4-031",
    }
    assert checks["implementation_status"] == "implemented_independent_precheck"
    assert all(item["status"] == "implemented_independent_precheck" for item in checks["checks"])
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
        "JP-eCTD4-025": (23, "NG"),
        "JP-eCTD4-026": (21, "NG"),
        "JP-eCTD4-027": (3, "Warning"),
        "JP-eCTD4-028": (559, "NG"),
        "JP-eCTD4-029": (561, "Warning"),
        "JP-eCTD4-030": (635, "NG"),
        "JP-eCTD4-031": (560, "NG"),
    }
    assert {
        key: (value["pmda_tool_rule_id"], value["pmda_tool_error_class"])
        for key, value in checks.items()
    } == expected
    assert profile["sources"]["pmda_tool"]["version"] == "1.7.0"
    assert profile["sources"]["pmda_tool_configuration"]["version"] == "2026-11-05"



def test_pmda_profile_registers_package_precheck_entrypoint_without_double_counting():
    path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(path.read_text(encoding="utf-8"))
    wrapper = next(rule for rule in profile["rules"] if rule["rule_id"] == "JP-ECTD4-PKG-PRECHECK")

    assert wrapper["status"] == "implemented_generic"
    assert wrapper["regulatory_criterion"] is False
    assert len(profile["package_checks"]["checks"]) == 7
