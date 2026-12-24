"""Immutable local validation snapshots and evidence-scoped run comparisons."""

import hashlib
import json
import re
from pathlib import Path
from uuid import uuid4

from .resolution import default_store_path

SNAPSHOT_SCHEMA = "open-ectd-validation-snapshot/1.0"
COMPARISON_SCHEMA = "open-ectd-validation-history-comparison/1.0"


def history_directory(submission_root):
    """Return the per-submission snapshot directory beside the submission."""
    store = Path(default_store_path(submission_root))
    return store.parent / (store.stem.replace("-review", "") + "-history")


def _canonical_finding_key(finding):
    """Prefer stable finding IDs; fingerprint imported reports without IDs."""
    finding_id = finding.get("finding_id")
    if finding_id not in (None, ""):
        return str(finding_id)
    identity = {
        "rule_id": finding.get("rule_id"), "path": finding.get("path"),
        "line": finding.get("line"), "column": finding.get("column"),
        "category": finding.get("category"), "message": finding.get("message"),
    }
    encoded = json.dumps(identity, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return "fallback:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _enrichment_state(finding):
    knowledge = finding.get("diagnostic_knowledge")
    if not isinstance(knowledge, dict):
        return {"status": "not_recorded", "code": None}
    return {
        "status": knowledge.get("status") or "not_recorded",
        "code": knowledge.get("code") or knowledge.get("requested_code"),
    }


def _profile_execution(report):
    profile = report.get("profile_execution")
    if not isinstance(profile, dict):
        return {}
    return {
        str(item.get("rule_id")): {
            "status": item.get("status"),
            "execution_mode": item.get("execution_mode"),
            "finding_count": item.get("finding_count"),
        }
        for item in profile.get("rules", [])
        if isinstance(item, dict) and item.get("rule_id") not in (None, "")
    }


def compare_report_snapshots(before, after):
    """Compare finding, enrichment and profile-execution dimensions independently."""
    if not isinstance(before, dict) or not isinstance(after, dict):
        raise ValueError("Both snapshots must be JSON report objects.")
    if not isinstance(before.get("findings"), list) or not isinstance(after.get("findings"), list):
        raise ValueError("Both snapshots must contain a findings list.")

    before_items = {_canonical_finding_key(item): item for item in before["findings"] if isinstance(item, dict)}
    after_items = {_canonical_finding_key(item): item for item in after["findings"] if isinstance(item, dict)}
    before_keys, after_keys = set(before_items), set(after_items)
    def finding_rows(keys, source):
        rows = []
        for key in sorted(keys):
            item = source[key]
            rows.append({
                "finding_id": item.get("finding_id"),
                "comparison_key": key,
                "rule_id": item.get("rule_id"),
                "path": item.get("path"),
                "message": item.get("message"),
            })
        return rows
    base = {
        "before_generated_at": before.get("generated_at"),
        "after_generated_at": after.get("generated_at"),
        "before_total": len(before_keys),
        "after_total": len(after_keys),
        "resolved_or_not_reproduced": finding_rows(before_keys - after_keys, before_items),
        "new_findings": finding_rows(after_keys - before_keys, after_items),
        "persistent_findings": finding_rows(before_keys & after_keys, after_items),
        "note": "A finding absent from the later run was not reproduced by that run; this comparison does not independently prove remediation or regulatory acceptance.",
    }

    enrichment_changes = []
    for key in sorted(before_items.keys() & after_items.keys()):
        old_state, new_state = _enrichment_state(before_items[key]), _enrichment_state(after_items[key])
        if old_state != new_state:
            item = after_items[key]
            enrichment_changes.append({
                "finding_id": item.get("finding_id"), "comparison_key": key,
                "rule_id": item.get("rule_id"), "before": old_state, "after": new_state,
            })

    old_execution, new_execution = _profile_execution(before), _profile_execution(after)
    execution_changes = []
    for rule_id in sorted(old_execution.keys() | new_execution.keys()):
        old_state, new_state = old_execution.get(rule_id), new_execution.get(rule_id)
        if old_state != new_state:
            execution_changes.append({"rule_id": rule_id, "before": old_state, "after": new_state})

    return {
        "schema": COMPARISON_SCHEMA,
        "before_generated_at": before.get("generated_at"),
        "after_generated_at": after.get("generated_at"),
        "finding_comparison": base,
        "diagnostic_enrichment_changes": enrichment_changes,
        "profile_execution_changes": execution_changes,
        "interpretation": {
            "finding_absence": "A finding absent from the later run was not reproduced by that run; this does not prove remediation or regulatory acceptance.",
            "diagnostic_enrichment": "Enrichment changes describe exact diagnostic knowledge matching only; they do not change the underlying validation finding or criterion outcome.",
            "profile_execution": "Execution status changes describe checks recorded in the reports; they are not a complete compliance determination.",
        },
    }


def compare_report_history(reports):
    """Compare adjacent reports in chronological order."""
    ordered = sorted(
        (report for report in reports if isinstance(report, dict)),
        key=lambda item: item.get("generated_at", ""),
    )
    return [
        compare_report_snapshots(before, after)
        for before, after in zip(ordered, ordered[1:])
        if isinstance(before.get("findings"), list) and isinstance(after.get("findings"), list)
    ]


def save_report_snapshot(submission_root, report):
    """Persist a versioned report copy outside the submission package."""
    if not isinstance(report, dict) or not isinstance(report.get("findings"), list):
        raise ValueError("A validation report with a findings list is required.")
    directory = history_directory(submission_root)
    directory.mkdir(parents=True, exist_ok=True)
    snapshot = dict(report)
    snapshot.setdefault("snapshot_schema", SNAPSHOT_SCHEMA)
    snapshot.setdefault("snapshot_id", uuid4().hex)
    stamp = re.sub(r"[^0-9A-Za-z_-]", "-", str(report.get("generated_at", "run")))
    destination = directory / f"{stamp}-{snapshot['snapshot_id'][:8]}.json"
    destination.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return destination


def load_report_history(submission_root):
    """Load readable report snapshots, including legacy unversioned files."""
    directory = history_directory(submission_root)
    if not directory.exists():
        return []
    reports = []
    for path in sorted(directory.glob("*.json")):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(report, dict) and isinstance(report.get("findings"), list):
                # Keep the historical loader's report-only return contract. Snapshot
                # envelope metadata remains on disk and is intentionally not injected
                # into report objects consumed by existing analytics.
                report.pop("snapshot_schema", None)
                report.pop("snapshot_id", None)
                reports.append(report)
        except (OSError, json.JSONDecodeError):
            continue
    return sorted(reports, key=lambda item: item.get("generated_at", ""))
