from pathlib import Path

from open_ectd_validator.rule_engine import RuleHandlerOutcome
from open_ectd_validator.v4.fda_activity_rules import (
    evaluate_fda_v4_criterion_560,
    evaluate_fda_v4_criterion_561,
    evaluate_fda_v4_criterion_563,
    evaluate_fda_forward_compatibility_legacy_alias,
)
from open_ectd_validator.v4.models import V4Identifier
from open_ectd_validator.v4.submission_activity import (
    V4ActivityDeclaration,
    V4SubmissionActivity,
    V4SubmissionActivityProjection,
)

ACTIVITY = "20b45e49-a226-4bd4-a716-bb54eba3b0ed"
SUBMISSION_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
UNIT_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.13.2"


def _projection(declarations, *, evaluable=True):
    activity = V4SubmissionActivity(
        application_id="app-root#123456",
        identifiers=(V4Identifier(ACTIVITY),),
        sequence_numbers=tuple(sorted({item.sequence_number for item in declarations})),
        message_ids=tuple(sorted({item.message_id for item in declarations})),
        submission_types=tuple(sorted({
            (item.submission_type_code, item.submission_type_code_system)
            for item in declarations
        })),
        declarations=tuple(declarations),
    )
    return V4SubmissionActivityProjection(
        application_id="app-root#123456",
        activities=(activity,),
        issues=(),
        history_contiguous=evaluable,
        admitted_history_complete=True,
    )


def _declaration(sequence, *, message=None, submission_type="type-a",
                 unit_type="us_submission_unit_type_1", identifiers=()):
    return V4ActivityDeclaration(
        sequence_number=sequence,
        message_id=message or f"message-{sequence}",
        source_xml=f"/submission/{sequence}/submissionunit.xml",
        submission_type_code=submission_type,
        submission_type_code_system=SUBMISSION_OID,
        submission_unit_type_code=unit_type,
        submission_unit_type_code_system=UNIT_OID,
        submission_identifiers=tuple(identifiers),
    )


def test_fda_560_projection_warns_for_repeated_one_time_type(tmp_path):
    result = evaluate_fda_v4_criterion_560(
        tmp_path, _projection([_declaration(1), _declaration(2)])
    )
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-560"
    assert result[0].severity == "WARNING"
    assert result[0].path == str(Path("/submission/2/submissionunit.xml"))


def test_fda_560_projection_tracks_each_one_time_type_independently(tmp_path):
    declarations = [
        _declaration(1, unit_type="us_submission_unit_type_1"),
        _declaration(2, unit_type="us_submission_unit_type_3"),
        _declaration(3, unit_type="us_submission_unit_type_3"),
    ]
    result = evaluate_fda_v4_criterion_560(tmp_path, _projection(declarations))
    assert len(result) == 1
    assert "Application" in result[0].message


def test_fda_560_projection_fails_closed_for_grouped_same_activity_message(tmp_path):
    declarations = [
        _declaration(1, message="grouped", unit_type="us_submission_unit_type_1"),
        _declaration(1, message="grouped", submission_type="type-b",
                     unit_type="us_submission_unit_type_1"),
    ]
    result = evaluate_fda_v4_criterion_560(tmp_path, _projection(declarations))
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_561_projection_reports_submission_type_change(tmp_path):
    declarations = [
        _declaration(1, submission_type="type-a"),
        _declaration(2, submission_type="type-b"),
    ]
    result = evaluate_fda_v4_criterion_561(tmp_path, _projection(declarations))
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-561"
    assert result[0].severity == "ERROR"


def test_fda_561_projection_requires_admitted_contiguous_history(tmp_path):
    projection = _projection([_declaration(1)], evaluable=False)
    result = evaluate_fda_v4_criterion_561(tmp_path, projection)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


LEGACY_CBER_OID = "2.16.840.1.113883.3.989.5.1.2.2.1.15.1"

def test_fda_forward_compatibility_alias_is_allowed_only_in_first_v4_declaration(tmp_path):
    declarations = [_declaration(1, identifiers=(V4Identifier(ACTIVITY), V4Identifier(LEGACY_CBER_OID, "0010"))), _declaration(2, identifiers=(V4Identifier(ACTIVITY),))]
    assert evaluate_fda_forward_compatibility_legacy_alias(tmp_path, _projection(declarations)) == []

def test_fda_forward_compatibility_alias_repeated_in_later_message_warns(tmp_path):
    alias = V4Identifier(LEGACY_CBER_OID, "0010")
    declarations = [_declaration(1, identifiers=(V4Identifier(ACTIVITY), alias)), _declaration(2, identifiers=(V4Identifier(ACTIVITY), alias))]
    result = evaluate_fda_forward_compatibility_legacy_alias(tmp_path, _projection(declarations))
    assert len(result) == 1 and result[0].rule_id == "FDA-FC-ALIAS-001" and result[0].severity == "WARNING"

def test_fda_forward_compatibility_alias_first_appears_after_first_v4_message_is_not_evaluable(tmp_path):
    declarations = [_declaration(1, identifiers=(V4Identifier(ACTIVITY),)), _declaration(2, identifiers=(V4Identifier(ACTIVITY), V4Identifier(LEGACY_CBER_OID, "0010")))]
    result = evaluate_fda_forward_compatibility_legacy_alias(tmp_path, _projection(declarations))
    assert isinstance(result, RuleHandlerOutcome) and result.status == "not_evaluable"


def test_fda_563_requires_same_uuid_on_every_submission_declaration(tmp_path):
    declarations = [
        _declaration(1, identifiers=(V4Identifier(ACTIVITY),)),
        _declaration(2, identifiers=(V4Identifier(ACTIVITY),)),
    ]
    assert evaluate_fda_v4_criterion_563(tmp_path, _projection(declarations)) == []


def test_fda_563_reports_declaration_missing_uuid_even_when_activity_has_uuid(tmp_path):
    legacy = V4Identifier(LEGACY_CBER_OID, "0010")
    declarations = [
        _declaration(1, identifiers=(V4Identifier(ACTIVITY), legacy)),
        _declaration(2, identifiers=(legacy,)),
    ]
    result = evaluate_fda_v4_criterion_563(tmp_path, _projection(declarations))
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-563"
    assert result[0].severity == "ERROR"
    assert "does not reference" in result[0].message


def test_fda_563_reports_uuid_mismatch_on_declaration(tmp_path):
    declarations = [
        _declaration(1, identifiers=(V4Identifier(ACTIVITY),)),
        _declaration(2, identifiers=(V4Identifier("22222222-2222-4222-8222-222222222222"),)),
    ]
    result = evaluate_fda_v4_criterion_563(tmp_path, _projection(declarations))
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-563"
    assert result[0].severity == "ERROR"
    assert "not the activity UUID" in result[0].message


def test_fda_563_fails_closed_when_declaration_contains_multiple_uuids(tmp_path):
    declarations = [
        _declaration(1, identifiers=(V4Identifier(ACTIVITY),)),
        _declaration(2, identifiers=(
            V4Identifier(ACTIVITY),
            V4Identifier("22222222-2222-4222-8222-222222222222"),
        )),
    ]
    result = evaluate_fda_v4_criterion_563(tmp_path, _projection(declarations))
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
