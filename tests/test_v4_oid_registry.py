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


@pytest.mark.parametrize("oid", ["", "abc", ".1.2", "1.2.", "1..2", "1.2.a"])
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
