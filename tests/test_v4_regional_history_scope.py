from open_ectd_validator.v4.regional_history_scope import (
    V4HistoryPopulation,
    V4RegionalHistoryScope,
    evaluate_v4_regional_history_scope,
)


def _scope(**overrides):
    values = dict(
        profile_id="EU-ECTD-4.0",
        authority="EMA",
        procedure_scope="Centralised Procedure applicant submissions",
        population=V4HistoryPopulation.APPLICANT_ONLY,
        profile_scope_verified=True,
        source_references=("EU Practical Guidance v1.0, section 1",),
        operator_attestation=(
            "I reviewed the selected history and attest that all supplied "
            "messages belong to this profile's applicant-submission series."
        ),
    )
    values.update(overrides)
    return V4RegionalHistoryScope(**values)


def test_verified_applicant_only_profile_scope_is_permitted():
    decision = evaluate_v4_regional_history_scope(_scope())
    assert decision.permitted
    assert decision.status == "permitted_applicant_only"
    assert decision.profile_id == "EU-ECTD-4.0"


def test_unverified_profile_scope_is_withheld():
    decision = evaluate_v4_regional_history_scope(
        _scope(profile_scope_verified=False)
    )
    assert not decision.permitted
    assert decision.status == "blocked_unverified_profile_scope"


def test_missing_regional_source_is_withheld():
    decision = evaluate_v4_regional_history_scope(_scope(source_references=()))
    assert not decision.permitted
    assert decision.status == "blocked_missing_source_evidence"


def test_missing_operator_population_attestation_is_withheld():
    decision = evaluate_v4_regional_history_scope(_scope(operator_attestation=" "))
    assert not decision.permitted
    assert decision.status == "blocked_missing_population_attestation"


def test_unknown_population_is_withheld():
    decision = evaluate_v4_regional_history_scope(
        _scope(population=V4HistoryPopulation.UNKNOWN)
    )
    assert not decision.permitted
    assert decision.status == "blocked_unknown_population"


def test_two_way_history_without_sender_partition_is_withheld():
    decision = evaluate_v4_regional_history_scope(
        _scope(population=V4HistoryPopulation.TWO_WAY)
    )
    assert not decision.permitted
    assert decision.status == "blocked_missing_sender_partition"


def test_declared_sender_field_without_source_is_withheld():
    decision = evaluate_v4_regional_history_scope(
        _scope(
            population=V4HistoryPopulation.TWO_WAY,
            sender_partition_field="senderParty",
        )
    )
    assert not decision.permitted
    assert decision.status == "blocked_missing_sender_partition_source"


def test_sender_field_and_source_do_not_bypass_mapping_verification():
    decision = evaluate_v4_regional_history_scope(
        _scope(
            population=V4HistoryPopulation.TWO_WAY,
            sender_partition_field="senderParty",
            sender_partition_source="Regional guide section 8.1",
        )
    )
    assert not decision.permitted
    assert decision.status == "blocked_unverified_sender_mapping"


def test_missing_profile_identity_is_withheld():
    decision = evaluate_v4_regional_history_scope(_scope(profile_id=" "))
    assert not decision.permitted
    assert decision.status == "blocked_missing_profile_scope"
