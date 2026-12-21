from pathlib import Path

import yaml


def _manifest():
    path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_v4_0_cv_manifest.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))["manifest"]


def test_pmda_manifest_tracks_latest_official_package_and_source_dates():
    manifest = _manifest()
    assert manifest["package_version"] == "1.6.0.5"
    assert manifest["package_published"] == "2026-12-18"
    assert manifest["sources"]["controlled_vocabulary"]["version"] == "2026-12"
    assert manifest["sources"]["oid_listing"]["version"] == "2026-12-18"
    assert manifest["sources"]["checklist"]["version"] == "1.6.0.0"


def test_pmda_cv_manifest_has_all_fourteen_code_sets_and_release_versions():
    manifest = _manifest()
    code_sets = {item["id"]: item for item in manifest["code_sets"]}
    assert len(code_sets) == 14
    expected = {
        "jp-category-event": "5",
        "jp-initial-submission-type": "4",
        "jp-context-of-use": "5",
        "jp-substance-name-type": "4",
        "jp-application": "5",
        "jp-analysis-type": "5",
        "jp-terminology-tabulation": "23",
        "jp-terminology-analysis": "14",
    }
    assert {key: code_sets[key]["version"] for key in expected} == expected
    assert all(code_sets[key]["changed_in_current_release"] for key in expected if key not in {
        "jp-terminology-tabulation", "jp-terminology-analysis"
    })


def test_pmda_oid_values_are_not_fabricated_while_workbook_is_unavailable():
    manifest = _manifest()
    assert len(manifest["oid_release_changes"]) == 6
    assert manifest["binary_verification"]["status"] == "blocked_download"
    assert manifest["binary_verification"]["oid_workbook_sha256"] is None
    assert all("oid" not in item for item in manifest["oid_release_changes"])


def test_pmda_checklist_translation_is_explicitly_provisional():
    manifest = _manifest()
    note = manifest["sources"]["checklist"]["note"]
    assert "provisional" in note
    assert "Japanese original prevails" in note
