"""Evidence-gated bridge from v3.2.2 Leaf References into v4.0 history.

The v3.2.2 sequence-history parser reconstructs lifecycle state, but parsing
index.xml is not DTD validation and does not establish application identity.
This adapter therefore requires explicit per-index validation evidence and an
operator-supplied application-association record. It fails closed whenever
history reconstruction reports an issue or evidence does not match source
bytes. It never modifies the submission package.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Mapping

from .sequence_history import build_sequence_history

LEGACY_LEAF_REFERENCE_ROOT = "2.16.840.1.113883.3.989.2.2.1.13.1"


@dataclass(frozen=True, slots=True)
class V3IndexValidationEvidence:
    """External evidence that one exact index.xml passed a selected v3 profile.

    The adapter verifies the index digest against current bytes. It cannot
    independently prove that the named validator performed the claimed DTD
    validation; retain the originating validation report in evidence_ref.
    """

    sequence_number: str
    index_sha256: str
    schema_or_dtd_id: str
    schema_or_dtd_sha256: str
    validator_id: str
    evidence_ref: str
    validated: bool = True


@dataclass(frozen=True, slots=True)
class V3ActiveLeafReference:
    leaf_id: str
    sequence_number: str
    document_id: str
    href: str
    introduced_in_sequence: str


@dataclass(frozen=True, slots=True)
class V3LegacyLeafHistoryIndex:
    application_id: str
    submission_root: str
    application_association_evidence: str
    index_evidence: tuple[V3IndexValidationEvidence, ...]
    active_leaf_references: tuple[V3ActiveLeafReference, ...]
    source_index_sha256s: tuple[tuple[str, str], ...]
    complete: bool
    issues: tuple[str, ...]

    def find_active(self, leaf_id: str) -> V3ActiveLeafReference | None:
        matches = [item for item in self.active_leaf_references if item.leaf_id == leaf_id]
        return matches[0] if len(matches) == 1 else None


@dataclass(frozen=True, slots=True)
class V3LegacyLeafResolution:
    status: str
    application_id: str
    leaf_id: str
    active_reference: V3ActiveLeafReference | None
    reason: str

    @property
    def prior_active(self) -> bool:
        return self.status == "resolved_prior_active"


def build_v3_legacy_leaf_history_index(
    submission_root: str | Path,
    *,
    application_id: str,
    application_association_evidence: str,
    index_validation_evidence: Mapping[str, V3IndexValidationEvidence],
) -> V3LegacyLeafHistoryIndex:
    """Build an application-scoped index of active legacy Leaf IDs.

    Evidence keys are four-digit sequence numbers. Every discovered sequence
    must have a matching validation record whose index hash equals the current
    index.xml bytes. This is an evidence gate, not a replacement for the
    authority's official validation tooling or independent review.
    """
    if not application_id.strip():
        raise ValueError("A non-empty application ID is required.")
    if not application_association_evidence.strip():
        raise ValueError("Explicit application-association evidence is required.")

    root = Path(submission_root).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(str(root))

    reconstructed = build_sequence_history(root, ectd_version="3.2.2")
    issues = [
        f"{item.get('code', 'HISTORY_ISSUE')}: {item.get('message', 'Unspecified history issue')}"
        for item in reconstructed.get("issues", ())
    ]
    sequence_records = reconstructed.get("sequences", ())
    supplied_evidence = dict(index_validation_evidence)
    source_hashes: list[tuple[str, str]] = []
    accepted_evidence: list[V3IndexValidationEvidence] = []

    discovered_sequences = {str(item["sequence"]) for item in sequence_records}
    if set(supplied_evidence) != discovered_sequences:
        missing = sorted(discovered_sequences - set(supplied_evidence))
        extra = sorted(set(supplied_evidence) - discovered_sequences)
        if missing:
            issues.append("Missing validation evidence for sequence(s): " + ", ".join(missing))
        if extra:
            issues.append("Validation evidence supplied for undiscovered sequence(s): " + ", ".join(extra))

    for sequence in sorted(discovered_sequences):
        record = supplied_evidence.get(sequence)
        index_path = root / sequence / "index.xml"
        if record is None:
            continue
        if record.sequence_number != sequence:
            issues.append(f"Validation evidence sequence identity mismatch for {sequence}.")
            continue
        if not record.validated:
            issues.append(f"index.xml for sequence {sequence} is not marked validated.")
            continue
        if not all((
            record.schema_or_dtd_id.strip(),
            record.validator_id.strip(),
            record.evidence_ref.strip(),
        )):
            issues.append(f"Validation evidence metadata is incomplete for sequence {sequence}.")
            continue
        for label, digest in (
            ("index", record.index_sha256),
            ("schema/DTD", record.schema_or_dtd_sha256),
        ):
            if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
                issues.append(f"Invalid {label} SHA-256 in validation evidence for sequence {sequence}.")
        if not index_path.is_file() or index_path.is_symlink():
            issues.append(f"Sequence {sequence} index.xml is missing or unsafe.")
            continue
        actual_hash = sha256(index_path.read_bytes()).hexdigest()
        if actual_hash != record.index_sha256:
            issues.append(f"index.xml source hash mismatch for sequence {sequence}.")
            continue
        source_hashes.append((sequence, actual_hash))
        accepted_evidence.append(record)

    all_leaf_ids = [
        str(event["leaf_id"])
        for event in reconstructed.get("events", ())
        if event.get("leaf_id")
    ]
    duplicate_ids = sorted({
        leaf_id for leaf_id in all_leaf_ids if all_leaf_ids.count(leaf_id) > 1
    })
    if duplicate_ids:
        issues.append("Duplicate Leaf ID(s) across v3.2.2 history: " + ", ".join(duplicate_ids))

    active: list[V3ActiveLeafReference] = []
    if not issues:
        for item in reconstructed.get("active_documents", ()):
            leaf_id = item.get("source_leaf_id")
            sequence = str(item.get("introduced_in_sequence") or "")
            if not leaf_id or not sequence:
                issues.append("An active reconstructed document has no source Leaf ID or sequence.")
                continue
            active.append(V3ActiveLeafReference(
                leaf_id=str(leaf_id),
                sequence_number=sequence,
                document_id=str(item.get("document_id") or ""),
                href=str(item.get("href") or ""),
                introduced_in_sequence=sequence,
            ))

    return V3LegacyLeafHistoryIndex(
        application_id=application_id,
        submission_root=str(root),
        application_association_evidence=application_association_evidence.strip(),
        index_evidence=tuple(sorted(accepted_evidence, key=lambda item: item.sequence_number)),
        active_leaf_references=tuple(sorted(active, key=lambda item: (item.sequence_number, item.leaf_id))),
        source_index_sha256s=tuple(sorted(source_hashes)),
        complete=not issues,
        issues=tuple(issues),
    )


def resolve_v4_legacy_leaf_reference(
    index: V3LegacyLeafHistoryIndex,
    identifier: str,
    *,
    application_id: str,
) -> V3LegacyLeafResolution:
    """Resolve one v4 forward-compatibility Leaf Reference without guessing."""
    value = (identifier or "").strip()
    prefix = LEGACY_LEAF_REFERENCE_ROOT + "#"
    if not value.startswith(prefix) or not value[len(prefix):].strip():
        return V3LegacyLeafResolution(
            "invalid_identifier", application_id, "", None,
            "Identifier does not use the recognized v3.2.2 Leaf Reference namespace and fragment.",
        )
    leaf_id = value[len(prefix):]
    if application_id != index.application_id:
        return V3LegacyLeafResolution(
            "wrong_application", application_id, leaf_id, None,
            "Legacy Leaf Reference history belongs to a different application.",
        )
    if not index.complete:
        return V3LegacyLeafResolution(
            "incomplete_history", application_id, leaf_id, None,
            "v3.2.2 history is incomplete or its source-validation evidence is insufficient.",
        )
    matches = [item for item in index.active_leaf_references if item.leaf_id == leaf_id]
    if len(matches) != 1:
        return V3LegacyLeafResolution(
            "not_prior_active", application_id, leaf_id, None,
            "Leaf ID does not resolve uniquely to an active document in the admitted v3.2.2 history.",
        )
    return V3LegacyLeafResolution(
        "resolved_prior_active", application_id, leaf_id, matches[0],
        "Leaf ID resolves uniquely to an active document in the evidence-gated v3.2.2 history index.",
    )
