from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
import pytest

from open_ectd_validator.v4.pmda_oid_importer import import_pmda_oid_workbook


def _workbook(path: Path, *, duplicate: bool = False, numeric_oid: bool = False) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "OID List"
    sheet.append(["Vocabulary ID", "Version", "OID"])
    sheet.append(["jp-category-event", "5", 1.2 if numeric_oid else "1.2.392.200000.2.2.10"])
    sheet.append(["jp-analysis-type", "5", "1.2.392.200000.2.2.11"])
    if duplicate:
        sheet.append(["jp-category-event", "5", "1.2.392.200000.2.2.12"])
    workbook.save(path)
    workbook.close()
    return path


def _import(path: Path):
    return import_pmda_oid_workbook(
        path,
        worksheet_name="OID List",
        header_row=1,
        column_map={
            "vocabulary_id": "Vocabulary ID",
            "version": "Version",
            "oid": "OID",
        },
        expected_vocabulary_ids={"jp-category-event", "jp-analysis-type"},
    )


def test_imports_pmda_oid_workbook_with_explicit_column_mapping(tmp_path: Path):
    source = _workbook(tmp_path / "oid.xlsx")

    imported = _import(source)

    assert imported.rows_imported == 2
    assert imported.source_name == "oid.xlsx"
    assert imported.source_version == "2026-12-18"
    assert len(imported.source_sha256) == 64
    registration = imported.registry.get(
        "PMDA", "JP", "jp-category-event", "5"
    )
    assert registration is not None
    assert registration.oid == "1.2.392.200000.2.2.10"
    assert registration.source_sha256 == imported.source_sha256


def test_rejects_missing_worksheet_or_mapped_header(tmp_path: Path):
    source = _workbook(tmp_path / "oid.xlsx")

    with pytest.raises(ValueError, match="Worksheet 'Missing' was not found"):
        import_pmda_oid_workbook(
            source,
            worksheet_name="Missing",
            header_row=1,
            column_map={"vocabulary_id": "Vocabulary ID", "version": "Version", "oid": "OID"},
        )
    with pytest.raises(ValueError, match="Mapped column 'OID Number'"):
        import_pmda_oid_workbook(
            source,
            worksheet_name="OID List",
            header_row=1,
            column_map={"vocabulary_id": "Vocabulary ID", "version": "Version", "oid": "OID Number"},
        )


def test_rejects_numeric_oid_cells_to_avoid_precision_loss(tmp_path: Path):
    source = _workbook(tmp_path / "numeric-oid.xlsx", numeric_oid=True)

    with pytest.raises(ValueError, match="OID must be stored as text"):
        _import(source)


def test_rejects_duplicate_oid_registrations(tmp_path: Path):
    source = _workbook(tmp_path / "duplicate.xlsx", duplicate=True)

    with pytest.raises(ValueError, match="Duplicate OID registration"):
        import_pmda_oid_workbook(
            source,
            worksheet_name="OID List",
            header_row=1,
            column_map={"vocabulary_id": "Vocabulary ID", "version": "Version", "oid": "OID"},
        )


def test_rejects_expected_vocabulary_inventory_mismatch(tmp_path: Path):
    source = _workbook(tmp_path / "oid.xlsx")

    with pytest.raises(ValueError, match="vocabulary inventory mismatch"):
        import_pmda_oid_workbook(
            source,
            worksheet_name="OID List",
            header_row=1,
            column_map={"vocabulary_id": "Vocabulary ID", "version": "Version", "oid": "OID"},
            expected_vocabulary_ids={"jp-category-event", "jp-context-of-use"},
        )
