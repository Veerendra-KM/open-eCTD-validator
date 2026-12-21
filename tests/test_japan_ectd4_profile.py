from pathlib import Path

import yaml


def test_japan_profile_tracks_pmda_checklist_implementation_separately():
    path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(path.read_text(encoding="utf-8"))
    checks = profile["package_checks"]
    implemented = {item["rule_id"] for item in checks["checks"]}

    assert implemented == {
        "JP-eCTD4-025", "JP-eCTD4-026", "JP-eCTD4-027",
        "JP-eCTD4-028", "JP-eCTD4-029", "JP-eCTD4-030",
    }
    assert checks["implementation_status"] == "implemented_pending_ci"
    assert "JP-eCTD4-031" in checks["not_implemented"]
    assert checks["translation_status"] == "provisional_english_reference_japanese_original_prevails"


def test_japan_profile_and_cv_manifest_are_aligned_to_december_2026_release():
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    cv_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_v4_0_cv_manifest.yaml"
    profile = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
    manifest = yaml.safe_load(cv_path.read_text(encoding="utf-8"))["manifest"]

    assert "1.6.0.5 (2026-12-18)" in profile["module_1_version"]
    assert profile["sources"]["pmda_cv"]["version"] == "2026-12"
    assert manifest["package_version"] == "1.6.0.5"
