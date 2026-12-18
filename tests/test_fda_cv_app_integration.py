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


def test_official_fda_cv_runs_through_desktop_and_exports_execution_evidence(tmp_path: Path):
    import csv
    import json

    from open_ectd_validator.report import (
        write_csv_report, write_html_report, write_json_report,
    )
    from open_ectd_validator.v4.fda_cv_validation import (
        FDA_SUBMISSION_TYPE_OID,
        FDA_SUBMISSION_UNIT_TYPE_OID,
        load_fda_cv_applicability,
    )

    _app()
    repository_root = Path(__file__).resolve().parents[1]
    package = repository_root / "docs" / "usfda_cv_package_v1_2.zip"
    assert package.is_file(), "The checked-in official FDA CV v1.2 package is required."
    cv = load_fda_cv_applicability(package)
    assert cv.package_version == "1.2"

    unit_codes = {
        "Original": "us_submission_unit_type_1",
        "Presubmission": "us_submission_unit_type_2",
        "Application": "us_submission_unit_type_3",
        "Amendment": "us_submission_unit_type_4",
        "Resubmission": "us_submission_unit_type_5",
        "Report": "us_submission_unit_type_6",
        "Correspondence": "us_submission_unit_type_7",
    }
    submission_code = "us_submission_type_5"
    allowed_units = cv.allowed_units_by_submission_type[submission_code]
    invalid_label = next(label for label in unit_codes if label not in allowed_units)

    submission = tmp_path / "submission"
    sequence = submission / "0000"
    sequence.mkdir(parents=True)
    (sequence / "submissionunit.xml").write_text(
        f"""<PORP_IN000001UV xmlns="urn:hl7-org:v3">
          <controlActProcess><subject><submissionUnit>
            <code code="{unit_codes[invalid_label]}" codeSystem="{FDA_SUBMISSION_UNIT_TYPE_OID}"/>
            <componentOf1><submission>
              <code code="{submission_code}" codeSystem="{FDA_SUBMISSION_TYPE_OID}"/>
            </submission></componentOf1>
          </submissionUnit></subject></controlActProcess>
        </PORP_IN000001UV>""",
        encoding="utf-8",
    )

    window = app_module.MainWindow()
    try:
        profile_index = next(
            index for index in range(window.profile_selector.count())
            if window.profile_selector.itemData(index) == "FDA-ECTD-4.0"
        )
        window.profile_selector.setCurrentIndex(profile_index)
        window.selected_folder = submission
        window.selected_fda_cv_package = package
        window.run_validation()

        assert window.last_report is not None
        execution = next(
            item for item in window.last_report["profile_execution"]["rules"]
            if item["rule_id"] == "US-eCTD4-502"
        )
        assert execution["status"] == "executed"
        assert execution["finding_count"] == 1
        assert any(
            item["rule_id"] == "US-eCTD4-502"
            for item in window.last_report["findings"]
        )
        assert "US-eCTD4-502 | executed" in window.results.toPlainText()

        json_path = write_json_report(window.last_report, tmp_path / "official-fda.json")
        html_path = write_html_report(window.last_report, tmp_path / "official-fda.html")
        csv_path = write_csv_report(window.last_report, tmp_path / "official-fda.csv")

        parsed = json.loads(json_path.read_text(encoding="utf-8"))
        assert parsed["profile_execution"]["profile_id"] == "FDA-ECTD-4.0"
        assert any(
            item["rule_id"] == "US-eCTD4-502"
            for item in parsed["findings"]
        )
        assert "US-eCTD4-502" in html_path.read_text(encoding="utf-8")
        with csv_path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert any(
            row["record_type"] == "profile_execution"
            and row["profile_rule_id"] == "US-eCTD4-502"
            and row["execution_status"] == "executed"
            for row in rows
        )
        assert any(
            row["record_type"] == "finding" and row["rule_id"] == "US-eCTD4-502"
            for row in rows
        )
    finally:
        window.close()
