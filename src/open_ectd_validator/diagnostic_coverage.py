"""Exact-code diagnostic knowledge coverage analytics for validation reports."""
from __future__ import annotations

from collections import Counter
from typing import Any, Iterable


def build_diagnostic_coverage(findings: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Summarize exact knowledge-base matches without treating unmapped as failures."""
    records = list(findings)
    statuses: Counter[str] = Counter()
    codes: Counter[str] = Counter()
    authorities: Counter[str] = Counter()
    versions: Counter[str] = Counter()
    metadata: dict[str, dict[str, Any]] = {}

    for finding in records:
        knowledge = finding.get("diagnostic_knowledge") or {}
        status = knowledge.get("status", "unmapped")
        if status not in {"matched", "unmapped"}:
            status = "unmapped"
        statuses[status] += 1
        code = knowledge.get("code") or knowledge.get("requested_code")
        if not isinstance(code, str) or not code:
            code = "(no diagnostic code)"
        codes[code] += 1
        if knowledge.get("status") == "matched":
            metadata[code] = {
                "title": knowledge.get("title"),
                "knowledge_severity": knowledge.get("knowledge_severity"),
                "authorities": sorted(set(knowledge.get("authorities") or [])),
                "ectd_versions": sorted(set(knowledge.get("ectd_versions") or [])),
            }
            authorities.update(metadata[code]["authorities"])
            versions.update(metadata[code]["ectd_versions"])

    by_code = []
    for code, count in sorted(codes.items()):
        item = {"code": code, "count": count}
        item.update(metadata.get(code, {}))
        by_code.append(item)

    total = len(records)
    matched = statuses.get("matched", 0)
    return {
        "total_findings": total,
        "matched_findings": matched,
        "unmapped_findings": statuses.get("unmapped", 0),
        "match_rate_percent": round(matched * 100 / total, 1) if total else None,
        "by_status": [
            {"status": status, "count": statuses[status]}
            for status in ("matched", "unmapped") if statuses[status]
        ],
        "by_code": by_code,
        "by_authority": [
            {"authority": key, "count": count}
            for key, count in sorted(authorities.items())
        ],
        "by_ectd_version": [
            {"ectd_version": key, "count": count}
            for key, count in sorted(versions.items())
        ],
        "interpretation": (
            "Coverage measures exact diagnostic knowledge-base matches among findings. "
            "It is not regulatory criterion coverage, validation pass rate, or compliance."
        ),
    }
