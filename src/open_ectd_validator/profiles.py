"""Load and validate transparent YAML validation-profile manifests.

Profiles describe scope and rule coverage. Loading a profile does not imply
that every listed regulatory criterion is implemented.
"""
from dataclasses import dataclass
import hashlib
from datetime import date
from pathlib import Path
import re
from typing import Any

import yaml


@dataclass(frozen=True, slots=True)
class ProfileRule:
    rule_id: str
    title: str
    status: str
    regulatory_criterion: bool
    description: str
    source_ids: tuple[str, ...]
    executable_rule: dict[str, Any] | None = None
    regulatory_severity: str | None = None
    effective_date: str | None = None


@dataclass(frozen=True, slots=True)
class PackageInventoryConfig:
    """Region-specific files explicitly exempted from eCTD4-069 inventory findings."""

    status: str
    allowed_files: tuple[str, ...]
    source_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ValidationProfile:
    profile_id: str
    name: str
    authority: str
    ectd_version: str
    module_1_version: str
    description: str
    sources: dict[str, dict[str, str]]
    rules: tuple[ProfileRule, ...]
    package_inventory: PackageInventoryConfig


_ALLOWED_STATUSES = {"implemented_generic", "implemented_independent_precheck", "partial_infrastructure", "partial", "planned", "not_implemented", "reference_only"}


@dataclass(frozen=True, slots=True)
class SourceArtifactVerification:
    """Local comparison of a profile source fingerprint with an artifact."""

    source_id: str
    status: str
    expected_sha256: str | None
    actual_sha256: str | None
    artifact_name: str | None


def verify_profile_source_artifact(
    profile: ValidationProfile,
    source_id: str,
    artifact_path: str | Path,
) -> SourceArtifactVerification:
    """Hash a local source artifact and compare it with the profile's pinned digest.

    Symlinks and non-regular files are rejected. The function never downloads
    remote URLs and never treats an absent expected digest as a verified match.
    """
    source = profile.sources.get(source_id)
    if source is None:
        raise KeyError(f"Unknown profile source ID: {source_id}")

    path = Path(artifact_path)
    artifact_name = source.get("artifact_name")
    expected = source.get("artifact_sha256")
    if path.is_symlink():
        return SourceArtifactVerification(source_id, "unsafe_path", expected, None, artifact_name)
    try:
        if not path.is_file():
            return SourceArtifactVerification(source_id, "missing_file", expected, None, artifact_name)
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        actual = digest.hexdigest()
    except OSError:
        return SourceArtifactVerification(source_id, "missing_file", expected, None, artifact_name)

    if expected is None:
        status = "fingerprint_not_configured"
    elif actual == expected:
        status = "matched"
    else:
        status = "mismatch"
    return SourceArtifactVerification(source_id, status, expected, actual, artifact_name)


def load_profile(path: str | Path) -> ValidationProfile:
    """Load a profile YAML file and reject incomplete or unsafe structures."""
    profile_path = Path(path)
    try:
        raw: Any = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ValueError(f"Could not load validation profile: {exc}") from exc
    except ValueError as exc:
        raise ValueError(f"effective_date for profile rules must be an ISO date: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError("Profile document must contain a YAML mapping.")

    required = ("profile_id", "name", "authority", "ectd_version",
                "module_1_version", "description", "sources", "rules")
    missing = [key for key in required if key not in raw]
    if missing:
        raise ValueError(f"Profile is missing required fields: {', '.join(missing)}")

    sources = raw["sources"]
    rules_data = raw["rules"]
    if not isinstance(sources, dict) or not isinstance(rules_data, list):
        raise ValueError("Profile sources must be a mapping and rules must be a list.")

    normalized_sources: dict[str, dict[str, str]] = {}
    for source_id, source in sources.items():
        if not isinstance(source_id, str) or not isinstance(source, dict):
            raise ValueError("Each source must be a named mapping.")
        if not all(isinstance(source.get(key), str) and source[key].strip()
                   for key in ("title", "version", "url")):
            raise ValueError(f"Source {source_id!r} requires title, version, and url.")
        release_status = source.get("release_status", "unknown")
        if release_status not in {"final", "draft", "pilot", "withdrawn", "unknown"}:
            raise ValueError(
                f"Source {source_id!r} release_status must be final, draft, pilot, withdrawn, or unknown."
            )

        normalized_source = {
            "title": source["title"],
            "version": source["version"],
            "url": source["url"],
            "release_status": release_status,
        }
        for date_field in ("published_date", "effective_date", "retrieved_date"):
            date_value = source.get(date_field)
            if date_value is not None:
                if not isinstance(date_value, str):
                    raise ValueError(f"Source {source_id!r} {date_field} must be an ISO date string.")
                try:
                    date.fromisoformat(date_value)
                except ValueError as exc:
                    raise ValueError(
                        f"Source {source_id!r} {date_field} must be an ISO date."
                    ) from exc
                normalized_source[date_field] = date_value

        artifact_name = source.get("artifact_name")
        if artifact_name is not None:
            if (not isinstance(artifact_name, str) or not artifact_name.strip()
                    or Path(artifact_name).name != artifact_name or "/" in artifact_name or "\\" in artifact_name):
                raise ValueError(f"Source {source_id!r} artifact_name must be a filename, not a path.")
            normalized_source["artifact_name"] = artifact_name

        artifact_sha256 = source.get("artifact_sha256")
        if artifact_sha256 is not None:
            if not isinstance(artifact_sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", artifact_sha256):
                raise ValueError(f"Source {source_id!r} artifact_sha256 must be 64 hexadecimal characters.")
            normalized_source["artifact_sha256"] = artifact_sha256.lower()

        normalized_sources[source_id] = normalized_source

    inventory_data = raw.get("package_inventory", {"status": "not_configured", "allowed_files": []})
    if not isinstance(inventory_data, dict):
        raise ValueError("package_inventory must be a mapping.")
    inventory_status = inventory_data.get("status")
    allowed_files_data = inventory_data.get("allowed_files")
    if inventory_status not in {"not_configured", "configured"}:
        raise ValueError("package_inventory.status must be 'not_configured' or 'configured'.")
    if not isinstance(allowed_files_data, list) or any(
        not isinstance(item, str) or not item.strip() for item in allowed_files_data
    ):
        raise ValueError("package_inventory.allowed_files must be a list of non-empty relative paths.")
    inventory_source_ids = inventory_data.get("source_ids", [])
    if not isinstance(inventory_source_ids, list) or any(
        not isinstance(source_id, str) or source_id not in normalized_sources
        for source_id in inventory_source_ids
    ):
        raise ValueError("package_inventory.source_ids must reference declared profile sources.")
    if len(set(inventory_source_ids)) != len(inventory_source_ids):
        raise ValueError("package_inventory.source_ids must not contain duplicates.")

    normalized_allowed_files: list[str] = []
    for item in allowed_files_data:
        candidate = Path(item)
        if candidate.is_absolute() or "\\" in item or any(part == ".." for part in candidate.parts) or candidate.as_posix() in {"", "."}:
            raise ValueError(f"Unsafe package inventory allow-list path: {item!r}")
        normalized = candidate.as_posix()
        if normalized in normalized_allowed_files:
            raise ValueError(f"Duplicate package inventory allow-list path: {normalized!r}")
        normalized_allowed_files.append(normalized)
    if inventory_status == "configured" and not normalized_allowed_files:
        raise ValueError("A configured package inventory must contain at least one allowed file.")
    if inventory_status == "configured" and not inventory_source_ids:
        raise ValueError("A configured package inventory must cite at least one declared source.")
    if inventory_status == "not_configured" and normalized_allowed_files:
        raise ValueError("A not_configured package inventory must not contain allowed files.")

    rules: list[ProfileRule] = []
    seen_ids: set[str] = set()
    for item in rules_data:
        if not isinstance(item, dict):
            raise ValueError("Each profile rule must be a mapping.")
        fields = ("rule_id", "title", "status", "regulatory_criterion",
                  "description", "source_ids")
        if any(field not in item for field in fields):
            raise ValueError("Each profile rule requires rule_id, title, status, "
                             "regulatory_criterion, description, and source_ids.")
        rule_id = item["rule_id"]
        if not isinstance(rule_id, str) or not rule_id.strip() or rule_id in seen_ids:
            raise ValueError("Rule IDs must be non-empty and unique within a profile.")
        if item["status"] not in _ALLOWED_STATUSES:
            raise ValueError(f"Unsupported status for rule {rule_id}: {item['status']!r}")
        if not isinstance(item["regulatory_criterion"], bool):
            raise ValueError(f"regulatory_criterion for {rule_id} must be boolean.")
        regulatory_severity = item.get("regulatory_severity")
        if regulatory_severity is not None:
            if not item["regulatory_criterion"]:
                raise ValueError(f"Generic rule {rule_id} cannot declare regulatory_severity.")
            if regulatory_severity not in {"High Error", "Warning", "Medium"}:
                raise ValueError(f"Unsupported regulatory severity for {rule_id}: {regulatory_severity!r}")
        effective_date = item.get("effective_date")
        if effective_date is not None:
            if not isinstance(effective_date, str):
                raise ValueError(f"effective_date for {rule_id} must be an ISO date string.")
            try:
                date.fromisoformat(effective_date)
            except ValueError as exc:
                raise ValueError(
                    f"effective_date for {rule_id} must be an ISO date."
                ) from exc
        source_ids = item["source_ids"]
        if not isinstance(source_ids, list) or any(
            source_id not in normalized_sources for source_id in source_ids
        ):
            raise ValueError(f"Rule {rule_id} references an unknown source.")
        if not isinstance(item["title"], str) or not isinstance(item["description"], str):
            raise ValueError(f"Rule {rule_id} title and description must be text.")
        seen_ids.add(rule_id)
        executable_rule = item.get("executable_rule")
        if executable_rule is not None:
            from .regression_lab import validate_executable_rule
            executable_errors = validate_executable_rule(executable_rule)
            if executable_errors:
                raise ValueError(f"Executable rule {rule_id} is invalid: {'; '.join(executable_errors)}")
            if executable_rule.get("rule_id", rule_id) != rule_id:
                raise ValueError(f"Executable rule ID does not match profile rule {rule_id}.")
        rules.append(ProfileRule(
            rule_id=rule_id,
            title=item["title"],
            status=item["status"],
            regulatory_criterion=item["regulatory_criterion"],
            description=item["description"],
            source_ids=tuple(source_ids),
            executable_rule=executable_rule,
            regulatory_severity=regulatory_severity,
            effective_date=effective_date,
        ))

    for field in ("profile_id", "name", "authority", "ectd_version",
                  "module_1_version", "description"):
        if not isinstance(raw[field], str) or not raw[field].strip():
            raise ValueError(f"Profile field {field!r} must be non-empty text.")

    return ValidationProfile(
        profile_id=raw["profile_id"],
        name=raw["name"],
        authority=raw["authority"],
        ectd_version=raw["ectd_version"],
        module_1_version=raw["module_1_version"],
        description=raw["description"],
        sources=normalized_sources,
        rules=tuple(rules),
        package_inventory=PackageInventoryConfig(
            status=inventory_status,
            allowed_files=tuple(normalized_allowed_files),
            source_ids=tuple(inventory_source_ids),
        ),
    )
