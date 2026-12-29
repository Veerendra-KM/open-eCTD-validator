"""Headless command-line entry point for batch and CI validation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .profile_registry import ValidationProfileRegistry
from .report import build_report, write_csv_report, write_html_report, write_json_report
from .resources import default_profile_directory
from .validator import validate_submission

_WRITERS = {"json": write_json_report, "csv": write_csv_report, "html": write_html_report}
_PATH_OPTIONS = (
    ("--fda-cv", "fda_cv_package_path"), ("--jp-cv", "jp_cv_package_path"),
    ("--ich-cv", "ich_cv_package_path"), ("--history-manifest", "fda_history_manifest_path"),
    ("--fda-approved-label-baseline", "fda_approved_label_baseline_path"),
    ("--ich-schema-root", "ich_v4_schema_package_root"),
    ("--ich-schema-file", "ich_v4_schema_file"),
    ("--eu-dtd", "eu_dtd_path"), ("--v3-dtd", "v3_dtd_path"), ("--stf-dtd", "stf_dtd_path"),
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="open-ectd-validator-cli",
        description="Run implemented eCTD pre-checks. A clean run is not proof of compliance.",
        epilog="Exit codes: 0 below threshold, 1 findings at threshold or a failed rule, 2 usage error.",
    )
    parser.add_argument("submission", nargs="?", help="submission folder")
    parser.add_argument("--list-profiles", action="store_true")
    parser.add_argument("--profile", help="exact profile ID, for example FDA-ECTD-4.0")
    parser.add_argument("--format", choices=sorted(_WRITERS), default="json")
    parser.add_argument("--output", help="report file (required to write a report)")
    parser.add_argument("--fail-on", choices=("error", "warning", "never"), default="error")
    parser.add_argument("--jp-ectd-type", choices=("a", "b", "c"))
    parser.add_argument("--application-type", choices=("NDA", "BLA", "ANDA", "Commercial IND"))
    parser.add_argument("--fda-submission-purpose", choices=("application", "annual-report", "promotional"), help="FDA Form 2252/2253 applicability context")
    parser.add_argument("--fda-center", choices=("CDER", "CBER"), help="FDA center, required to evaluate CBER-only Form 2253 applicability")
    parser.add_argument("--as-of", help="effective-date clock, YYYY-MM-DD")
    for flag, destination in _PATH_OPTIONS:
        parser.add_argument(flag, dest=destination)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    directory = default_profile_directory()
    try:
        registry = ValidationProfileRegistry.from_directory(directory)
        if args.list_profiles:
            for profile in registry.all_profiles():
                print(profile.profile_id)
            return 0
        if not args.submission or not Path(args.submission).is_dir():
            parser.error("an existing submission folder is required")
        profile_path = None
        if args.profile:
            if registry.get(args.profile) is None:
                parser.error(f"unknown profile ID: {args.profile}")
            profile_path = directory / registry.source_path(args.profile)
        execution_log: list[dict] = []
        findings = validate_submission(
            args.submission, profile_path=profile_path, execution_log=execution_log,
            jp_ectd_type=args.jp_ectd_type, as_of_date=args.as_of,
            application_type=args.application_type,
            fda_submission_purpose=args.fda_submission_purpose,
            fda_center=args.fda_center,
            **{name: getattr(args, name) for _, name in _PATH_OPTIONS},
        )
        report = build_report(findings, args.submission)
        counts: dict[str, int] = {}
        for item in execution_log:
            counts[item["status"]] = counts.get(item["status"], 0) + 1
        if args.profile:
            report["profile_execution"] = {
                "profile_id": args.profile, "profile_path": str(profile_path),
                "summary": counts, "rules": execution_log,
            }
        if args.output:
            _WRITERS[args.format](report, args.output)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    errors = sum(f.severity == "ERROR" for f in findings)
    warnings = sum(f.severity == "WARNING" for f in findings)
    print(f"errors={errors} warnings={warnings} findings={len(findings)}")
    if counts:
        print("rules: " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    if args.fail_on == "never":
        return 0
    failed = errors or counts.get("failed") or (args.fail_on == "warning" and warnings)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
