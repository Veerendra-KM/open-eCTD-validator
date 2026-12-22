from pathlib import Path

import pytest

from open_ectd_validator.profile_registry import ValidationProfileRegistry
from open_ectd_validator.profiles import load_profile


ROOT = Path(__file__).resolve().parents[1]
PROFILE_DIR = ROOT / "profiles"


def test_registry_discovers_versioned_profiles_but_not_package_manifests():
    registry = ValidationProfileRegistry.from_directory(PROFILE_DIR)

    assert len(registry.all_profiles()) == 8
    assert registry.get("FDA-ECTD-3.2.2") is not None
    assert registry.get("FDA-ECTD-4.0") is not None
    assert registry.get("JP-ECTD-4.0") is not None
    assert registry.get("EU-ECTD-4.0") is not None
    assert registry.get("AU-ECTD-4.0") is not None
    assert registry.get("HC-ECTD-4.0") is None
    assert registry.source_path("JP-ECTD-4.0") == "japan_ectd_4_0.yaml"
    assert registry.source_path("FDA-ECTD-4.0") == "fda_ectd_4_0.yaml"


def test_registry_resolution_is_exact_and_does_not_guess():
    registry = ValidationProfileRegistry.from_directory(PROFILE_DIR)

    assert registry.get("FDA-ECTD-4.0").ectd_version == "4.0"
    assert registry.get("fda") is None
    assert registry.get("FDA-ECTD-4") is None
    with pytest.raises(KeyError, match="Unknown validation profile"):
        registry.require("FDA")


def test_registry_matching_preserves_multiple_profiles_for_same_authority_version():
    registry = ValidationProfileRegistry.from_directory(PROFILE_DIR)

    matches = registry.matching(
        authority="Australian Therapeutic Goods Administration",
        ectd_version="4.0",
    )

    assert [item.profile_id for item in matches] == ["AU-ECTD-4.0"]


def test_coverage_summary_separates_regulatory_rules_from_generic_checks():
    registry = ValidationProfileRegistry.from_directory(PROFILE_DIR)

    summary = registry.coverage_summary("FDA-ECTD-3.2.2")

    assert summary.profile_id == "FDA-ECTD-3.2.2"
    assert summary.total_rule_count == summary.regulatory_rule_count + summary.generic_rule_count
    assert summary.generic_rule_count > 0
    assert summary.regulatory_rule_status_counts["not_implemented"] > 0
    assert summary.all_rule_status_counts.get("implemented_generic", 0) <= summary.generic_rule_count
    assert "implemented_generic" not in summary.regulatory_rule_status_counts


def test_pmda_profile_exposes_scoped_cv_precheck_without_claiming_full_coverage():
    registry = ValidationProfileRegistry.from_directory(PROFILE_DIR)

    summary = registry.coverage_summary("JP-ECTD-4.0")

    assert summary.regulatory_rule_status_counts["not_implemented"] >= 1
    assert summary.regulatory_rule_status_counts.get("implemented_independent_precheck", 0) == 10
    assert summary.regulatory_rule_status_counts["partial_infrastructure"] == 1


def test_registry_rejects_duplicate_profile_ids():
    first = load_profile(PROFILE_DIR / "fda_ectd_4_0.yaml")
    with pytest.raises(ValueError, match="Duplicate validation profile ID"):
        ValidationProfileRegistry((first, first))



def test_registry_executes_only_the_exact_profile_and_preserves_unimplemented_states(tmp_path):
    registry = ValidationProfileRegistry.from_directory(PROFILE_DIR)

    result = registry.execute(
        "FDA-ECTD-4.0",
        tmp_path,
        handlers={"US-eCTD4-501": lambda _context: []},
    )

    executions = {item.rule_id: item for item in result.executions}
    assert result.profile_id == "FDA-ECTD-4.0"
    assert executions["US-eCTD4-501"].status == "executed"
    assert executions["US-eCTD4-502"].status == "skipped_no_handler"
    assert executions["FDA-ECTD4-VAL-001"].status == "skipped_not_implemented"
    assert executions["FDA-ECTD4-M1-001"].status == "skipped_not_implemented"


def test_registry_execution_rejects_unknown_profile_id(tmp_path):
    registry = ValidationProfileRegistry.from_directory(PROFILE_DIR)

    with pytest.raises(KeyError, match="Unknown validation profile"):
        registry.execute("FDA-ECTD-5.0", tmp_path)



def test_desktop_profile_selector_uses_exact_registry_ids():
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from open_ectd_validator.app import MainWindow

    application = QApplication.instance() or QApplication([])
    window = MainWindow()
    selected_ids = [
        window.profile_selector.itemData(index)
        for index in range(window.profile_selector.count())
    ]

    assert selected_ids[0] is None
    assert set(selected_ids[1:]) == {
        "FDA-ECTD-3.2.2",
        "FDA-ECTD-4.0",
        "EU-ECTD-3.2.2",
        "EU-ECTD-4.0",
        "AU-ECTD-3.2.2",
        "AU-ECTD-4.0",
        "HC-ECTD-3.2.2",
        "JP-ECTD-4.0",
    }
    assert [window.jp_ectd_type_selector.itemData(index) for index in range(window.jp_ectd_type_selector.count())] == [None, "a", "b", "c"]
    assert window.profile_selector.itemText(1).startswith("AU-ECTD-3.2.2 |") or (
        window.profile_selector.itemText(1).startswith("AU-ECTD-4.0 |")
    )
    window.close()
    application.processEvents()
