"""Machine-readable audit of source and implementation evidence in profile manifests.

The audit identifies traceability gaps. It does not execute validation rules,
decide legal applicability, or certify regulatory completeness.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from .profile_registry import ValidationProfileRegistry
from .resources import default_profile_directory


def audit_profile_traceability(profile):
    """Return a conservative source-to-rule evidence inventory for one profile."""
    issues = []
    rule_rows = []
    source_rows = []
    source_states = Counter()

    for source_id, source in sorted(profile.sources.items()):
        release_status = source.get("release_status", "unknown")
        source_states[release_status] += 1
        source_rows.append({
            "source_id": source_id,
            "title": source.get("title", ""),
            "version": source.get("version", ""),
            "url": source.get("url", ""),
            "release_status": release_status,
            "artifact_name": source.get("artifact_name", ""),
            "artifact_sha256_pinned": bool(source.get("artifact_sha256")),
        })
        if release_status != "final":
            issues.append({
                "severity": "review",
                "code": "source_release_status_not_final",
                "source_id": source_id,
                "detail": f"Source release status is {release_status!r}; human authority review is required.",
            })
        if not source.get("artifact_sha256"):
            issues.append({
                "severity": "evidence_gap",
                "code": "source_artifact_hash_not_pinned",
                "source_id": source_id,
                "detail": "No local artifact SHA-256 is pinned in this profile source record.",
            })

    for rule in profile.rules:
        row_issues = []
        if not rule.source_ids:
            row_issues.append("no_source_reference")
        if rule.regulatory_criterion and not rule.regulatory_severity:
            row_issues.append("regulatory_severity_missing")
        if rule.regulatory_criterion and not rule.effective_date:
            row_issues.append("effective_date_missing")
        if rule.status in {"implemented_generic", "implemented_independent_precheck"} and not rule.executable_rule:
            # Many runtime handlers live in Python rather than in the YAML DSL.
            # This is a mapping/evidence gap, not a claim that the handler is absent.
            row_issues.append("runtime_handler_evidence_mapping_required")
        for code in row_issues:
            issues.append({
                "severity": "evidence_gap",
                "code": code,
                "rule_id": rule.rule_id,
                "detail": "Rule requires explicit source, applicability, or executable-path evidence.",
            })
        rule_rows.append({
            "rule_id": rule.rule_id,
            "title": rule.title,
            "status": rule.status,
            "regulatory_criterion": rule.regulatory_criterion,
            "regulatory_severity": rule.regulatory_severity,
            "effective_date": rule.effective_date,
            "source_ids": list(rule.source_ids),
            "yaml_executable_rule_present": rule.executable_rule is not None,
            "traceability_issues": row_issues,
        })

    status_counts = Counter(rule.status for rule in profile.rules)
    regulatory_rules = [rule for rule in profile.rules if rule.regulatory_criterion]
    return {
        "schema_version": 1,
        "audit_type": "profile_source_to_rule_evidence_inventory",
        "profile": {
            "profile_id": profile.profile_id,
            "name": profile.name,
            "authority": profile.authority,
            "ectd_version": profile.ectd_version,
            "module_1_version": profile.module_1_version,
        },
        "summary": {
            "total_rules": len(profile.rules),
            "regulatory_rules": len(regulatory_rules),
            "source_records": len(profile.sources),
            "rule_status_counts": dict(sorted(status_counts.items())),
            "source_release_status_counts": dict(sorted(source_states.items())),
            "issue_count": len(issues),
            "evidence_gap_count": sum(item["severity"] == "evidence_gap" for item in issues),
            "review_count": sum(item["severity"] == "review" for item in issues),
            "assessment": "review_required" if issues else "manifest_links_present_review_still_required",
            "regulatory_completeness_claimed": False,
        },
        "sources": source_rows,
        "rules": rule_rows,
        "issues": issues,
        "limitations": [
            "A source URL and version are manifest references, not proof that the source was retrieved or authenticated.",
            "A missing YAML executable_rule may be implemented by a Python runtime handler; this audit requires an explicit mapping before treating that path as traceable.",
            "The audit does not inspect Python handler semantics, execute tests, validate source-document content, or determine legal applicability.",
            "No rule is promoted to Verified and no clean audit is a regulatory compliance or authority acceptance claim.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="open-ectd-profile-audit",
        description="Audit profile source-to-rule evidence links without claiming regulatory completeness.",
    )
    parser.add_argument("--profiles", type=Path, default=default_profile_directory(),
                        help="directory containing versioned profile YAML files")
    parser.add_argument("--profile", help="audit one exact profile ID; omit to audit all profiles")
    parser.add_argument("--output", type=Path, help="write JSON report to this path; stdout if omitted")
    args = parser.parse_args(argv)
    try:
        registry = ValidationProfileRegistry.from_directory(args.profiles)
        profiles = [registry.require(args.profile)] if args.profile else list(registry.all_profiles())
        reports = [audit_profile_traceability(profile) for profile in profiles]
        payload = {"schema_version": 1, "profiles": reports}
        rendered = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        else:
            print(rendered, end="")
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
