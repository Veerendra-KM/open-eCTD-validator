"""Explicit-column importer for PMDA's domestic OID workbook."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Iterable

from .oid_registry import OIDRegistration, OIDRegistry


@dataclass(frozen=True, slots=True)
class PMDAOIDWorkbookImport:
    registry: OIDRegistry
    source_name: str
    source_version: str
    source_sha256: str
    rows_imported: int


def import_pmda_oid_workbook(
    source_file: str | Path,
    *,
    worksheet_name: str,
    header_row: int,
    column_map: Mapping[str, str],
    source_version: str = "2026-12-18",
    authority: str = "PMDA",
    region: str = "JP",
    expected_vocabulary_ids: Iterable[str] | None = None,
) -> PMDAOIDWorkbookImport:
    """Import a PMDA OID workbook using caller-supplied worksheet/column names.

    No worksheet or column layout is inferred. The caller must inspect the
    official workbook and provide exact header labels before import.
    """
    from openpyxl import load_workbook

    path = Path(source_file).resolve()
    if not path.is_file() or path.suffix.lower() not in {".xlsx", ".xlsm"}:
        raise ValueError("Select a local PMDA OID .xlsx workbook.")
    if not worksheet_name.strip() or header_row < 1:
        raise ValueError("An exact worksheet name and positive header row are required.")
    required = {"vocabulary_id", "version", "oid"}
    if not required.issubset(column_map):
        raise ValueError("column_map must explicitly map vocabulary_id, version and oid.")
    if any(not str(column_map[key]).strip() for key in required):
        raise ValueError("OID workbook column labels must be non-empty.")

    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError(f"Could not open PMDA OID workbook: {type(exc).__name__}.") from exc
    try:
        if worksheet_name not in workbook.sheetnames:
            raise ValueError(f"Worksheet '{worksheet_name}' was not found in the PMDA OID workbook.")
        worksheet = workbook[worksheet_name]
        headers = [
            str(value).strip() if value is not None else ""
            for value in next(
                worksheet.iter_rows(
                    min_row=header_row, max_row=header_row, values_only=True
                ),
                (),
            )
        ]
        positions: dict[str, int] = {}
        for logical_name, header_name in column_map.items():
            if header_name not in headers:
                raise ValueError(
                    f"Mapped column '{header_name}' for '{logical_name}' was not found."
                )
            positions[logical_name] = headers.index(header_name)

        registrations: list[OIDRegistration] = []
        for row_number, row in enumerate(
            worksheet.iter_rows(min_row=header_row + 1, values_only=True),
            start=header_row + 1,
        ):
            values = {
                logical_name: (
                    str(row[index]).strip()
                    if index < len(row) and row[index] is not None
                    else ""
                )
                for logical_name, index in positions.items()
            }
            if not any(values.values()):
                continue
            missing = [key for key in required if not values.get(key)]
            if missing:
                raise ValueError(
                    f"OID workbook row {row_number} is incomplete: {', '.join(sorted(missing))}."
                )
            registrations.append(OIDRegistration(
                authority=values.get("authority") or authority,
                region=values.get("region") or region,
                vocabulary_id=values["vocabulary_id"],
                version=values["version"],
                oid=values["oid"],
                source_name=path.name,
                source_version=source_version,
                source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            ))
    finally:
        workbook.close()

    if not registrations:
        raise ValueError("No OID registrations were found in the selected worksheet.")
    expected = set(expected_vocabulary_ids or ())
    actual = {item.vocabulary_id for item in registrations}
    if expected and actual != expected:
        missing = sorted(expected - actual)
        unexpected = sorted(actual - expected)
        raise ValueError(
            f"PMDA OID vocabulary inventory mismatch; missing={missing}, unexpected={unexpected}."
        )
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return PMDAOIDWorkbookImport(
        registry=OIDRegistry(registrations),
        source_name=path.name,
        source_version=source_version,
        source_sha256=digest,
        rows_imported=len(registrations),
    )
