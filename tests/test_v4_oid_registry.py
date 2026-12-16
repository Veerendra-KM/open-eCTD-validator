from __future__ import annotations

import pytest

from open_ectd_validator.v4.controlled_vocabulary import Vocabulary
from open_ectd_validator.v4.oid_registry import (
    OIDRegistration,
    OIDRegistry,
    compare_vocabularies,
)


def _registration(**overrides) -> OIDRegistration:
    values = {
        "authority": "PMDA",
        "region": "JP",
        "vocabulary_id": "jp-submission-type",
        "version": "2026-11",
        "oid": "2.16.840.1.113883.3.999.1",
        "source_name": "JP_OID_Listing_261112.xlsx",
        "source_version": "2026-11-12",
        "source_sha256": "a" * 64,
    }
    values.update(overrides)
    return OIDRegistration(**values)


def test_oid_registry_resolves_exact_authority_region_vocabulary_and_version() -> None:
    registry = OIDRegistry([_registration()])

    assert registry.get("pmda", "jp", "jp-submission-type", "2026-11") == _registration()
    assert registry.get("PMDA", "JP", "jp-submission-type", "2025-11") is None
    assert registry.get("FDA", "US", "jp-submission-type", "2026-11") is None


def test_oid_registry_returns_all_matches_without_implicit_precedence() -> None:
    first = _registration()
    second = _registration(authority="EMA", region="EU")
    registry = OIDRegistry([first, second])

    assert registry.find_oid(first.oid) == (first, second)


def test_oid_registry_rejects_duplicate_release_registration() -> None:
    with pytest.raises(ValueError, match="Duplicate OID registration"):
        OIDRegistry([_registration(), _registration()])


@pytest.mark.parametrize("oid", ["", "abc", ".1.2", "1.2.", "1..2", "1.2.a", "1", "3.1", "1.40", "1.02"])
def test_oid_registration_rejects_invalid_dotted_decimal_oid(oid: str) -> None:
    with pytest.raises(ValueError, match="OID"):
        _registration(oid=oid)


def test_oid_registration_requires_explicit_identity_and_version() -> None:
    with pytest.raises(ValueError, match="authority"):
        _registration(authority=" ")
    with pytest.raises(ValueError, match="version"):
        _registration(version=" ")


def test_comparison_reports_added_removed_label_and_status_changes() -> None:
    before = Vocabulary(
        "jp-submission-type", "2025-11",
        frozenset({"KEEP", "RETIRE", "RELABEL", "STATUS"}),
        labels={"KEEP": "Keep", "RETIRE": "Old", "RELABEL": "Old label", "STATUS": "Status"},
        statuses={"KEEP": "Active", "RETIRE": "Active", "STATUS": "Active"},
    )
    after = Vocabulary(
        "jp-submission-type", "2026-11",
        frozenset({"KEEP", "ADD", "RELABEL", "STATUS"}),
        labels={"KEEP": "Keep", "ADD": "New", "RELABEL": "New label", "STATUS": "Status"},
        statuses={"KEEP": "Active", "ADD": "Active", "STATUS": "Retired"},
    )

    result = compare_vocabularies(
        before, after,
        before_oid="1.2.3", after_oid="1.2.3",
    )

    assert [(item.change_type, item.code) for item in result.changes] == [
        ("added", "ADD"),
        ("removed", "RETIRE"),
        ("modified", "RELABEL"),
        ("status_changed", "STATUS"),
    ]
    assert result.added[0].after_label == "New"
    assert result.removed[0].before_status == "Active"
    assert result.modified[0].before_label == "Old label"
    assert result.status_changed[0].after_status == "Retired"
    assert result.oid_changed is False


def test_comparison_flags_oid_change_and_preserves_release_identity() -> None:
    before = Vocabulary("example", "1", frozenset({"A"}))
    after = Vocabulary("example", "2", frozenset({"A"}))

    result = compare_vocabularies(
        before, after, before_oid="1.2.3", after_oid="1.2.4"
    )

    assert result.vocabulary_id == "example"
    assert result.before_version == "1"
    assert result.after_version == "2"
    assert result.oid_changed is True
    assert result.changes == ()


def test_comparison_rejects_different_vocabulary_ids() -> None:
    with pytest.raises(ValueError, match="different vocabulary IDs"):
        compare_vocabularies(
            Vocabulary("one", "1", frozenset({"A"})),
            Vocabulary("two", "1", frozenset({"A"})),
        )


def test_registry_preserves_source_provenance_without_claiming_checksum_validity() -> None:
    registration = _registration()
    resolved = OIDRegistry([registration]).get(
        "PMDA", "JP", "jp-submission-type", "2026-11"
    )

    assert resolved is not None
    assert resolved.source_name == "JP_OID_Listing_261112.xlsx"
    assert resolved.source_version == "2026-11-12"
    assert resolved.source_sha256 == "a" * 64


def test_oid_registry_reports_same_track_oid_identity_conflicts() -> None:
    first = _registration()
    conflicting = _registration(vocabulary_id="jp-product-category")
    cross_authority = _registration(authority="EMA", region="EU", vocabulary_id="eu-example")
    registry = OIDRegistry([first, conflicting, cross_authority])

    assert registry.conflicts() == ((
        "pmda", "jp", "2026-11", first.oid,
        ("jp-product-category", "jp-submission-type"),
    ),)


def test_load_oid_registry_reads_explicit_yaml_and_provenance(tmp_path) -> None:
    from open_ectd_validator.v4.oid_registry import load_oid_registry

    source = tmp_path / "oids.yaml"
    source.write_text(
        """registrations:
  - authority: PMDA
    region: JP
    vocabulary_id: jp-submission-type
    version: "2026-11"
    oid: "2.16.840.1.113883.3.999.1"
    source_name: JP_OID_Listing_261112.xlsx
    source_version: "2026-11-12"
    source_sha256: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
""",
        encoding="utf-8",
    )

    registry = load_oid_registry(str(source))
    registration = registry.get("PMDA", "JP", "jp-submission-type", "2026-11")

    assert registration is not None
    assert registration.oid == "2.16.840.1.113883.3.999.1"
    assert registration.source_name == "JP_OID_Listing_261112.xlsx"
    assert registration.source_version == "2026-11-12"


@pytest.mark.parametrize(
    "contents",
    [
        "registrations: []",
        "registrations:\n  - authority: PMDA\n    region: JP\n",
        "not: [valid: yaml",
    ],
)
def test_load_oid_registry_rejects_missing_or_invalid_registry_data(
    tmp_path, contents: str
) -> None:
    from open_ectd_validator.v4.oid_registry import load_oid_registry

    source = tmp_path / "invalid.yaml"
    source.write_text(contents, encoding="utf-8")

    with pytest.raises(ValueError):
        load_oid_registry(str(source))


def test_oid_registration_rejects_malformed_source_fingerprint() -> None:
    with pytest.raises(ValueError, match="source_sha256"):
        _registration(source_sha256="not-a-sha256")


def test_checked_in_ich_oid_registry_contains_only_declared_entries() -> None:
    from pathlib import Path

    from open_ectd_validator.v4.oid_registry import load_oid_registry

    path = Path(__file__).parents[1] / "profiles" / "ectd_v4_0_oid_registry.yaml"
    registry = load_oid_registry(str(path))

    context_of_use = registry.get("ICH", "GLOBAL", "ich-context-of-use", "6")
    keyword_type = registry.get("ICH", "GLOBAL", "ich-keyword-definition-type", "4")

    assert context_of_use is not None
    assert context_of_use.oid == "2.16.840.1.113883.3.989.2.2.1.1.6"
    assert keyword_type is not None
    assert keyword_type.oid == "2.16.840.1.113883.3.989.2.2.1.5.4"
    assert registry.conflicts() == ()
