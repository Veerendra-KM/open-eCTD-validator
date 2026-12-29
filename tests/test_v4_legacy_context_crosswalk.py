from hashlib import sha256

from open_ectd_validator.v4 import (
    V3LegacyContextEquivalenceEvidence,
    evaluate_legacy_context_equivalence,
)


def evidence(**overrides):
    values = dict(
        application_id="APP-1",
        leaf_id="leaf-7",
        context_of_use_code="study-report",
        context_of_use_code_system="1.2.3",
        keyword_codes=(("9.8.7", "final"), ("9.8.8", "clinical")),
        source_evidence_ref="crosswalk.xlsx#row-14",
        source_evidence_sha256=sha256(b"reviewed crosswalk source").hexdigest(),
        source_evidence_bytes=b"reviewed crosswalk source",
        reviewer_id="reviewer-1",
        review_decision_id="decision-14",
        review_decision="accepted",
    )
    values.update(overrides)
    return V3LegacyContextEquivalenceEvidence(**values)


def evaluate(records, **overrides):
    args = dict(
        application_id="APP-1",
        leaf_id="leaf-7",
        current_code="study-report",
        current_code_system="1.2.3",
        current_keywords={"9.8.7|final": "final", "9.8.8|clinical": "clinical"},
        crosswalks=records,
    )
    args.update(overrides)
    return evaluate_legacy_context_equivalence(**args)


def test_exact_code_system_and_complete_keyword_combination_matches():
    result = evaluate((evidence(),))
    assert result.status == "matched"


def test_verified_code_or_keyword_mismatch_is_not_a_match():
    result = evaluate(
        (evidence(),),
        current_keywords={"9.8.7|final": "final"},
    )
    assert result.status == "mismatch"


def test_missing_crosswalk_is_unverified():
    assert evaluate(()).status == "unverified"


def test_duplicate_crosswalk_records_fail_closed():
    assert evaluate((evidence(), evidence())).status == "conflict"


def test_wrong_application_is_unverified():
    assert evaluate((evidence(application_id="APP-2"),)).status == "unverified"


def test_unaccepted_or_bad_digest_is_unverified():
    assert evaluate((evidence(review_decision="rejected"),)).status == "unverified"
    assert evaluate((evidence(source_evidence_sha256="not-a-digest"),)).status == "unverified"
    assert evaluate((evidence(source_evidence_bytes=b"tampered"),)).status == "unverified"


def test_missing_current_code_is_unverified():
    assert evaluate((evidence(),), current_code=None).status == "unverified"



def test_crosswalk_types_are_exported_from_v4_package():
    from open_ectd_validator.v4 import V3LegacyContextEquivalenceResult

    assert V3LegacyContextEquivalenceResult(
        status="matched", reason="test"
    ).status == "matched"


def test_malformed_evidence_fields_fail_closed_without_raising():
    assert evaluate((evidence(context_of_use_code=None),)).status == "unverified"
    assert evaluate((evidence(keyword_codes=((None, "final"),)),)).status == "unverified"
    assert evaluate((evidence(keyword_codes=(("9.8.7",),)),)).status == "unverified"


def test_malformed_current_keyword_entries_are_unverified():
    assert evaluate(
        (evidence(),), current_keywords={"missing-separator": "final"}
    ).status == "unverified"
    assert evaluate(
        (evidence(),), current_keywords={"9.8.7|final": None}
    ).status == "unverified"


def test_unsupported_crosswalk_record_type_is_unverified():
    assert evaluate((object(),)).status == "unverified"


def test_repeated_keyword_pairs_preserve_multiplicity():
    repeated = evidence(keyword_codes=(("9.8.7", "final"), ("9.8.7", "final")))
    result = evaluate(
        (repeated,),
        current_keyword_pairs=(("final", "9.8.7"), ("final", "9.8.7")),
    )
    assert result.status == "matched"


def test_repeated_keyword_pair_multiplicity_mismatch_is_not_a_match():
    repeated = evidence(keyword_codes=(("9.8.7", "final"), ("9.8.7", "final")))
    result = evaluate(
        (repeated,),
        current_keyword_pairs=(("final", "9.8.7"),),
    )
    assert result.status == "mismatch"


def test_ordered_pair_input_is_preferred_to_lossy_legacy_mapping():
    result = evaluate(
        (evidence(),),
        current_keywords={"9.8.7|final": "final"},
        current_keyword_pairs=(("final", "9.8.7"), ("clinical", "9.8.8")),
    )
    assert result.status == "matched"