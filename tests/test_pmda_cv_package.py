from __future__ import annotations

from pathlib import Path
import zipfile

import pytest

from open_ectd_validator.v4.pmda_cv_package import (
    EXPECTED_PMDA_CODE_SETS,
    load_pmda_cv_genericode_archive,
)


GENERICODE_NS = "http://docs.oasis-open.org/codelist/ns/genericode/1.0/"


def _genericode(short_name: str, version: str, oid: str) -> str:
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<CodeList xmlns="{GENERICODE_NS}">
  <Identification>
    <ShortName>{short_name}</ShortName>
    <Version>{version}</Version>
    <CanonicalVersionUri>{oid}</CanonicalVersionUri>
  </Identification>
  <ColumnSet>
    <Column Id="code"><ShortName>Code</ShortName></Column>
    <Column Id="description"><ShortName>Description</ShortName></Column>
    <Column Id="status"><ShortName>Status</ShortName></Column>
  </ColumnSet>
  <SimpleCodeList><Row>
    <Value ColumnRef="code"><SimpleValue>JP-TEST</SimpleValue></Value>
    <Value ColumnRef="description"><SimpleValue>Test value</SimpleValue></Value>
    <Value ColumnRef="status"><SimpleValue>Active</SimpleValue></Value>
  </Row></SimpleCodeList>
</CodeList>'''


def _archive(path: Path, *, omit: str | None = None, wrong_version: str | None = None) -> Path:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for index, (vocabulary_id, (short_name, version)) in enumerate(
            EXPECTED_PMDA_CODE_SETS.items(), start=1
        ):
            if vocabulary_id == omit:
                continue
            if vocabulary_id == wrong_version:
                version = "999"
            archive.writestr(
                f"code-lists/{vocabulary_id}.gc",
                _genericode(short_name, version, f"1.2.392.200000.2.2.{index}"),
            )
    return path


def test_loads_all_fourteen_pmda_genericode_code_sets_and_oid_provenance(tmp_path: Path):
    source = _archive(tmp_path / "jp-cv.zip")

    package = load_pmda_cv_genericode_archive(source)

    assert len(package.vocabularies) == 14
    assert len(package.source_files) == 14
    context = package.registry.get("jp-context-of-use", "5")
    assert context is not None
    assert context.codes == frozenset({"JP-TEST"})
    assert context.statuses == {"JP-TEST": "Active"}
    assert context.source_sha256 and len(context.source_sha256) == 64
    assert len(package.oid_registry.registrations()) == 14
    assert package.archive_sha256 and len(package.archive_sha256) == 64


def test_rejects_missing_pmda_code_set(tmp_path: Path):
    source = _archive(tmp_path / "missing.zip", omit="jp-analysis-type")

    with pytest.raises(ValueError, match="must contain 14 Genericode code lists"):
        load_pmda_cv_genericode_archive(source)


def test_rejects_code_set_version_that_disagrees_with_pmda_index(tmp_path: Path):
    source = _archive(tmp_path / "wrong-version.zip", wrong_version="jp-application")

    with pytest.raises(ValueError, match="version mismatch"):
        load_pmda_cv_genericode_archive(source)


def test_rejects_unsafe_archive_member_paths(tmp_path: Path):
    source = _archive(tmp_path / "unsafe.zip")
    with zipfile.ZipFile(source, "a") as archive:
        archive.writestr("../outside.gc", _genericode("JP Submission Unit", "3", "1.2.3"))

    with pytest.raises(ValueError, match="Unsafe path"):
        load_pmda_cv_genericode_archive(source)


def test_rejects_non_zip_and_corrupt_archive(tmp_path: Path):
    not_zip = tmp_path / "not.zip"
    not_zip.write_text("not a zip", encoding="utf-8")

    with pytest.raises(ValueError, match="not a valid ZIP"):
        load_pmda_cv_genericode_archive(not_zip)


def test_rejects_unexpected_pmda_code_set_identity(tmp_path: Path):
    source = tmp_path / "unknown.zip"
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for index, (vocabulary_id, (short_name, version)) in enumerate(
            EXPECTED_PMDA_CODE_SETS.items(), start=1
        ):
            name = "Unknown Vocabulary" if index == 1 else short_name
            archive.writestr(
                f"{vocabulary_id}.gc",
                _genericode(name, version, f"1.2.392.200000.2.2.{index}"),
            )

    with pytest.raises(ValueError, match="Unexpected PMDA code set"):
        load_pmda_cv_genericode_archive(source)
