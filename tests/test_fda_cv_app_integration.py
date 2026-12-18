from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

from PySide6.QtWidgets import QApplication, QFileDialog

from open_ectd_validator import app as app_module


def _app():
    return QApplication.instance() or QApplication([])


def test_main_window_passes_selected_fda_cv_zip_to_validation(monkeypatch, tmp_path: Path):
    _app()
    window = app_module.MainWindow()
    package = tmp_path / "usfda_cv_package_v1_2.zip"
    package.write_bytes(b"test-selection-only")
    submission = tmp_path / "submission"
    submission.mkdir()

    monkeypatch.setattr(
        QFileDialog, "getOpenFileName",
        lambda *args, **kwargs: (str(package), "ZIP packages (*.zip)"),
    )
    window.choose_fda_cv_package()
    assert window.selected_fda_cv_package == package
    assert str(package) in window.fda_cv_label.text()

    profile_index = next(
        index for index in range(window.profile_selector.count())
        if window.profile_selector.itemData(index)
        and window.profile_selector.itemData(index) == "FDA-ECTD-4.0"
    )
    window.profile_selector.setCurrentIndex(profile_index)
    window.selected_folder = submission

    captured = {}

    def fake_validate_submission(*args, **kwargs):
        captured.update(kwargs)
        kwargs["execution_log"].append({
            "rule_id": "US-eCTD4-502",
            "status": "executed",
            "message": "test execution",
        })
        return []

    monkeypatch.setattr(app_module, "validate_submission", fake_validate_submission)
    monkeypatch.setattr(
        app_module, "build_report",
        lambda findings, root: {
            "summary": {"total_findings": 0, "errors": 0, "warnings": 0, "information": 0},
            "findings": [],
        },
    )
    monkeypatch.setattr(app_module, "load_resolutions", lambda path: {"resolutions": {}})
    monkeypatch.setattr(app_module, "attach_resolutions", lambda findings, store: findings)
    monkeypatch.setattr(app_module, "save_report_snapshot", lambda root, report: None)

    window.run_validation()

    assert Path(captured["profile_path"]) == window.profile_directory / window.profile_registry.source_path(window.profile_selector.currentData())
    assert captured["fda_cv_package_path"] == package
    assert window.last_report["profile_execution"]["summary"]["executed"] == 1
    window.close()
