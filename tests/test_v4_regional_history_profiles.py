from dataclasses import replace

import pytest

from open_ectd_validator.v4.regional_history_profiles import (
    BUILTIN_V4_REGIONAL_HISTORY_PROFILES,
    V4RegionalHistoryProfile,
    V4RegionalHistoryProfileRegistry,
    build_v4_registered_history_scope,
    resolve_v4_regional_history_profile,
)
from open_ectd_validator.v4.regional_history_scope import (
    V4HistoryPopulation,
    evaluate_v4_regional_history_scope,
)


ATTESTATION = (
    "I reviewed the selected history and attest that all supplied messages "
    "belong to the exact applicant-submission series for this profile."
)


@pytest.mark.parametrize(
    ("profile_id", "expected_scope"),
    [
        ("FDA-ECTD-4.0-REGIONAL-IG-1.9", "FDA eCTD v4.0 applicant submissions"),
        ("PMDA-JP-ECTD-4.0-IG-1.6.0", "Japan applicant-to-authority"),
        ("EU-ECTD-4.0-CP-PRACTICAL-GUIDANCE-1.0", "EU Centralised Procedure"),
    ],
)
def test_builtin_profiles_are_exact_and_narrowly_scoped(profile_id, expected_scope):
    profile = resolve_v4_regional_history_profile(profile_id)
    assert profile is not None
    assert expected_scope in profile.procedure_scope
    assert profile.population is V4HistoryPopulation.APPLICANT_ONLY
    assert profile.review_status == "reviewed"
    assert profile.approved_for_scope_gate
    assert profile.source_url.startswith("https://")


def test_unknown_profile_fails_closed():
    scope = build_v4_registered_history_scope(
        "EU-ECTD-4.0-MRP-UNREVIEWED",
        operator_attestation=ATTESTATION,
    )
    decision = evaluate_v4_regional_history_scope(scope)
    assert not decision.permitted
    assert decision.status == "blocked_missing_profile_scope"


def test_registry_rejects_duplicate_profile_ids():
    profile = BUILTIN_V4_REGIONAL_HISTORY_PROFILES.get("FDA-ECTD-4.0-REGIONAL-IG-1.9")
    with pytest.raises(ValueError, match="Duplicate"):
        V4RegionalHistoryProfileRegistry((profile, profile))


def test_registry_rejects_approved_two_way_profile():
    base = BUILTIN_V4_REGIONAL_HISTORY_PROFILES.get("FDA-ECTD-4.0-REGIONAL-IG-1.9")
    with pytest.raises(ValueError, match="Two-way"):
        two_way = replace(
            base,
            profile_id="UNVERIFIED-TWO-WAY",
            population=V4HistoryPopulation.TWO_WAY,
        )
        V4RegionalHistoryProfileRegistry((two_way,))


def test_unapproved_or_unreviewed_profile_cannot_open_gate():
    base = BUILTIN_V4_REGIONAL_HISTORY_PROFILES.get("FDA-ECTD-4.0-REGIONAL-IG-1.9")
    for profile in (
        replace(base, profile_id="DRAFT", review_status="draft", approved_for_scope_gate=False),
        replace(base, profile_id="UNAPPROVED", approved_for_scope_gate=False),
    ):
        registry = V4RegionalHistoryProfileRegistry((profile,))
        scope = build_v4_registered_history_scope(
            profile.profile_id,
            operator_attestation=ATTESTATION,
            registry=registry,
        )
        decision = evaluate_v4_regional_history_scope(scope)
        assert not decision.permitted
        assert decision.status == "blocked_unverified_profile_scope"


def test_registered_profile_still_requires_operator_population_attestation():
    scope = build_v4_registered_history_scope(
        "FDA-ECTD-4.0-REGIONAL-IG-1.9",
        operator_attestation=" ",
    )
    decision = evaluate_v4_regional_history_scope(scope)
    assert not decision.permitted
    assert decision.status == "blocked_missing_population_attestation"


def test_eu_profile_is_not_a_wildcard_for_other_procedures():
    assert resolve_v4_regional_history_profile("EU-ECTD-4.0-MRP") is None
    assert resolve_v4_regional_history_profile("EU-ECTD-4.0-DCP") is None
    assert resolve_v4_regional_history_profile("EU-ECTD-4.0-NP") is None


def test_registry_lookup_is_exact_not_case_insensitive():
    assert resolve_v4_regional_history_profile(
        "fda-ectd-4.0-regional-ig-1.9"
    ) is None



def test_profile_rejects_untyped_population_values():
    base = BUILTIN_V4_REGIONAL_HISTORY_PROFILES.get("FDA-ECTD-4.0-REGIONAL-IG-1.9")
    with pytest.raises(ValueError, match="V4HistoryPopulation"):
        replace(base, population="applicant_only")
