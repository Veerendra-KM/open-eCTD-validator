"""Operational metrics for the visual validation intelligence workspace."""

from collections import Counter, defaultdict
from datetime import datetime, timezone
from statistics import median

from .history import compare_report_snapshots

DEFAULT_SCORE_CONFIG = {
    "severity_weights": {"ERROR": 5.0, "WARNING": 2.0, "INFO": 0.25},
    "status_multipliers": {"Open": 1.0, "In Review": 0.75, "Resolved": 0.25, "Accepted": 0.5},
    "maximum_score": 100.0,
    "minimum_score": 0.0,
}


def _parse_time(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
    except (TypeError, ValueError):
        return None


def calculate_quality_score(findings, config=None):
    """Calculate a configurable operational indicator, never a compliance score."""
    settings = {**DEFAULT_SCORE_CONFIG, **(config or {})}
    weights = {**DEFAULT_SCORE_CONFIG["severity_weights"], **settings.get("severity_weights", {})}
    multipliers = {**DEFAULT_SCORE_CONFIG["status_multipliers"], **settings.get("status_multipliers", {})}
    maximum = float(settings.get("maximum_score", 100.0))
    minimum = float(settings.get("minimum_score", 0.0))
    penalty = sum(
        float(weights.get(item.get("severity", "INFO"), 0.0))
        * float(multipliers.get((item.get("review") or {}).get("status", "Open"), 1.0))
        for item in findings
    )
    score = max(minimum, min(maximum, maximum - penalty))
    return {
        "score": round(score, 1), "penalty": round(penalty, 2),
        "label": "Operational indicator",
        "method": "maximum score - Σ(severity weight × review-status multiplier), clamped to configured bounds",
        "configuration": {"severity_weights": weights, "status_multipliers": multipliers},
        "disclaimer": "Not a regulatory compliance score, validation pass/fail, or authority acceptance prediction.",
    }


def _analytics(report):
    from .analytics import build_quality_analytics
    stored = report.get("quality_analytics") or {}
    return stored if stored.get("by_sequence_and_module") is not None else build_quality_analytics(report.get("findings", []))


def build_dashboard_metrics(reports, store=None, score_config=None):
    """Aggregate snapshots, heatmap, reviewer performance, rule frequency and turnaround."""
    snapshots = sorted(reports, key=lambda item: item.get("generated_at", ""))
    latest = snapshots[-1] if snapshots else {"summary": {}, "findings": []}
    findings = latest.get("findings", [])
    decisions = (store or {}).get("resolutions", {})
    status_counts = Counter()
    reviewers = defaultdict(lambda: {"assigned": 0, "resolved": 0, "hours": [], "open": 0})
    turnaround = defaultdict(list)
    normalized = []
    for finding in findings:
        review = dict(decisions.get(finding.get("finding_id"), finding.get("review", {})) or {})
        review.setdefault("status", "Open")
        review.setdefault("reviewer", "")
        normalized.append({**finding, "review": review})
        status = review["status"]
        status_counts[status] += 1
        reviewer_name = (review.get("reviewer") or "").strip() or "Unassigned"
        entry = reviewers[reviewer_name]
        entry["assigned"] += 1
        if status in {"Resolved", "Accepted"}:
            entry["resolved"] += 1
            start, end = _parse_time(review.get("created_at")), _parse_time(review.get("resolved_at"))
            if start and end:
                hours = max(0.0, (end - start).total_seconds() / 3600)
                entry["hours"].append(hours)
                turnaround[status].append(hours)
        else:
            entry["open"] += 1

    rules = Counter(item.get("rule_id", "Unknown") for item in findings)
    analytics = _analytics(latest)
    module_counts = Counter({item["module"]: item["count"] for item in analytics.get("by_module", [])})
    matrix = analytics.get("by_sequence_and_module", [])
    heatmap = [
        {"sequence": item["sequence"], "module": item["module"], "count": item["count"]}
        for item in matrix
    ]
    sequence_trend = []
    history_trend = []
    diagnostic_coverage_trend = []
    profile_execution_trend = []
    matched_diagnostic_history = {}
    unmapped_code_history = {}
    for index, report in enumerate(snapshots, start=1):
        data = _analytics(report)
        findings_by_sequence = defaultdict(Counter)
        for finding in report.get("findings", []):
            from .analytics import locate_finding
            location = locate_finding(finding.get("path"))
            findings_by_sequence[location["sequence"]][finding.get("severity", "UNKNOWN")] += 1
        timestamp = report.get("generated_at", "")
        status_counts_for_run = Counter()
        for finding in report.get("findings", []):
            knowledge = finding.get("diagnostic_knowledge")
            status = knowledge.get("status") if isinstance(knowledge, dict) else "not_recorded"
            status_counts_for_run[status or "not_recorded"] += 1
            if not isinstance(knowledge, dict):
                continue
            if knowledge.get("status") == "matched" and knowledge.get("code"):
                code = str(knowledge["code"])
                target = matched_diagnostic_history.setdefault(code, {
                    "code": code, "title": knowledge.get("title", ""),
                    "category": knowledge.get("category", ""),
                    "knowledge_severity": knowledge.get("knowledge_severity", ""),
                    "occurrence_count": 0, "runs": set(),
                    "first_seen": timestamp, "last_seen": timestamp,
                })
                target["occurrence_count"] += 1
                target["runs"].add(index)
                target["first_seen"] = min(filter(None, [target["first_seen"], timestamp]), default="")
                target["last_seen"] = max(filter(None, [target["last_seen"], timestamp]), default="")
            elif knowledge.get("status") == "unmapped" and knowledge.get("requested_code"):
                code = str(knowledge["requested_code"])
                target = unmapped_code_history.setdefault(code, {
                    "requested_code": code, "occurrence_count": 0, "runs": set(),
                    "first_seen": timestamp, "last_seen": timestamp,
                })
                target["occurrence_count"] += 1
                target["runs"].add(index)
                target["first_seen"] = min(filter(None, [target["first_seen"], timestamp]), default="")
                target["last_seen"] = max(filter(None, [target["last_seen"], timestamp]), default="")
        diagnostic_coverage_trend.append({
            "run": index, "generated_at": timestamp,
            "matched": status_counts_for_run.get("matched", 0),
            "unmapped": status_counts_for_run.get("unmapped", 0),
            "not_recorded": status_counts_for_run.get("not_recorded", 0),
            "other": sum(count for status, count in status_counts_for_run.items()
                         if status not in {"matched", "unmapped", "not_recorded"}),
        })
        profile = report.get("profile_execution")
        profile_counts = Counter()
        if isinstance(profile, dict):
            for rule in profile.get("rules", []):
                if isinstance(rule, dict):
                    profile_counts[str(rule.get("status") or "not_recorded")] += 1
        profile_execution_trend.append({
            "run": index, "generated_at": timestamp,
            "executed": profile_counts.get("executed", 0),
            "not_evaluable": profile_counts.get("not_evaluable", 0),
            "not_implemented": profile_counts.get("not_implemented", 0),
            "not_recorded": profile_counts.get("not_recorded", 0),
            "other": sum(count for status, count in profile_counts.items()
                         if status not in {"executed", "not_evaluable", "not_implemented", "not_recorded"}),
        })
        for item in data.get("by_sequence", []):
            seq = item["sequence"]
            severities = findings_by_sequence[seq]
            sequence_trend.append({
                "run": index, "generated_at": timestamp, "sequence": seq,
                "count": item["count"], "errors": severities.get("ERROR", 0),
                "warnings": severities.get("WARNING", 0), "information": severities.get("INFO", 0),
            })

    for index, (before, after) in enumerate(zip(snapshots, snapshots[1:]), start=2):
        if not isinstance(before.get("findings"), list) or not isinstance(after.get("findings"), list):
            continue
        comparison = compare_report_snapshots(before, after)
        finding_comparison = comparison["finding_comparison"]
        history_trend.append({
            "run": index, "generated_at": after.get("generated_at", ""),
            "new_findings": len(finding_comparison["new_findings"]),
            "persistent_findings": len(finding_comparison["persistent_findings"]),
            "not_reproduced": len(finding_comparison["resolved_or_not_reproduced"]),
            "diagnostic_enrichment_changes": len(comparison["diagnostic_enrichment_changes"]),
            "profile_execution_changes": len(comparison["profile_execution_changes"]),
        })

    diagnostic_code_recurrence = [
        {**item, "run_count": len(item["runs"]), "runs": sorted(item["runs"])}
        for item in matched_diagnostic_history.values()
    ]
    diagnostic_code_recurrence.sort(
        key=lambda item: (-item["occurrence_count"], item["code"])
    )
    unmapped_code_recurrence = [
        {**item, "run_count": len(item["runs"]), "runs": sorted(item["runs"])}
        for item in unmapped_code_history.values()
    ]
    unmapped_code_recurrence.sort(
        key=lambda item: (-item["occurrence_count"], item["requested_code"])
    )

    workload, performance = [], []
    for name, values in sorted(reviewers.items()):
        hours = values["hours"]
        average = round(sum(hours) / len(hours), 1) if hours else None
        rate = round(100 * values["resolved"] / values["assigned"], 1) if values["assigned"] else 0.0
        workload.append({
            "reviewer": name, "assigned": values["assigned"], "resolved": values["resolved"],
            "avg_turnaround_hours": average if average is not None else "n/a",
        })
        performance.append({
            "reviewer": name, "assigned": values["assigned"], "resolved": values["resolved"],
            "open": values["open"], "resolution_rate_pct": rate,
            "avg_turnaround_hours": average,
            "median_turnaround_hours": round(median(hours), 1) if hours else None,
        })
    turnaround_rows = [
        {"status": status, "count": len(hours), "avg_hours": round(sum(hours) / len(hours), 1)}
        for status, hours in sorted(turnaround.items())
    ]
    summary = latest.get("summary", {})
    return {
        "run_count": len(snapshots),
        "latest": {
            "total_findings": summary.get("total_findings", len(findings)),
            "errors": summary.get("errors", sum(x.get("severity") == "ERROR" for x in findings)),
            "warnings": summary.get("warnings", sum(x.get("severity") == "WARNING" for x in findings)),
            "information": summary.get("information", sum(x.get("severity") == "INFO" for x in findings)),
        },
        "review_status": {status: status_counts.get(status, 0) for status in ("Open", "In Review", "Resolved", "Accepted")},
        "by_module": [{"module": key, "count": value} for key, value in sorted(module_counts.items())],
        "top_rules": [{"rule_id": key, "count": value} for key, value in rules.most_common(10)],
        "sequence_trend": sequence_trend,
        "history_trend": history_trend,
        "diagnostic_coverage_trend": diagnostic_coverage_trend,
        "profile_execution_trend": profile_execution_trend,
        "diagnostic_code_recurrence": diagnostic_code_recurrence,
        "unmapped_code_recurrence": unmapped_code_recurrence,
        "module_heatmap": heatmap,
        "reviewer_workload": workload,
        "reviewer_performance": performance,
        "turnaround": turnaround_rows,
        "quality_score": calculate_quality_score(normalized, score_config),
        "generated_at": latest.get("generated_at"),
        "disclaimer": "Analytics describe only findings produced by selected implemented checks.",
    }
