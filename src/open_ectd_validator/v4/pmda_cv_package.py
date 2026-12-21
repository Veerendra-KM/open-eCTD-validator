"""PMDA Japan eCTD v4.0 Genericode package importer.

The importer consumes only the official local Genericode ZIP, verifies every
listed code set and version against PMDA's public index, and preserves member
hashes and declared OIDs. It never extracts archive paths to disk.
"""
from __future__ import annotations

import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from .controlled_vocabulary import V4VocabularyRegistry, Vocabulary
from .ich_cv_package import _parse_genericode, _safe_members
from .oid_registry import OIDRegistration, OIDRegistry


EXPECTED_PMDA_CODE_SETS = {
    "jp-submission-unit": ("JP Submission Unit", "3"),
    "jp-category-event": ("JP Category Event", "5"),
    "jp-initial-submission-type": ("JP Initial Submission Type", "4"),
    "jp-context-of-use": ("JP Context of Use", "5"),
    "jp-submission": ("JP Submission", "3"),
    "jp-product-category": ("JP Product Category", "4"),
    "jp-substance-name-type": ("JP Substance Name Type", "4"),
    "jp-application": ("JP Application", "5"),
    "jp-application-reference-reason": ("JP Application Reference Reason", "3"),
    "jp-study-data-category": ("JP Study Data Category", "3"),
    "jp-analysis-type": ("JP Analysis Type", "5"),
    "jp-japanese-character-code": ("JP Japanese Character Code", "4"),
    "jp-terminology-tabulation": ("JP Terminology(Tabulation)", "23"),
    "jp-terminology-analysis": ("JP Terminology(Analysis)", "14"),
}


@dataclass(frozen=True, slots=True)
class PMDACVPackage:
    package_version: str
    archive_sha256: str
    vocabularies: tuple[Vocabulary, ...]
    registry: V4VocabularyRegistry
    oid_registry: OIDRegistry
    source_files: tuple[str, ...]


def _normalise_vocabulary_id(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")


def _canonical_oid(value: str | None) -> str | None:
    if not value:
        return None
    candidate = value.strip()
    if candidate.lower().startswith("urn:oid:"):
        candidate = candidate[8:]
    if re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", candidate):
        return candidate
    return None


def load_pmda_cv_genericode_archive(
    archive_file: str | Path,
    *,
    package_version: str = "2026-12",
) -> PMDACVPackage:
    """Load PMDA's local CV/Genericode ZIP against the published 14-set index."""
    path = Path(archive_file).resolve()
    if not path.is_file() or path.suffix.lower() != ".zip":
        raise ValueError("Select the local PMDA CV/Genericode ZIP archive.")
    payload = path.read_bytes()
    archive_sha256 = hashlib.sha256(payload).hexdigest()
    try:
        archive = zipfile.ZipFile(io.BytesIO(payload))
    except zipfile.BadZipFile as exc:
        raise ValueError("The selected PMDA CV archive is not a valid ZIP file.") from exc

    vocabularies: list[Vocabulary] = []
    source_files: list[str] = []
    seen_ids: set[str] = set()
    with archive:
        _safe_members(archive)
        members = [
            item for item in archive.infolist()
            if not item.is_dir() and PurePosixPath(item.filename).suffix.lower() in {".gc", ".xml"}
        ]
        if len(members) > 100:
            raise ValueError("PMDA CV archive contains too many candidate members.")
        if sum(item.file_size for item in members) > 20 * 1024 * 1024:
            raise ValueError("PMDA CV Genericode archive exceeds the 20 MiB safety limit.")

        for member in sorted(members, key=lambda item: item.filename):
            member_bytes = archive.read(member)
            parsed = _parse_genericode(member_bytes, PurePosixPath(member.filename).name)
            if parsed is None:
                continue
            vocabulary_id = _normalise_vocabulary_id(parsed.vocabulary_id)
            if vocabulary_id not in EXPECTED_PMDA_CODE_SETS:
                raise ValueError(
                    f"Unexpected PMDA code set '{parsed.vocabulary_id}' in {member.filename}."
                )
            if vocabulary_id in seen_ids:
                raise ValueError(f"Duplicate PMDA code set '{vocabulary_id}' in archive.")
            expected_name, expected_version = EXPECTED_PMDA_CODE_SETS[vocabulary_id]
            if parsed.version != expected_version:
                raise ValueError(
                    f"{expected_name} version mismatch: PMDA index lists {expected_version}, "
                    f"archive contains {parsed.version}."
                )
            if _normalise_vocabulary_id(parsed.vocabulary_id) != vocabulary_id:
                raise ValueError(f"Could not resolve PMDA code set identity for {member.filename}.")
            vocabulary = Vocabulary(
                vocabulary_id=vocabulary_id,
                version=parsed.version,
                codes=parsed.codes,
                labels=parsed.labels,
                source_file=parsed.source_file,
                source_sha256=parsed.source_sha256,
                code_system_oid=_canonical_oid(parsed.code_system_oid),
                statuses=parsed.statuses,
            )
            vocabularies.append(vocabulary)
            source_files.append(member.filename)
            seen_ids.add(vocabulary_id)

    if len(vocabularies) != len(EXPECTED_PMDA_CODE_SETS):
        raise ValueError(
            f"PMDA CV archive must contain {len(EXPECTED_PMDA_CODE_SETS)} Genericode code lists; "
            f"found {len(vocabularies)}."
        )
    missing = sorted(set(EXPECTED_PMDA_CODE_SETS) - seen_ids)
    if missing:
        raise ValueError(f"PMDA CV archive is missing code sets: {', '.join(missing)}.")

    registry = V4VocabularyRegistry(vocabularies)
    oid_registrations = [
        OIDRegistration(
            authority="PMDA",
            region="JP",
            vocabulary_id=item.vocabulary_id,
            version=item.version,
            oid=item.code_system_oid,
            source_name=item.source_file,
            source_version=package_version,
            source_sha256=item.source_sha256,
        )
        for item in vocabularies
        if item.code_system_oid is not None
    ]
    return PMDACVPackage(
        package_version=package_version,
        archive_sha256=archive_sha256,
        vocabularies=tuple(sorted(vocabularies, key=lambda item: item.vocabulary_id)),
        registry=registry,
        oid_registry=OIDRegistry(oid_registrations),
        source_files=tuple(sorted(source_files)),
    )
