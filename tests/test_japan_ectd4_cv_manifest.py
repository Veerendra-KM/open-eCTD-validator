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



def test_pmda_validation_tool_configuration_is_tracked_separately_from_package_cv():
    manifest = _manifest()
    currency = manifest["tool_configuration_currency"]
    assert currency["latest_cv_release"] == "2026-12"
    assert currency["latest_tool_configuration_release"] == "2026-11-05"
    assert currency["latest_cv_release_in_tool_configuration"] == "2026-11"
    assert currency["status"] == "requires_update_confirmation"
    assert manifest["sources"]["validation_tool"]["version"] == "1.7.0"
    assert manifest["sources"]["validation_tool_manual"]["version"] == "1.7.0"



def test_pmda_cv_release_asset_is_recorded_as_genericode_archive():
    manifest = _manifest()
    cv_source = manifest["sources"]["controlled_vocabulary"]
    assert cv_source["genericode_archive_url"].endswith("000283878.zip")
    assert cv_source["workbook"] == "JP_eCTDv4_CV_2026_12.xlsx"
    assert cv_source["workbook_in_package_archive"] is True
    assert manifest["binary_verification"]["cv_workbook_sha256"] is None
    assert manifest["binary_verification"]["genericode_archive_sha256"] is None



def test_pmda_oid_workbook_is_recorded_as_package_member_and_standalone_asset():
    manifest = _manifest()
    oid_source = manifest["sources"]["oid_listing"]
    assert oid_source["workbook"] == "JP_OID_Listing_261218.xlsx"
    assert oid_source["workbook_in_package_archive"] is True
    assert oid_source["workbook_url"].endswith("000283875.xlsx")
