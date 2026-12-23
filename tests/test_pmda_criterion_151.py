from pathlib import Path
from types import SimpleNamespace

from lxml import etree

from open_ectd_validator.v4.models import (
    V4ContextOfUse, V4DocumentReference, V4Message, V4SubmissionUnit,
)
from open_ectd_validator.v4.pmda_criterion_151 import evaluate_pmda_criterion_151
from open_ectd_validator.v4.message_parser import _context_records


def _message(application="app-1", sequence=1, path="m5/datasets/STUDY-1/data.xpt"):
    context = V4ContextOfUse(
        context_of_use_id=f"cou-{sequence}",
        document_reference_id=f"doc-{sequence}",
        code="ich_5.3.5.1",
        code_system="2.16.840.1.113883.3.989.2.2.1.1.6",
        keywords={},
    )
    document = V4DocumentReference(
        document_id=f"doc-{sequence}",
        file_path=Path(path),
    )
    return V4Message(
        message_id=f"message-{sequence}",
        application_id=application,
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{sequence}",
            sequence_number=sequence,
            context_of_use=(context,),
            document_references=(document,),
        ),
    )


def _ich_package():
    return SimpleNamespace(keyword_type_by_oid={}, keyword_type_by_code={})


def test_type_b_defers_missing_csr_without_failure():
    result = evaluate_pmda_criterion_151(
        [_message()], _ich_package(), ectd_type="b", history_complete=True
    )
    assert result.status == "deferred"
    assert "Type b" in result.message


def test_mixed_application_history_is_not_evaluable():
    result = evaluate_pmda_criterion_151(
        [_message("app-1"), _message("app-2", 2)],
        _ich_package(), ectd_type="c", history_complete=True,
    )
    assert result.status == "not_evaluable"
    assert "one identified application" in result.message


def test_incomplete_history_never_passes():
    result = evaluate_pmda_criterion_151(
        [_message()], _ich_package(), ectd_type="c", history_complete=False
    )
    assert result.status == "not_evaluable"
    assert "not established as complete" in result.message


def test_data_context_is_detected_but_missing_csr_is_not_passed():
    result = evaluate_pmda_criterion_151(
        [_message()], _ich_package(), ectd_type="c", history_complete=True
    )
    assert result.status == "not_evaluable"
    assert result.evaluated_data_contexts == 1
    assert "CSR CoU classification" in result.message
    assert result.evidence == ("sequence=1;context=cou-1",)


def test_non_dataset_document_does_not_count_as_electronic_study_data():
    result = evaluate_pmda_criterion_151(
        [_message(path="m5/clinical-study-reports/report.pdf")],
        _ich_package(), ectd_type="c", history_complete=True,
    )
    assert result.status == "not_evaluable"
    assert result.evaluated_data_contexts == 0
    assert "No electronic study-data" in result.message


def test_context_parser_preserves_repeated_keyword_pairs_in_source_order():
    unit = etree.fromstring(b"""
    <submissionUnit xmlns="urn:example">
      <component><contextOfUse>
        <id root="cou-1"/>
        <referencedBy>
          <keyword><code code="STUDY-1" codeSystem="1.2.3"/></keyword>
          <keyword><code code="STUDY-1" codeSystem="1.2.3"/></keyword>
          <keyword><code code="IND-1" codeSystem="9.8.7"/></keyword>
        </referencedBy>
      </contextOfUse></component>
    </submissionUnit>
    """)
    context = _context_records(unit)[0]
    assert context.keyword_pairs == (
        ("STUDY-1", "1.2.3"),
        ("STUDY-1", "1.2.3"),
        ("IND-1", "9.8.7"),
    )
    assert len(context.keywords) == 2


def test_sender_keyword_type_requires_authoritative_ich_code_system():
    from open_ectd_validator.v4.models import V4KeywordDefinition, V4KeywordValue
    from open_ectd_validator.v4.pmda_criterion_151 import _sender_keyword_types

    message = _message()
    message = V4Message(
        message_id=message.message_id,
        application_id=message.application_id,
        submission_unit=message.submission_unit,
        keyword_definitions=(
            V4KeywordDefinition(
                code="ich_keyword_type_1",
                code_system="9.9.9",
                values=(V4KeywordValue(code="IND-1", code_system="1.2.3"),),
            ),
        ),
    )
    package = SimpleNamespace(
        keyword_type_by_oid={},
        keyword_type_by_code={"ich_keyword_type_1": "ich_keyword_type_1"},
        vocabularies=(
            SimpleNamespace(
                vocabulary_id="ich-keyword-definition-type",
                code_system_oid="1.2.3",
            ),
        ),
    )
    resolved, ambiguous, unresolved = _sender_keyword_types((message,), package)
    assert resolved == {}
    assert ambiguous is False
    assert unresolved is True


def test_sender_keyword_type_resolves_only_with_loaded_ich_code_system():
    from open_ectd_validator.v4.models import V4KeywordDefinition, V4KeywordValue
    from open_ectd_validator.v4.pmda_criterion_151 import _sender_keyword_types

    message = _message()
    message = V4Message(
        message_id=message.message_id,
        application_id=message.application_id,
        submission_unit=message.submission_unit,
        keyword_definitions=(
            V4KeywordDefinition(
                code="ich_keyword_type_1",
                code_system="1.2.3",
                values=(V4KeywordValue(code="IND-1", code_system="9.8.7"),),
            ),
        ),
    )
    package = SimpleNamespace(
        keyword_type_by_oid={},
        keyword_type_by_code={"ich_keyword_type_1": "ich_keyword_type_1"},
        vocabularies=(
            SimpleNamespace(
                vocabulary_id="ich-keyword-definition-type",
                code_system_oid="1.2.3",
            ),
        ),
    )
    resolved, ambiguous, unresolved = _sender_keyword_types((message,), package)
    assert resolved == {("IND-1", "9.8.7"): "ich_keyword_type_1"}
    assert ambiguous is False
    assert unresolved is False
