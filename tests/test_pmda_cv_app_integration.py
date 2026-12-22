from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from open_ectd_validator import app as app_module


def _app():
    return QApplication.instance() or QApplication([])


def _stub_report(monkeypatch):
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


def test_main_window_passes_pmda_packages_date_and_mode_to_validation(monkeypatch, tmp_path: Path):
    _app()
    window = app_module.MainWindow()
    try:
        jp_package = tmp_path / "pmda-v1.6.0.5.zip"
        ich_package = tmp_path / "ich-cv-v1.0.3.zip"
        jp_package.write_bytes(b"selection-test")
        ich_package.write_bytes(b"selection-test")
        selected = iter([
            (str(jp_package), "ZIP packages (*.zip)"),
            (str(ich_package), "ZIP packages (*.zip)"),
        ])
        monkeypatch.setattr(
            QFileDialog, "getOpenFileName",
            lambda *args, **kwargs: next(selected),
        )

        window.choose_jp_cv_package()
        window.choose_ich_cv_package()
        assert window.selected_jp_cv_package == jp_package
        assert window.selected_ich_cv_package == ich_package
        assert str(jp_package) in window.jp_cv_label.text()
        assert str(ich_package) in window.ich_cv_label.text()

        submission = tmp_path / "submission"
        submission.mkdir()
        window.selected_folder = submission
        window.jp_application_date_input.setText("2026-12-22")
        window.jp_validation_mode_selector.setCurrentIndex(1)
        profile_index = next(
            index for index in range(window.profile_selector.count())
            if window.profile_selector.itemData(index) == "JP-ECTD-4.0"
        )
        window.profile_selector.setCurrentIndex(profile_index)
        captured = {}

        def fake_validate_submission(*args, **kwargs):
            captured.update(kwargs)
            kwargs["execution_log"].append({
                "rule_id": "JP-ECTD4-CV-PRECHECK",
                "status": "executed",
                "finding_count": 0,
            })
            return []

        monkeypatch.setattr(app_module, "validate_submission", fake_validate_submission)
        _stub_report(monkeypatch)

        window.run_validation()

        assert captured["jp_cv_package_path"] == jp_package
        assert captured["ich_cv_package_path"] == ich_package
        assert captured["jp_application_date"] == "2026-12-22"
        assert captured["jp_validation_mode"] == "latest"
        assert window.last_report["profile_execution"]["summary"]["executed"] == 1
    finally:
        window.close()


def test_main_window_rejects_invalid_pmda_application_date(monkeypatch, tmp_path: Path):
    _app()
    window = app_module.MainWindow()
    try:
        submission = tmp_path / "submission"
        submission.mkdir()
        window.selected_folder = submission
        window.jp_application_date_input.setText("22-12-2026")
        called = {"value": False}
        monkeypatch.setattr(
            app_module, "validate_submission",
            lambda *args, **kwargs: called.update(value=True) or [],
        )
        monkeypatch.setattr(
            QMessageBox, "warning",
            lambda *args, **kwargs: QMessageBox.StandardButton.Ok,
        )

        window.run_validation()

        assert called["value"] is False
    finally:
        window.close()
