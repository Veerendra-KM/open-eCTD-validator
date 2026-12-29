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



def _pmda151_matching_package():
    return SimpleNamespace(
        keyword_type_by_oid={
            "9.8.7": "ich-document",
            "7.6.5.1": "ich-study-group-order",
        },
        keyword_type_by_code={
            "ich_keyword_type_1": "ich_keyword_type_1",
            "ich_keyword_type_8": "ich_keyword_type_8",
        },
        vocabularies=(
            SimpleNamespace(vocabulary_id="ich-keyword-definition-type", code_system_oid="1.2.3"),
            SimpleNamespace(vocabulary_id="ich-context-of-use", code_system_oid="2.3.4.1"),
            SimpleNamespace(vocabulary_id="ich-study-group-order", code_system_oid="7.6.5.1"),
            SimpleNamespace(
                vocabulary_id="ich-document",
                code_system_oid="9.8.7",
                codes=frozenset({"ich_document_type_1", "ich_document_type_2"} | {f"ich_document_type_{number}" for number in range(3, 25)} | {"ich_document_type_44"}),
                statuses={code: "active" for code in ({"ich_document_type_1", "ich_document_type_2"} | {f"ich_document_type_{number}" for number in range(3, 25)} | {"ich_document_type_44"})},
            ),
        ),
    )


def _pmda151_message(sequence, *, csr=False, document_type="ich_document_type_2", indication="IND-1", cou_oid="2.3.4.1", order_oid="7.6.5.1"):
    from open_ectd_validator.v4.models import V4KeywordDefinition, V4KeywordValue

    document_id = f"doc-{sequence}"
    keywords = [
        ("STUDY-1", "1.1.1"),
        (indication, "1.1.2"),
        ("1", order_oid),
    ]
    if csr:
        keywords.append((document_type, "9.8.7"))
    context = V4ContextOfUse(
        context_of_use_id=f"cou-{sequence}",
        document_reference_id=document_id,
        code="ich_5.3.5.1",
        code_system=cou_oid,
        keyword_pairs=tuple(keywords),
    )
    document = V4DocumentReference(
        document_id=document_id,
        file_path=Path("m5/clinical-study-reports/report.pdf") if csr
        else Path("m5/datasets/STUDY-1/data.xpt"),
    )
    return V4Message(
        message_id=f"message-{sequence}",
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{sequence}",
            sequence_number=sequence,
            context_of_use=(context,),
            document_references=(document,),
        ),
        keyword_definitions=(
            V4KeywordDefinition(
                code="ich_keyword_type_8",
                code_system="1.2.3",
                values=(V4KeywordValue(code="STUDY-1", code_system="1.1.1"),),
            ),
            V4KeywordDefinition(
                code="ich_keyword_type_1",
                code_system="1.2.3",
                values=(V4KeywordValue(code=indication, code_system="1.1.2"),),
            ),
        ),
    )


def test_pmda151_passes_when_single_file_csr_matches_required_context_evidence():
    result = evaluate_pmda_criterion_151(
        [
            _pmda151_message(1),
            _pmda151_message(2, csr=True),
        ],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "pass"
    assert result.evaluated_data_contexts == 1
    assert result.matching_csr_contexts == 1




def test_pmda151_passes_for_multi_file_csr_using_e3_reference_document_types():
    """Multiple E3-Reference file CoUs in one submission form a multi-file CSR."""
    from dataclasses import replace

    data = _pmda151_message(1)
    synopsis = _pmda151_message(2, csr=True, document_type="ich_document_type_3")
    report_body = _pmda151_message(2, csr=True, document_type="ich_document_type_4")
    synopsis_context = synopsis.submission_unit.context_of_use[0]
    report_body_context = replace(
        report_body.submission_unit.context_of_use[0],
        context_of_use_id="cou-2-body",
        document_reference_id="doc-2-body",
    )
    report_body_document = replace(
        report_body.submission_unit.document_references[0],
        document_id="doc-2-body",
    )
    multi_file_csr = replace(
        synopsis,
        submission_unit=replace(
            synopsis.submission_unit,
            context_of_use=(synopsis_context, report_body_context),
            document_references=(
                synopsis.submission_unit.document_references[0],
                report_body_document,
            ),
        ),
    )

    result = evaluate_pmda_criterion_151(
        [data, multi_file_csr],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "pass"
    assert result.evaluated_data_contexts == 1
    assert result.matching_csr_contexts == 1

def test_pmda151_ignores_non_csr_document_types_when_single_file_csr_is_present():
    from dataclasses import replace
    from open_ectd_validator.v4.models import V4ContextOfUse, V4DocumentReference, V4SubmissionUnit

    data = _pmda151_message(1)
    ordinary = _pmda151_message(3)
    ordinary_context = V4ContextOfUse(
        context_of_use_id="cou-ordinary",
        document_reference_id="doc-ordinary",
        code="ich_3.2.something",
        code_system="2.3.4.1",
        keyword_pairs=(("ich_document_type_1", "9.8.7"),),
    )
    ordinary = replace(ordinary, submission_unit=V4SubmissionUnit(
        submission_unit_id="unit-ordinary",
        sequence_number=3,
        context_of_use=(ordinary_context,),
        document_references=(
            V4DocumentReference(
                document_id="doc-ordinary",
                file_path=Path("m3/32-body-data/overview.pdf"),
            ),
        ),
    ))
    result = evaluate_pmda_criterion_151(
        [data, ordinary, _pmda151_message(2, csr=True)],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "pass"
    assert result.evaluated_data_contexts == 1
    assert result.matching_csr_contexts == 1


def test_pmda151_does_not_classify_unknown_document_type_code_as_non_csr():
    from dataclasses import replace
    from open_ectd_validator.v4.models import V4ContextOfUse, V4SubmissionUnit

    data = _pmda151_message(1)
    unknown = _pmda151_message(3, csr=True)
    unknown_context = replace(
        unknown.submission_unit.context_of_use[0],
        keyword_pairs=(("ich_document_type_unknown", "9.8.7"),),
    )
    unknown = replace(
        unknown,
        submission_unit=replace(unknown.submission_unit, context_of_use=(unknown_context,)),
    )
    result = evaluate_pmda_criterion_151(
        [data, unknown], _pmda151_matching_package(),
        ectd_type="c", history_complete=True,
    )
    assert result.status == "not_evaluable"
    assert "not present in the loaded ICH document vocabulary" in result.message


def test_pmda151_does_not_classify_inactive_csr_document_type():
    from dataclasses import replace

    package = _pmda151_matching_package()
    vocabulary = next(v for v in package.vocabularies if v.vocabulary_id == "ich-document")
    inactive = SimpleNamespace(
        vocabulary_id=vocabulary.vocabulary_id,
        code_system_oid=vocabulary.code_system_oid,
        codes=vocabulary.codes,
        statuses={"ich_document_type_2": "deprecated"},
    )
    package = SimpleNamespace(
        **{
            **package.__dict__,
            "vocabularies": tuple(
                inactive if item.vocabulary_id == "ich-document" else item
                for item in package.vocabularies
            ),
        }
    )
    result = evaluate_pmda_criterion_151(
        [_pmda151_message(1), _pmda151_message(2, csr=True)],
        package, ectd_type="c", history_complete=True,
    )
    assert result.status == "not_evaluable"
    assert "is not active" in result.message


def test_pmda151_fails_when_csr_indication_does_not_match_data_context():
    result = evaluate_pmda_criterion_151(
        [
            _pmda151_message(1),
            _pmda151_message(2, csr=True, indication="IND-2"),
        ],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "fail"
    assert result.matching_csr_contexts == 0
    assert "unmatched=cou-1" in result.evidence


def test_pmda151_allows_authoritative_context_and_study_order_oid_version_suffixes():
    result = evaluate_pmda_criterion_151(
        [
            _pmda151_message(1),
            _pmda151_message(2, csr=True, cou_oid="2.3.4.2", order_oid="7.6.5.2"),
        ],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "pass"


def test_pmda151_retains_evidence_when_data_context_has_missing_study_id():
    from dataclasses import replace

    data = _pmda151_message(1)
    context = data.submission_unit.context_of_use[0]
    missing_study_id = replace(
        context,
        keyword_pairs=tuple(
            pair for pair in context.keyword_pairs if pair != ("STUDY-1", "1.1.1")
        ),
    )
    data = replace(
        data,
        submission_unit=replace(
            data.submission_unit,
            context_of_use=(missing_study_id,),
        ),
    )
    result = evaluate_pmda_criterion_151(
        [data, _pmda151_message(2, csr=True)],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "not_evaluable"
    assert result.evaluated_data_contexts == 1
    assert result.evidence == ("sequence=1;context=cou-1",)


def test_pmda151_retains_evidence_when_csr_context_has_duplicate_study_id():
    from dataclasses import replace

    data = _pmda151_message(1)
    csr = _pmda151_message(2, csr=True)
    context = csr.submission_unit.context_of_use[0]
    duplicate_study_id = replace(
        context,
        keyword_pairs=context.keyword_pairs + (("STUDY-1", "1.1.1"),),
    )
    csr = replace(
        csr,
        submission_unit=replace(
            csr.submission_unit,
            context_of_use=(duplicate_study_id,),
        ),
    )
    result = evaluate_pmda_criterion_151(
        [data, csr],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "not_evaluable"
    assert result.evaluated_data_contexts == 1
    assert result.evidence == ("sequence=1;context=cou-1",)



def test_pmda151_rejects_replacement_that_changes_csr_context_group():
    from dataclasses import replace

    data = _pmda151_message(1)
    original_csr = _pmda151_message(2, csr=True, indication="IND-1")
    replacement = _pmda151_message(3, csr=True, indication="IND-2")
    replacement_context = replace(
        replacement.submission_unit.context_of_use[0],
        context_of_use_id="cou-3",
        related_context_of_use_ids=("cou-2",),
    )
    replacement = replace(
        replacement,
        submission_unit=replace(
            replacement.submission_unit,
            context_of_use=(replacement_context,),
        ),
    )

    result = evaluate_pmda_criterion_151(
        [data, original_csr, replacement],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "not_evaluable"
    assert "changes the coded context group" in result.message


def test_pmda151_excludes_suspended_csr_context_from_current_population():
    from dataclasses import replace

    data = _pmda151_message(1)
    csr = _pmda151_message(2, csr=True)
    suspended_context = replace(
        csr.submission_unit.context_of_use[0],
        status_code="suspended",
        document_reference_id=None,
    )
    suspension = replace(
        csr,
        message_id="message-3",
        submission_unit=replace(
            csr.submission_unit,
            submission_unit_id="unit-3",
            sequence_number=3,
            context_of_use=(suspended_context,),
            document_references=(),
        ),
    )
    result = evaluate_pmda_criterion_151(
        [data, csr, suspension],
        _pmda151_matching_package(),
        ectd_type="c",
        history_complete=True,
    )
    assert result.status == "not_evaluable"
    assert "CSR CoU classification" in result.message


def test_pmda151_admitted_history_entry_point_rejects_partial_inventory():
    from open_ectd_validator.v4.application_history import V4ApplicationHistory, snapshot_message
    from open_ectd_validator.v4.pmda_criterion_151 import evaluate_pmda_criterion_151_from_admitted_history

    data = _pmda151_message(1)
    csr = _pmda151_message(2, csr=True)
    history = V4ApplicationHistory(
        application_id="app-1",
        snapshots=(snapshot_message(data), snapshot_message(csr)),
        issues=(),
        complete=True,
        completeness_basis="source_verified_admitted_from_sequence_one",
    )

    result = evaluate_pmda_criterion_151_from_admitted_history(
        history, [data], _pmda151_matching_package(), ectd_type="c"
    )

    assert result.status == "not_evaluable"
    assert "do not exactly match" in result.message


def test_pmda151_admitted_history_entry_point_requires_source_verified_basis():
    from open_ectd_validator.v4.application_history import V4ApplicationHistory, snapshot_message
    from open_ectd_validator.v4.pmda_criterion_151 import evaluate_pmda_criterion_151_from_admitted_history

    data = _pmda151_message(1)
    history = V4ApplicationHistory(
        application_id="app-1",
        snapshots=(snapshot_message(data),),
        issues=(),
        complete=True,
        completeness_basis="observed_from_sequence_one",
    )

    result = evaluate_pmda_criterion_151_from_admitted_history(
        history, [data], _pmda151_matching_package(), ectd_type="c"
    )

    assert result.status == "not_evaluable"
    assert "not assembled from source-verified" in result.message


def test_pmda151_admitted_history_entry_point_runs_evaluation_after_exact_match():
    from open_ectd_validator.v4.application_history import V4ApplicationHistory, snapshot_message
    from open_ectd_validator.v4.pmda_criterion_151 import evaluate_pmda_criterion_151_from_admitted_history

    data = _pmda151_message(1)
    csr = _pmda151_message(2, csr=True)
    history = V4ApplicationHistory(
        application_id="app-1",
        snapshots=(snapshot_message(data), snapshot_message(csr)),
        issues=(),
        complete=True,
        completeness_basis="source_verified_admitted_from_sequence_one",
    )

    result = evaluate_pmda_criterion_151_from_admitted_history(
        history, [data, csr], _pmda151_matching_package(), ectd_type="c"
    )

    assert result.status == "pass"
    assert result.evaluated_data_contexts == 1
    assert result.matching_csr_contexts == 1
