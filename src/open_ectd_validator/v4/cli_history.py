"""CLI orchestration for source-verified FDA v4 application history."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .application_history import V4JsonlSnapshotStore, snapshot_message
from .history_admission import (
    V4HistoryAdmissionStore,
    admit_verified_history_snapshot,
    build_source_verified_application_history,
    verify_history_snapshot_source,
)
from .history_review import V4HistoryReviewDecisionStore
from .message_parser import parse_v4_message


def load_cli_admitted_fda_histories(
    *,
    dossier_root: str | Path,
    snapshot_store_path: str | Path,
    review_log_path: str | Path,
    admission_ledger_path: str | Path,
    schema_file: str | Path,
    schema_package_root: str | Path,
    baseline_start_sequence: int | None = None,
    baseline_evidence: str | None = None,
) -> tuple[tuple[object, tuple[object, ...]], ...]:
    """Rebuild typed histories from stores, freshly revalidating source XML.

    An imported baseline is an operator-declared scope boundary. Its evidence
    reference is retained for traceability, not authenticated as proof that
    earlier authority transmissions are absent or represented.
    """
    if baseline_start_sequence is None and baseline_evidence:
        raise ValueError("Baseline evidence requires a starting sequence.")
    if baseline_start_sequence is not None and not (baseline_evidence or "").strip():
        raise ValueError("An imported baseline requires a non-empty evidence reference.")

    snapshots = V4JsonlSnapshotStore(snapshot_store_path).read_all()
    decisions = V4HistoryReviewDecisionStore(review_log_path).read_all()
    ledger = V4HistoryAdmissionStore(admission_ledger_path).read_all()
    if not snapshots:
        raise ValueError("The v4 history snapshot store is empty.")
    if not decisions:
        raise ValueError("The reviewer decision log is empty.")
    if not ledger:
        raise ValueError("The admission evidence ledger is empty.")

    decisions_by_id = {item.decision_id: item for item in decisions}
    latest_by_snapshot: dict[tuple[str, str], dict] = {}
    for record in ledger:
        admission = record.get("admission", {})
        key = (
            str(admission.get("snapshot_normalized_sha256") or ""),
            str(admission.get("snapshot_source_sha256") or ""),
        )
        if all(key):
            latest_by_snapshot[key] = admission

    grouped_snapshots: dict[str, list] = defaultdict(list)
    grouped_admissions: dict[str, list] = defaultdict(list)
    grouped_messages: dict[str, list] = defaultdict(list)
    for snapshot in snapshots:
        key = (
            snapshot.provenance.normalized_sha256,
            snapshot.provenance.source_sha256 or "",
        )
        stored_admission = latest_by_snapshot.get(key)
        if not stored_admission:
            raise ValueError(
                f"No admission ledger record matches snapshot {snapshot.message_id!r}."
            )
        if not stored_admission.get("admitted"):
            raise ValueError(
                f"The latest admission record for {snapshot.message_id!r} is not admitted."
            )
        decision = decisions_by_id.get(stored_admission.get("decision_id"))
        if decision is None:
            raise ValueError(
                f"Admission for {snapshot.message_id!r} has no matching reviewer decision."
            )

        selected_normalized = (
            decision.discovered_normalized_sha256
            if decision.decision == "prefer_discovered"
            else decision.stored_normalized_sha256
            if decision.decision == "retain_stored"
            else None
        )
        selected_source = (
            decision.discovered_source_sha256
            if decision.decision == "prefer_discovered"
            else decision.stored_source_sha256
            if decision.decision == "retain_stored"
            else None
        )
        if (
            decision.application_id != snapshot.application_id
            or decision.sequence_number != snapshot.sequence_number
            or decision.message_id != snapshot.message_id
            or decision.submission_unit_id != snapshot.submission_unit_id
            or decision.decision != stored_admission.get("decision")
            or decision.reviewer != stored_admission.get("reviewer")
            or decision.rationale != stored_admission.get("rationale")
            or selected_normalized != snapshot.provenance.normalized_sha256
            or selected_source != snapshot.provenance.source_sha256
        ):
            raise ValueError(
                f"Reviewer decision does not select the exact admitted snapshot {snapshot.message_id!r}."
            )

        source_path = stored_admission.get("verification", {}).get("source_path")
        if not source_path:
            raise ValueError(
                f"Admission for {snapshot.message_id!r} has no source path for revalidation."
            )
        verification = verify_history_snapshot_source(
            snapshot,
            dossier_root=dossier_root,
            schema_file=schema_file,
            schema_package_root=schema_package_root,
            source_file=source_path,
        )
        admission = admit_verified_history_snapshot(snapshot, verification, decision)
        if not admission.admitted:
            raise ValueError(
                f"Fresh source verification or reviewer admission failed for {snapshot.message_id!r}: {admission.reason}"
            )
        message = parse_v4_message(
            verification.source_path,
            implementation_guide_version=snapshot.provenance.implementation_guide_version,
        )
        if snapshot_message(message) != snapshot:
            raise ValueError(
                f"Freshly parsed XML does not reproduce snapshot {snapshot.message_id!r}."
            )
        grouped_snapshots[snapshot.application_id].append(snapshot)
        grouped_admissions[snapshot.application_id].append(admission)
        grouped_messages[snapshot.application_id].append(message)

    results = []
    for application_id in sorted(grouped_snapshots):
        history = build_source_verified_application_history(
            grouped_snapshots[application_id],
            grouped_admissions[application_id],
            baseline_start_sequence=baseline_start_sequence,
            baseline_evidence=baseline_evidence,
        )
        if not history.complete:
            issue_text = "; ".join(issue.message for issue in history.issues)
            raise ValueError(
                f"Admitted history for application {application_id!r} is incomplete: {issue_text}"
            )
        results.append((history, tuple(grouped_messages[application_id])))
    return tuple(results)
