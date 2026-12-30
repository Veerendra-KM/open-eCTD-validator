from pathlib import Path
from dataclasses import replace
import hashlib
import json

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from open_ectd_validator.rule_engine import RuleHandlerOutcome
from open_ectd_validator.validator import (
    validate_fda_v4_criterion_503,
    validate_fda_v4_criterion_507,
    validate_fda_v4_criterion_509,
    validate_fda_v4_criterion_504,
    validate_fda_v4_criterion_505,
    validate_fda_v4_criterion_510,
    validate_fda_v4_criterion_513,
    validate_fda_v4_criterion_514,
    validate_fda_v4_criterion_515,
    validate_fda_v4_criterion_524,
    validate_fda_v4_criterion_559,
    validate_fda_v4_criterion_560,
    validate_fda_v4_criterion_561,
    validate_fda_v4_criterion_527,
    validate_fda_v4_criterion_528,
    validate_fda_v4_criterion_529,
    validate_fda_v4_criterion_530,
    validate_fda_v4_criterion_531,
    validate_fda_v4_criterion_532,
    validate_submission,
)


def _message(sequence_numbers, *, document_sequences=()):
    components = []
    for index, sequence in enumerate(sequence_numbers):
        document = (
            "<component><document><id root='document-1'/></document></component>"
            if index in document_sequences else ""
        )
        components.append(
            f"<componentOf1><sequenceNumber value='{sequence}'/>"
            f"<submission><componentOf><application>{document}</application>"
            "</componentOf></submission></componentOf1>"
        )
    return (
        "<message><submissionUnit>"
        + "".join(components)
        + "</submissionUnit></message>"
    )


def _write_message(root: Path, folder: str, xml: str) -> Path:
    sequence_folder = root / folder
    sequence_folder.mkdir(parents=True)
    message = sequence_folder / "submissionunit.xml"
    message.write_text(xml, encoding="utf-8")
    return message




def _write_fda_history_manifest(root: Path) -> Path:
    messages = []
    for message in sorted(root.rglob("submissionunit.xml")):
        if message.is_symlink() or not message.is_file():
            continue
        messages.append({
            "path": message.relative_to(root).as_posix(),
            "sequence_number": int(message.parent.name),
            "sha256": hashlib.sha256(message.read_bytes()).hexdigest(),
        })
    manifest = root / "fda-history-manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "application_id": "app-root#123456",
        "history_complete": True,
        "attested_by": "test-quality-reviewer",
        "attested_at": "2026-12-23T10:00:00+05:30",
        "evidence_reference": "controlled-test-export",
        "messages": messages,
    }), encoding="utf-8")
    return manifest

def test_fda_503_passes_when_primary_sequence_matches_actual_folder_name(tmp_path):
    _write_message(tmp_path, "1", _message(["1"]))

    result = validate_fda_v4_criterion_503(tmp_path)

    assert result == []


def test_fda_503_reports_sequence_folder_mismatch(tmp_path):
    message = _write_message(tmp_path, "1", _message(["2"]))

    result = validate_fda_v4_criterion_503(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-503"
    assert result[0].severity == "ERROR"
    assert "sequence number '2'" in result[0].message
    assert "folder name '1'" in result[0].message
    assert result[0].path == "1/submissionunit.xml"
    assert "FDA Regional eCTD v4.0 Module 1 IG v1.9" in result[0].source


def test_fda_503_requires_actual_value_without_zero_padding(tmp_path):
    _write_message(tmp_path, "0001", _message(["1"]))

    result = validate_fda_v4_criterion_503(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-503"
    assert "folder name '0001'" in result[0].message


def test_fda_503_grouped_submission_uses_primary_application_with_documents(tmp_path):
    # The first application is not primary because it contains no documents.
    # The second application contains the submitted document and owns sequence 1.
    _write_message(
        tmp_path,
        "1",
        _message(["2", "1"], document_sequences=(1,)),
    )

    result = validate_fda_v4_criterion_503(tmp_path)

    assert result == []


def test_fda_503_withholds_ambiguous_grouped_submission(tmp_path):
    _write_message(tmp_path, "1", _message(["1", "2"]))

    result = validate_fda_v4_criterion_503(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "exactly one" in result.detail


def test_fda_503_is_not_evaluable_when_message_is_absent(tmp_path):
    result = validate_fda_v4_criterion_503(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_503_invalid_sequence_in_later_group_entry_is_not_evaluable(tmp_path):
    xml = (
        "<message><submissionUnit>"
        "<componentOf1><sequenceNumber value='1'/><submission><componentOf>"
        "<application><id><item root='app-a' extension='123'/></id></application>"
        "</componentOf></submission></componentOf1>"
        "<componentOf1><sequenceNumber value='not-a-number'/><submission><componentOf>"
        "<application><id><item root='app-b' extension='456'/></id></application>"
        "</componentOf></submission></componentOf1>"
        "</submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)

    result = validate_fda_v4_criterion_503(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "not an integer" in result.detail


def test_fda_503_rejects_python_only_integer_lexical_syntax(tmp_path):
    xml = _grouped_message([
        ("app-root", "123", "1_0"),
    ])
    _write_message(tmp_path, "10", xml)

    result = validate_fda_v4_criterion_503(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_503_does_not_accept_nested_sequence_number_as_submission_value(tmp_path):
    xml = (
        "<message><submissionUnit><componentOf1>"
        "<metadata><sequenceNumber value='1'/></metadata>"
        "<submission><componentOf><application>"
        "<id><item root='app-root' extension='123'/></id>"
        "<component><document><id root='doc-1'/></document></component>"
        "</application></componentOf></submission>"
        "</componentOf1></submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)

    result = validate_fda_v4_criterion_503(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "primary Submission sequence" in result.detail


def test_fda_503_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")

    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-503"):
        validate_fda_v4_criterion_503(tmp_path)


def test_fda_503_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _message(["2"]))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path,
        profile_path=profile,
        execution_log=execution_log,
    )

    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-503"
    )
    assert execution["status"] == "executed", execution
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-503" for item in findings)



def _grouped_message(entries):
    """Build grouped FDA Submission entries: (app_root, app_number, sequence)."""
    components = []
    for app_root, app_number, sequence in entries:
        components.append(
            f"<componentOf1><sequenceNumber value='{sequence}'/>"
            "<submission><componentOf><application><id>"
            f"<item root='{app_root}' extension='{app_number}'/>"
            "</id></application></componentOf></submission></componentOf1>"
        )
    return "<message><submissionUnit>" + "".join(components) + "</submissionUnit></message>"


def test_fda_504_flags_different_sequence_numbers_for_same_application(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "21"),
        ]),
    )

    result = validate_fda_v4_criterion_504(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-504"
    assert result[0].severity == "ERROR"
    assert "123456" in result[0].message
    assert "20, 21" in result[0].message


def test_fda_504_allows_multiple_regulatory_activities_same_application_same_sequence(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
        ]),
    )

    assert validate_fda_v4_criterion_504(tmp_path) == []


def test_fda_504_allows_different_sequence_numbers_for_different_applications(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "654321", "35"),
        ]),
    )

    assert validate_fda_v4_criterion_504(tmp_path) == []


def test_fda_504_distinguishes_same_extension_in_different_fda_centers(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.2", "123456", "35"),
        ]),
    )

    assert validate_fda_v4_criterion_504(tmp_path) == []


def test_fda_504_is_not_evaluable_when_application_number_is_missing(tmp_path):
    xml = (
        "<message><submissionUnit><componentOf1>"
        "<sequenceNumber value='20'/><submission><componentOf><application>"
        "<id><item root='2.16.840.1.113883.3.989.5.1.2.2.1.16.1'/></id>"
        "</application></componentOf></submission></componentOf1>"
        "</submissionUnit></message>"
    )
    _write_message(tmp_path, "20", xml)

    result = validate_fda_v4_criterion_504(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "root and extension" in result.detail


def test_fda_504_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "21"),
        ]),
    )
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path,
        profile_path=profile,
        execution_log=execution_log,
    )

    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-504"
    )
    assert execution["status"] == "executed", execution
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-504" for item in findings)


def test_fda_504_invalid_sequence_number_is_not_evaluable(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "invalid"),
        ]),
    )

    result = validate_fda_v4_criterion_504(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "integer sequenceNumber" in result.detail


def test_fda_504_rejects_python_only_integer_lexical_syntax(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "2_0"),
        ]),
    )

    result = validate_fda_v4_criterion_504(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_504_compares_sequence_number_values_not_xml_lexical_format(tmp_path):
    _write_message(
        tmp_path,
        "20",
        _grouped_message([
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "020"),
            ("2.16.840.1.113883.3.989.5.1.2.2.1.16.1", "123456", "20"),
        ]),
    )

    assert validate_fda_v4_criterion_504(tmp_path) == []


def _priority_message(app_root, app_number, sequence, contexts, additional_applications=()):
    """Create a message with Context of Use records linked to application documents."""
    context_components = []
    documents = []
    for item in contexts:
        if item.get("status", "active") == "suspended":
            context_components.append(
                "<component>"
                f"<priorityNumber value='{item['priority']}'/>"
                "<contextOfUse>"
                f"<id root='{item['context_id']}'/>"
                "<statusCode code='suspended'/>"
                "</contextOfUse></component>"
            )
            continue
        keywords = "".join(
            "<referencedBy><keyword>"
            f"<code code='{keyword_code}' codeSystem='{keyword_system}'/>"
            "</keyword></referencedBy>"
            for keyword_system, keyword_code in item.get("keywords", [])
        )
        replacements = "".join(
            "<replacementOf typeCode='RPLC'><relatedContextOfUse>"
            f"<id root='{replaced_id}'/>"
            "</relatedContextOfUse></replacementOf>"
            for replaced_id in item.get("replaces", [])
        )
        context_components.append(
            "<component>"
            f"<priorityNumber value='{item['priority']}'/>"
            "<contextOfUse>"
            f"<id root='{item['context_id']}'/>"
            f"<code code='{item['code']}' codeSystem='{item['code_system']}'/>"
            "<statusCode code='active'/>"
            f"{replacements}"
            "<derivedFrom><documentReference>"
            f"<id root='{item['document_id']}'/>"
            "</documentReference></derivedFrom>"
            f"{keywords}"
            "</contextOfUse></component>"
        )
        documents.append(
            "<component><document>"
            f"<id root='{item['document_id']}'/>"
            f"<title value='{item.get('title', '')}'/>"
            "</document></component>"
        )
    return (
        "<message><submissionUnit>"
        + "".join(context_components)
        + "<componentOf1><sequenceNumber value='"
        + str(sequence)
        + "'/><submission><componentOf><application>"
        + f"<id><item root='{app_root}' extension='{app_number}'/></id>"
        + "".join(documents)
        + "</application></componentOf></submission></componentOf1>"
        + "".join(
            "<componentOf1><sequenceNumber value='"
            + str(extra_sequence)
            + "'/><submission><componentOf><application>"
            + f"<id><item root='{extra_root}' extension='{extra_number}'/></id>"
            + "</application></componentOf></submission></componentOf1>"
            for extra_root, extra_number, extra_sequence in additional_applications
        )
        + "</submissionUnit></message>"
    )


def test_fda_505_warns_when_priority_is_duplicated_in_same_context_group(tmp_path):
    contexts = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Alpha"},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Beta"},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, contexts))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-505"
    assert result[0].severity == "WARNING"
    assert "1000" in result[0].message
    assert "Alpha" in result[0].technical_detail
    assert "Beta" in result[0].technical_detail


def test_fda_505_does_not_mix_different_context_of_use_codes(tmp_path):
    contexts = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-2",
         "code_system": "1.2.3", "priority": 1000},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, contexts))

    assert validate_fda_v4_criterion_505(tmp_path) == []


def test_fda_505_does_not_mix_different_keyword_combinations(tmp_path):
    contexts = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000,
         "keywords": [("4.5.6", "manufacturer-a")]},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000,
         "keywords": [("4.5.6", "manufacturer-b")]},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, contexts))

    assert validate_fda_v4_criterion_505(tmp_path) == []


def test_fda_505_normalizes_keyword_order_within_context_group(tmp_path):
    contexts = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000,
         "keywords": [("4.5.6", "manufacturer-a"), ("4.5.7", "product-a")]},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000,
         "keywords": [("4.5.7", "product-a"), ("4.5.6", "manufacturer-a")]},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, contexts))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-505"


def test_fda_505_checks_context_group_across_local_submissionunit_history(tmp_path):
    older = [
        {"context_id": "cou-old", "document_id": "doc-old", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Zeta"},
    ]
    newer = [
        {"context_id": "cou-new", "document_id": "doc-new", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Alpha"},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, newer))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert len(result) == 1
    assert "Alpha" in result[0].technical_detail
    assert "Zeta" in result[0].technical_detail


def test_fda_505_explicit_replacement_replaces_older_priority(tmp_path):
    older = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Alpha"},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Beta"},
    ]
    newer = [
        {"context_id": "cou-a-new", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 2000, "title": "Alpha",
         "replaces": ["cou-a"]},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, newer))

    # The new, uniquely identified CoU replaces cou-a. Its obsolete priority
    # 1000 must not create a false duplicate with cou-b.
    assert validate_fda_v4_criterion_505(tmp_path) == []


def test_fda_505_replacement_cannot_change_context_group(tmp_path):
    older = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Alpha"},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Beta"},
    ]
    newer = [
        {"context_id": "cou-a-new", "document_id": "doc-a", "code": "heading-2",
         "code_system": "1.2.3", "priority": 1000, "title": "Alpha",
         "replaces": ["cou-a"]},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, newer))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "same context group" in result.detail


def test_fda_505_replacement_cannot_change_keyword_group(tmp_path):
    older = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000,
         "keywords": [("4.5.6", "manufacturer-a")]},
    ]
    newer = [
        {"context_id": "cou-a-new", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 2000,
         "keywords": [("4.5.6", "manufacturer-b")], "replaces": ["cou-a"]},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, newer))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "same context group" in result.detail


def test_fda_505_obsolete_context_cannot_be_replaced_again(tmp_path):
    first = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "First"},
    ]
    second = [
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 2000, "title": "Second",
         "replaces": ["cou-a"]},
    ]
    third = [
        {"context_id": "cou-c", "document_id": "doc-c", "code": "heading-1",
         "code_system": "1.2.3", "priority": 3000, "title": "Third",
         "replaces": ["cou-b"]},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, first))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, second))
    _write_message(tmp_path, "3", _priority_message("app-root", "123", 3, third))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "already replaced" in result.detail


def test_fda_505_replacement_makes_prior_context_obsolete(tmp_path):
    older = [
        {"context_id": "cou-old", "document_id": "doc-old", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Old"},
    ]
    newer = [
        {"context_id": "cou-new", "document_id": "doc-new", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "New",
         "replaces": ["cou-old"]},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, newer))

    # The old CoU becomes obsolete when the new, uniquely identified CoU
    # references it through replacementOf/relatedContextOfUse.
    assert validate_fda_v4_criterion_505(tmp_path) == []


def test_fda_505_replacement_must_reference_an_earlier_sequence(tmp_path):
    contexts = [
        {"context_id": "cou-old", "document_id": "doc-old", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Old"},
        {"context_id": "cou-new", "document_id": "doc-new", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "New",
         "replaces": ["cou-old"]},
    ]
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, contexts))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "earlier sequence" in result.detail


def test_fda_505_replacement_cannot_cross_application_identity(tmp_path):
    old = [
        {"context_id": "cou-old", "document_id": "doc-old", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Old"},
    ]
    new = [
        {"context_id": "cou-new", "document_id": "doc-new", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "New",
         "replaces": ["cou-old"]},
    ]
    _write_message(tmp_path, "1", _priority_message("app-a", "123", 1, old))
    _write_message(tmp_path, "2", _priority_message("app-b", "456", 2, new))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "different application" in result.detail


def test_fda_505_repeated_context_identifier_is_not_evaluable(tmp_path):
    older = [
        {"context_id": "cou-reused", "document_id": "doc-old", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000, "title": "Old"},
    ]
    newer = [
        {"context_id": "cou-reused", "document_id": "doc-new", "code": "heading-1",
         "code_system": "1.2.3", "priority": 2000, "title": "New"},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, newer))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "unique identifier" in result.detail


def test_fda_505_keeps_applications_separate(tmp_path):
    first = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
    ]
    second = [
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
    ]
    _write_message(tmp_path, "1", _priority_message("center-a", "123", 1, first))
    _write_message(tmp_path, "2", _priority_message("center-b", "123", 2, second))

    assert validate_fda_v4_criterion_505(tmp_path) == []


def test_fda_505_is_not_evaluable_when_document_reference_cannot_resolve(tmp_path):
    xml = (
        "<message><submissionUnit><component><priorityNumber value='1000'/>"
        "<contextOfUse><id root='cou-a'/><code code='heading-1' codeSystem='1.2.3'/>"
        "<derivedFrom><documentReference><id root='missing-doc'/></documentReference>"
        "</derivedFrom></contextOfUse></component></submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "does not resolve" in result.detail


def test_fda_505_is_wired_through_the_selected_fda_profile(tmp_path):
    contexts = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, contexts))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path,
        profile_path=profile,
        execution_log=execution_log,
    )

    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-505"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-505" for item in findings)

def test_fda_505_rejects_python_only_priority_integer_syntax(tmp_path):
    contexts = [
        {"context_id": "cou-a", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": "1_000"},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, contexts))

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "not an integer" in result.detail


def test_fda_505_missing_context_status_is_not_evaluable(tmp_path):
    xml = (
        "<message><submissionUnit><component><priorityNumber value='1000'/>"
        "<contextOfUse><id root='cou-a'/><code code='heading-1' codeSystem='1.2.3'/>"
        "<derivedFrom><documentReference><id root='doc-a'/></documentReference>"
        "</derivedFrom></contextOfUse></component>"
        "<componentOf1><sequenceNumber value='1'/><submission><componentOf>"
        "<application><id><item root='app-root' extension='123'/></id>"
        "<component><document><id root='doc-a'/></document></component>"
        "</application></componentOf></submission></componentOf1>"
        "</submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "exactly one statusCode" in result.detail


def test_fda_505_invalid_context_status_is_not_evaluable(tmp_path):
    xml = (
        "<message><submissionUnit><component><priorityNumber value='1000'/>"
        "<contextOfUse><id root='cou-a'/><code code='heading-1' codeSystem='1.2.3'/>"
        "<statusCode code='inactive'/>"
        "<derivedFrom><documentReference><id root='doc-a'/></documentReference>"
        "</derivedFrom></contextOfUse></component>"
        "<componentOf1><sequenceNumber value='1'/><submission><componentOf>"
        "<application><id><item root='app-root' extension='123'/></id>"
        "<component><document><id root='doc-a'/></document></component>"
        "</application></componentOf></submission></componentOf1>"
        "</submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "not an evaluable active/suspended value" in result.detail

def test_fda_505_does_not_claim_minimal_suspension_is_validated(tmp_path):
    # A minimal suspension is not an active priority-group member. Criterion
    # 505 cannot validate its prior-active lifecycle state; that belongs to
    # the separate eCTD4-080 history rule, so this local-only check withholds
    # evaluation rather than reporting a pass.
    xml = (
        "<message><submissionUnit>"
        "<component><priorityNumber value='1000'/><contextOfUse>"
        "<id root='cou-suspended'/><statusCode code='suspended'/>"
        "</contextOfUse></component>"
        "<componentOf1><sequenceNumber value='1'/><submission><componentOf>"
        "<application><id><item root='app-root' extension='123'/></id></application>"
        "</componentOf></submission></componentOf1>"
        "</submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)

    result = validate_fda_v4_criterion_505(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "no matching prior active record" in result.detail


def test_fda_505_suspension_retires_prior_active_context(tmp_path):
    older = [
        {"context_id": "cou-suspend", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
    ]
    suspended = [{"context_id": "cou-suspend", "priority": 1000, "status": "suspended"}]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, suspended))
    assert validate_fda_v4_criterion_505(tmp_path) == []


def test_fda_505_suspension_requires_prior_active_context(tmp_path):
    suspended = [{"context_id": "cou-missing", "priority": 1000, "status": "suspended"}]
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, suspended))
    result = validate_fda_v4_criterion_505(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "no matching prior active record" in result.detail


def test_fda_505_suspension_must_preserve_prior_priority(tmp_path):
    older = [
        {"context_id": "cou-suspend", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
    ]
    suspended = [{"context_id": "cou-suspend", "priority": 2000, "status": "suspended"}]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, suspended))
    result = validate_fda_v4_criterion_505(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "changes its priorityNumber" in result.detail


def test_fda_505_suspended_identifier_cannot_be_reactivated(tmp_path):
    older = [
        {"context_id": "cou-suspend", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
    ]
    suspended = [{"context_id": "cou-suspend", "priority": 1000, "status": "suspended"}]
    reactivated = [
        {"context_id": "cou-suspend", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
    ]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    _write_message(tmp_path, "2", _priority_message("app-root", "123", 2, suspended))
    _write_message(tmp_path, "3", _priority_message("app-root", "123", 3, reactivated))
    result = validate_fda_v4_criterion_505(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "repeated" in result.detail



def test_fda_505_suspension_resolves_application_in_grouped_submission_unit(tmp_path):
    older = [
        {"context_id": "cou-grouped", "document_id": "doc-a", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
        {"context_id": "cou-b", "document_id": "doc-b", "code": "heading-1",
         "code_system": "1.2.3", "priority": 1000},
    ]
    suspended = [{"context_id": "cou-grouped", "priority": 1000, "status": "suspended"}]
    _write_message(tmp_path, "1", _priority_message("app-root", "123", 1, older))
    grouped_suspension = _priority_message(
        "app-root", "123", 2, suspended,
        additional_applications=(("other-app-root", "456", 7),),
    )
    _write_message(tmp_path, "2", grouped_suspension)

    assert validate_fda_v4_criterion_505(tmp_path) == []


def test_fda_510_accepts_exactly_six_ascii_digits(tmp_path):
    _write_message(
        tmp_path,
        "1",
        _grouped_message([("app-root", "123456", "1")]),
    )

    assert validate_fda_v4_criterion_510(tmp_path) == []


@pytest.mark.parametrize("application_number", [
    "12345", "1234567", "12A456", "１２３４５６", "123 56", " 123456 ",
])
def test_fda_510_rejects_values_that_are_not_exactly_six_ascii_digits(
    tmp_path, application_number
):
    _write_message(
        tmp_path,
        "1",
        _grouped_message([("app-root", application_number, "1")]),
    )

    result = validate_fda_v4_criterion_510(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-510"
    assert result[0].severity == "ERROR"
    assert application_number in result[0].message
    assert "exactly six digits" in result[0].message
    assert result[0].path == "1/submissionunit.xml"


def test_fda_510_checks_every_application_in_a_grouped_submission(tmp_path):
    _write_message(
        tmp_path,
        "1",
        _grouped_message([
            ("app-root-a", "123456", "1"),
            ("app-root-b", "12A456", "1"),
            ("app-root-c", "654321", "1"),
        ]),
    )

    result = validate_fda_v4_criterion_510(tmp_path)

    assert len(result) == 1
    assert "12A456" in result[0].message


def test_fda_510_is_not_evaluable_when_submission_message_is_absent(tmp_path):
    result = validate_fda_v4_criterion_510(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_510_is_not_evaluable_when_application_extension_is_missing(tmp_path):
    xml = (
        "<message><submissionUnit><componentOf1><submission><componentOf>"
        "<application><id><item root='app-root'/></id></application>"
        "</componentOf></submission></componentOf1></submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)

    result = validate_fda_v4_criterion_510(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "extension is missing or empty" in result.detail


def test_fda_510_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")

    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-510"):
        validate_fda_v4_criterion_510(tmp_path)


def test_fda_510_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(
        tmp_path,
        "1",
        _grouped_message([("app-root", "12345", "1")]),
    )
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path,
        profile_path=profile,
        execution_log=execution_log,
    )

    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-510"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-510" for item in findings)


def _applicant_message(company_name=None, *, omit_applicant=False):
    applicant = ""
    if not omit_applicant:
        name_part = (
            f"<name><part value='{company_name}'/></name>"
            if company_name is not None else "<name><part/></name>"
        )
        applicant = (
            "<applicant><sponsoringOrganization>"
            + name_part
            + "</sponsoringOrganization></applicant>"
        )
    return (
        "<message><submissionUnit><componentOf1><submission><componentOf>"
        "<application>" + applicant + "</application>"
        "</componentOf></submission></componentOf1></submissionUnit></message>"
    )


def test_fda_513_accepts_nonempty_applicant_company_name(tmp_path):
    _write_message(tmp_path, "1", _applicant_message("Acme Biopharma"))
    assert validate_fda_v4_criterion_513(tmp_path) == []


@pytest.mark.parametrize("xml", [
    _applicant_message(None),
    _applicant_message(""),
    _applicant_message("   "),
    _applicant_message(omit_applicant=True),
])
def test_fda_513_warns_when_applicant_company_name_is_missing_or_blank(tmp_path, xml):
    _write_message(tmp_path, "1", xml)
    result = validate_fda_v4_criterion_513(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-513"
    assert result[0].severity == "WARNING"
    assert "Company Name is missing" in result[0].message
    assert result[0].path == "1/submissionunit.xml"


def test_fda_513_is_not_evaluable_without_submission_message(tmp_path):
    result = validate_fda_v4_criterion_513(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_513_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-513"):
        validate_fda_v4_criterion_513(tmp_path)


def test_fda_513_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _applicant_message(""))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log,
        as_of_date="2027-01-16",
    )
    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-513"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-513" for item in findings)



def _application_reference_message(extensions):
    refs = "".join(
        "<applicationReference><id root='2.16.840.1.113883.3.989.5.1.2.2.1.16.1' "
        f"extension='{extension}'/></applicationReference>"
        for extension in extensions
    )
    return (
        "<message><submissionUnit><componentOf1><submission><componentOf>"
        "<application><reference>" + refs + "</reference></application>"
        "</componentOf></submission></componentOf1></submissionUnit></message>"
    )


@pytest.mark.parametrize("prefix", [
    "NDA", "ANDA", "BLA", "IND", "MF", "EUA", "IDE", "PMA", "510K",
])
def test_fda_514_accepts_each_application_prefix_from_fda_ig_v19(tmp_path, prefix):
    _write_message(tmp_path, "1", _application_reference_message([prefix + "012345"]))
    assert validate_fda_v4_criterion_514(tmp_path) == []


@pytest.mark.parametrize("extension", [
    "nda012345", "Ind012345", "MF12345", "MF1234567", "MF12A456",
    "MF１２３４５６", "123456", "UNKNOWN012345", "MF 012345", "",
])
def test_fda_514_warns_for_invalid_application_reference_extension(tmp_path, extension):
    _write_message(tmp_path, "1", _application_reference_message([extension]))
    result = validate_fda_v4_criterion_514(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-514"
    assert result[0].severity == "WARNING"
    assert extension in result[0].message
    assert result[0].path == "1/submissionunit.xml"


def test_fda_514_checks_each_application_reference(tmp_path):
    _write_message(
        tmp_path, "1",
        _application_reference_message(["NDA123456", "MF012345", "nda654321"]),
    )
    result = validate_fda_v4_criterion_514(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-514"
    assert "nda654321" in result[0].message


def test_fda_514_does_not_require_an_application_reference_when_none_is_sent(tmp_path):
    xml = (
        "<message><submissionUnit><componentOf1><submission><componentOf>"
        "<application><id><item root='app-root' extension='123456'/></id></application>"
        "</componentOf></submission></componentOf1></submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)
    assert validate_fda_v4_criterion_514(tmp_path) == []


def test_fda_514_is_not_evaluable_without_submission_message(tmp_path):
    result = validate_fda_v4_criterion_514(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_514_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-514"):
        validate_fda_v4_criterion_514(tmp_path)


def test_fda_514_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _application_reference_message(["mf123456"]))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )
    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-514"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-514" for item in findings)



def _contact_party_message(telecom_values):
    items = "".join(
        "<item value='" + value + "'/>"
        for value in telecom_values
    )
    return (
        "<message><submissionUnit><componentOf1><submission>"
        "<callBackContact><contactParty><contactPerson><telecom>"
        + items +
        "</telecom></contactPerson></contactParty></callBackContact>"
        "</submission></componentOf1></submissionUnit></message>"
    )


def test_fda_515_accepts_email_address_of_exactly_64_characters(tmp_path):
    address = "a" * 52 + "@example.com"
    assert len(address) == 64
    _write_message(tmp_path, "1", _contact_party_message(["mailto:" + address]))
    assert validate_fda_v4_criterion_515(tmp_path) == []


def test_fda_515_warns_when_email_address_exceeds_64_characters(tmp_path):
    address = "a" * 53 + "@example.com"
    assert len(address) == 65
    _write_message(tmp_path, "1", _contact_party_message(["mailto:" + address]))
    result = validate_fda_v4_criterion_515(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-515"
    assert result[0].severity == "WARNING"
    assert "65 characters" in result[0].message
    assert result[0].path == "1/submissionunit.xml"


def test_fda_515_does_not_count_mailto_scheme_toward_email_length(tmp_path):
    address = "a" * 52 + "@example.com"
    _write_message(tmp_path, "1", _contact_party_message(["mailto:" + address]))
    assert len("mailto:" + address) == 71
    assert validate_fda_v4_criterion_515(tmp_path) == []


def test_fda_515_ignores_long_phone_and_fax_telecom_items(tmp_path):
    values = [
        "tel:" + "1" * 90,
        "mailto:" + ("a" * 53 + "@example.com"),
    ]
    _write_message(tmp_path, "1", _contact_party_message(values))
    result = validate_fda_v4_criterion_515(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-515"


def test_fda_515_checks_each_email_item_and_contact_party(tmp_path):
    values = [
        "mailto:short@example.com",
        "mailto:" + ("b" * 53 + "@example.com"),
        "mailto:" + ("c" * 54 + "@example.com"),
    ]
    _write_message(tmp_path, "1", _contact_party_message(values))
    result = validate_fda_v4_criterion_515(tmp_path)
    assert len(result) == 2
    assert all(item.rule_id == "US-eCTD4-515" for item in result)


def test_fda_515_accepts_uppercase_mailto_scheme(tmp_path):
    address = "a" * 53 + "@example.com"
    _write_message(tmp_path, "1", _contact_party_message(["MAILTO:" + address]))
    result = validate_fda_v4_criterion_515(tmp_path)
    assert len(result) == 1
    assert "65 characters" in result[0].message


def test_fda_515_does_not_require_contact_email_to_be_present(tmp_path):
    _write_message(tmp_path, "1", _contact_party_message(["tel:+12125551234"]))
    assert validate_fda_v4_criterion_515(tmp_path) == []


def test_fda_515_is_not_evaluable_without_submission_message(tmp_path):
    result = validate_fda_v4_criterion_515(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_515_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-515"):
        validate_fda_v4_criterion_515(tmp_path)


def test_fda_515_is_wired_through_the_selected_fda_profile(tmp_path):
    address = "a" * 53 + "@example.com"
    _write_message(tmp_path, "1", _contact_party_message(["mailto:" + address]))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )
    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-515"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-515" for item in findings)


def _new_regulatory_activity_message(*, sequence="1", submission_type="us_submission_type_1", contact_markup=""):
    return (
        "<message><submissionUnit><componentOf1>"
        f"<sequenceNumber value='{sequence}'/>"
        "<submission>"
        f"<code code='{submission_type}' codeSystem='2.16.840.1.113883.3.989.5.1.2.2.1.12.5'/>"
        f"{contact_markup}"
        "</submission></componentOf1></submissionUnit></message>"
    )


def test_fda_524_warns_when_new_activity_initial_unit_has_no_contact_party(tmp_path):
    _write_message(tmp_path, "1", _new_regulatory_activity_message())
    result = validate_fda_v4_criterion_524(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-524"
    assert result[0].severity == "WARNING"
    assert "does not contain a Contact Party" in result[0].message


def test_fda_524_accepts_any_contact_party_type_on_initial_unit(tmp_path):
    contact = (
        "<callBackContact><contactParty>"
        "<code code='us_submission_contact_type_2' "
        "codeSystem='2.16.840.1.113883.3.989.5.1.2.2.1.11.3'/>"
        "</contactParty></callBackContact>"
    )
    _write_message(
        tmp_path, "1",
        _new_regulatory_activity_message(contact_markup=contact),
    )
    assert validate_fda_v4_criterion_524(tmp_path) == []


def test_fda_524_does_not_require_contact_again_on_later_submission_unit(tmp_path):
    _write_message(
        tmp_path, "2",
        _new_regulatory_activity_message(sequence="2"),
    )
    assert validate_fda_v4_criterion_524(tmp_path) == []


def test_fda_524_does_not_apply_to_initial_v3_2_2_migration_activity(tmp_path):
    _write_message(
        tmp_path, "11",
        _new_regulatory_activity_message(
            sequence="11", submission_type="us_submission_type_3"
        ),
    )
    assert validate_fda_v4_criterion_524(tmp_path) == []


def test_fda_524_does_not_apply_to_non_initial_submission_type(tmp_path):
    _write_message(
        tmp_path, "1",
        _new_regulatory_activity_message(submission_type="us_submission_type_2"),
    )
    assert validate_fda_v4_criterion_524(tmp_path) == []


def test_fda_524_is_not_evaluable_without_submission_message(tmp_path):
    result = validate_fda_v4_criterion_524(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_524_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-524"):
        validate_fda_v4_criterion_524(tmp_path)


def test_fda_524_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _new_regulatory_activity_message())
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )
    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-524"
    )
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-524" for item in findings)


def _contact_history_message(
    *,
    party_id="contact-1",
    contact_type="us_submission_contact_type_1",
    contact_person="Jane Smith",
    application_root="app-root",
    application_number="123456",
    status="active",
):
    first, last = contact_person.split(" ", 1)
    return (
        "<message><submissionUnit><componentOf1><sequenceNumber value='1'/>"
        "<submission>"
        f"<id><item root='{application_root}-activity'/></id>"
        "<componentOf><application><id><item "
        f"root='{application_root}' extension='{application_number}'/>"
        "</id></application></componentOf>"
        "<callBackContact><contactParty>"
        f"<id root='{party_id}'/>"
        f"<code code='{contact_type}' "
        "codeSystem='2.16.840.1.113883.3.989.5.1.2.2.1.11.3'/>"
        f"<statusCode code='{status}'/>"
        "<contactPerson><name>"
        f"<part type='GIV' value='{first}'/><part type='FAM' value='{last}'/>"
        "</name></contactPerson>"
        "</contactParty></callBackContact>"
        "</submission></componentOf1></submissionUnit></message>"
    )


def _validate_fda_559_from_test_admission(root: Path, monkeypatch):
    from open_ectd_validator.v4.application_history import snapshot_message
    from open_ectd_validator.v4.history_review import create_review_decision
    from open_ectd_validator.v4 import history_admission
    from open_ectd_validator.v4.message_parser import parse_v4_message

    package = root / ".test-ich-package"
    (package / "coreschemas").mkdir(parents=True, exist_ok=True)
    (package / "schema").mkdir(exist_ok=True)
    schema_file = package / "schema" / "entry.xsd"
    schema_file.write_text("test schema placeholder", encoding="utf-8")
    monkeypatch.setattr(history_admission, "load_v4_schema", lambda *a, **k: object())
    monkeypatch.setattr(
        history_admission, "inspect_schema_package",
        lambda _root: type("Package", (), {"package_sha256": "a" * 64})(),
    )
    monkeypatch.setattr(history_admission, "validate_v4_message", lambda *a: [])

    snapshots = []
    admissions = []
    messages = []
    for path in sorted(root.rglob("submissionunit.xml")):
        sequence = int(path.parent.name)
        source = path.read_text(encoding="utf-8").replace(
            "sequenceNumber value='1'", f"sequenceNumber value='{sequence}'", 1
        )
        source = source.replace(
            "<message><submissionUnit>",
            f"<message><id root='test-message-{sequence}'/><submissionUnit>"
            f"<id root='test-unit-{sequence}'/>",
            1,
        )
        path.write_text(source, encoding="utf-8")
        message = parse_v4_message(path, implementation_guide_version="1.7")
        snapshot = snapshot_message(message)
        verification = history_admission.verify_history_snapshot_source(
            snapshot,
            dossier_root=root,
            schema_file=schema_file,
            schema_package_root=package,
            source_file=path,
        )
        decision = create_review_decision(
            reviewer="FDA 559 integration test",
            rationale="Fixture source and selected test schema were revalidated.",
            decision="prefer_discovered",
            application_id=snapshot.application_id,
            sequence_number=snapshot.sequence_number,
            message_id=snapshot.message_id,
            submission_unit_id=snapshot.submission_unit_id,
            discovered=snapshot,
            stored=None,
            previous_record_sha256=None,
        )
        admission = history_admission.admit_verified_history_snapshot(
            snapshot, verification, decision
        )
        snapshots.append(snapshot)
        admissions.append(admission)
        messages.append(message)

    grouped = {}
    for snapshot, admission, message in zip(snapshots, admissions, messages):
        grouped.setdefault(snapshot.application_id, ([], [], []))
        grouped[snapshot.application_id][0].append(snapshot)
        grouped[snapshot.application_id][1].append(admission)
        grouped[snapshot.application_id][2].append(message)

    findings = []
    for application_snapshots, application_admissions, application_messages in grouped.values():
        first_sequence = min(
            item.sequence_number for item in application_snapshots
            if item.sequence_number is not None
        )
        history = history_admission.build_source_verified_application_history(
            application_snapshots,
            application_admissions,
            baseline_start_sequence=first_sequence if first_sequence > 1 else None,
            baseline_evidence=(
                "fixture declares an imported application-history baseline"
                if first_sequence > 1 else None
            ),
        )
        result = validate_fda_v4_criterion_559(
            root, history=history, messages=tuple(application_messages)
        )
        if isinstance(result, RuleHandlerOutcome):
            return result
        findings.extend(result)
    return findings


def test_fda_559_accepts_unchanged_contact_party_type_across_sequences(tmp_path, monkeypatch):
    _write_message(tmp_path, "1", _contact_history_message())
    _write_message(tmp_path, "2", _contact_history_message(contact_person="Jane Jones"))
    assert _validate_fda_559_from_test_admission(tmp_path, monkeypatch) == []


def test_fda_559_warns_when_same_contact_party_id_changes_type(tmp_path, monkeypatch):
    _write_message(tmp_path, "1", _contact_history_message())
    _write_message(
        tmp_path, "2",
        _contact_history_message(contact_type="us_submission_contact_type_2"),
    )
    result = _validate_fda_559_from_test_admission(tmp_path, monkeypatch)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-559"
    assert result[0].severity == "WARNING"
    assert "changed its type" in result[0].message
    assert "original_sequence=1" in result[0].technical_detail
    assert "new_sequence=2" in result[0].technical_detail


def test_fda_559_allows_new_contact_party_id_for_a_new_role(tmp_path, monkeypatch):
    _write_message(tmp_path, "1", _contact_history_message())
    _write_message(
        tmp_path, "2",
        _contact_history_message(
            party_id="contact-2",
            contact_type="us_submission_contact_type_2",
        ),
    )
    assert _validate_fda_559_from_test_admission(tmp_path, monkeypatch) == []


def test_fda_559_scopes_contact_history_to_application_identity(tmp_path, monkeypatch):
    _write_message(tmp_path, "1", _contact_history_message())
    _write_message(
        tmp_path, "2",
        _contact_history_message(
            contact_type="us_submission_contact_type_2",
            application_root="other-app-root",
            application_number="654321",
        ),
    )
    assert _validate_fda_559_from_test_admission(tmp_path, monkeypatch) == []


def test_fda_559_detects_type_change_within_same_submission_unit(tmp_path, monkeypatch):
    first = _contact_history_message()
    second_party = (
        _contact_history_message(
            contact_type="us_submission_contact_type_2"
        ).split("<contactParty>", 1)[1].split("</contactParty>", 1)[0]
    )
    xml = first.replace(
        "</callBackContact>",
        "<contactParty>" + second_party + "</contactParty></callBackContact>",
        1,
    )
    _write_message(tmp_path, "1", xml)
    result = _validate_fda_559_from_test_admission(tmp_path, monkeypatch)
    assert any(item.rule_id == "US-eCTD4-559" for item in result)


def test_fda_559_missing_contact_party_identity_is_not_evaluable(tmp_path, monkeypatch):
    xml = (
        "<message><submissionUnit><componentOf1><sequenceNumber value='1'/>"
        "<submission><componentOf><application><id><item root='app-root' "
        "extension='123456'/></id></application></componentOf><callBackContact>"
        "<contactParty><code code='us_submission_contact_type_1' "
        "codeSystem='1.2.3'/></contactParty></callBackContact>"
        "</submission></componentOf1></submissionUnit></message>"
    )
    _write_message(tmp_path, "1", xml)
    result = _validate_fda_559_from_test_admission(tmp_path, monkeypatch)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_559_malformed_xml_without_admission_is_not_evaluable(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    result = validate_fda_v4_criterion_559(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_559_is_not_evaluable_without_admitted_history_even_when_messages_exist(tmp_path):
    _write_message(tmp_path, "1", _contact_history_message())
    result = validate_fda_v4_criterion_559(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "source-verified reviewer-admitted" in result.detail


def test_fda_559_profile_fails_closed_without_typed_admitted_history(tmp_path):
    _write_message(tmp_path, "1", _contact_history_message())
    _write_message(
        tmp_path, "2",
        _contact_history_message(contact_type="us_submission_contact_type_2"),
    )
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )
    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-559"
    )
    assert execution["status"] == "not_evaluable"
    assert execution["finding_count"] == 0
    assert not any(item.rule_id == "US-eCTD4-559" for item in findings)


def _activity_history_message(
    *,
    sequence="1",
    activity_uuid="20b45e49-a226-4bd4-a716-bb54eba3b0ed",
    submission_type="us_submission_type_1",
    application_root="app-root",
    application_number="123456",
    legacy_sequence=None,
):
    legacy_item = (
        f"<item root='2.16.840.1.113883.3.989.5.1.2.2.1.16.1' extension='{legacy_sequence}'/>"
        if legacy_sequence is not None else ""
    )
    return (
        "<message><submissionUnit><id root='submission-unit-1'/>"
        "<componentOf1>"
        f"<sequenceNumber value='{sequence}'/><submission>"
        f"<id><item root='{activity_uuid}'/>{legacy_item}</id>"
        f"<code code='{submission_type}' "
        "codeSystem='2.16.840.1.113883.3.989.5.1.2.2.1.12.5'/>"
        "<componentOf><application><id><item "
        f"root='{application_root}' extension='{application_number}'/>"
        "</id></application></componentOf>"
        "</submission></componentOf1></submissionUnit></message>"
    )


def test_fda_561_accepts_same_submission_type_across_activity_sequences(tmp_path):
    _write_message(tmp_path, "1", _activity_history_message(sequence="1"))
    _write_message(tmp_path, "2", _activity_history_message(sequence="2"))
    assert validate_fda_v4_criterion_561(tmp_path) == []


def test_fda_561_reports_changed_submission_type_in_same_activity(tmp_path):
    _write_message(tmp_path, "1", _activity_history_message(sequence="1"))
    _write_message(
        tmp_path, "2",
        _activity_history_message(sequence="2", submission_type="us_submission_type_3"),
    )
    result = validate_fda_v4_criterion_561(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-561"
    assert result[0].severity == "ERROR"
    assert "changed Submission Type" in result[0].message
    assert "original_sequence=1" in result[0].technical_detail
    assert "new_sequence=2" in result[0].technical_detail


def test_fda_561_scopes_activity_history_to_application_identity(tmp_path):
    _write_message(tmp_path, "1", _activity_history_message(sequence="1"))
    _write_message(
        tmp_path, "2",
        _activity_history_message(
            sequence="2", submission_type="us_submission_type_3",
            application_root="other-app", application_number="654321",
        ),
    )
    assert validate_fda_v4_criterion_561(tmp_path) == []


def test_fda_561_scopes_history_to_submission_activity_uuid(tmp_path):
    _write_message(tmp_path, "1", _activity_history_message(sequence="1"))
    _write_message(
        tmp_path, "2",
        _activity_history_message(
            sequence="2", activity_uuid="f6e34476-8288-43f2-a2ea-5860d19fcf32",
            submission_type="us_submission_type_3",
        ),
    )
    assert validate_fda_v4_criterion_561(tmp_path) == []


def test_fda_561_supports_first_v4_message_for_legacy_activity(tmp_path):
    _write_message(
        tmp_path, "11",
        _activity_history_message(sequence="11", submission_type="us_submission_type_3",
                                  legacy_sequence="0010"),
    )
    _write_message(
        tmp_path, "12",
        _activity_history_message(sequence="12", submission_type="us_submission_type_3"),
    )
    assert validate_fda_v4_criterion_561(tmp_path) == []


def test_fda_561_is_not_evaluable_when_activity_uuid_is_missing(tmp_path):
    xml = _activity_history_message(activity_uuid="not-a-uuid")
    _write_message(tmp_path, "1", xml)
    result = validate_fda_v4_criterion_561(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_561_is_not_evaluable_without_fda_submission_type_oid(tmp_path):
    xml = _activity_history_message().replace(
        "2.16.840.1.113883.3.989.5.1.2.2.1.12.5", "1.2.3"
    )
    _write_message(tmp_path, "1", xml)
    result = validate_fda_v4_criterion_561(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_561_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-561"):
        validate_fda_v4_criterion_561(tmp_path)


def test_fda_561_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _activity_history_message(sequence="1"))
    _write_message(
        tmp_path, "2",
        _activity_history_message(sequence="2", submission_type="us_submission_type_3"),
    )
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log,
        as_of_date="2027-01-16",
        fda_history_manifest_path=_write_fda_history_manifest(tmp_path),
    )
    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-561"
    )
    assert execution["status"] == "executed", execution
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-561" for item in findings)

def _grouped_submission_message(types):
    oid = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
    entries = "".join(
        "<componentOf1><sequenceNumber value='1'/><submission>"
        f"<code code='{value}' codeSystem='{oid}'/>"
        "<componentOf><application><id><item root='app' extension='123456'/>"
        "</id></application></componentOf></submission></componentOf1>"
        for value in types
    )
    return "<message><submissionUnit>" + entries + "</submissionUnit></message>"


def test_fda_507_accepts_grouped_submissions_with_same_type(tmp_path):
    _write_message(tmp_path, "1", _grouped_submission_message(
        ["us_submission_type_3", "us_submission_type_3"]
    ))
    assert validate_fda_v4_criterion_507(tmp_path) == []


def test_fda_507_reports_mixed_types_in_grouped_submission(tmp_path):
    _write_message(tmp_path, "1", _grouped_submission_message(
        ["us_submission_type_3", "us_submission_type_4"]
    ))
    result = validate_fda_v4_criterion_507(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-507"
    assert result[0].severity == "ERROR"
    assert "grouped Submission 2" in result[0].message


def test_fda_507_ignores_single_submission_unit(tmp_path):
    _write_message(tmp_path, "1", _grouped_submission_message(["us_submission_type_3"]))
    assert validate_fda_v4_criterion_507(tmp_path) == []


def test_fda_507_does_not_compare_separate_messages(tmp_path):
    _write_message(tmp_path, "1", _grouped_submission_message(["us_submission_type_3"]))
    _write_message(tmp_path, "2", _grouped_submission_message(["us_submission_type_4"]))
    assert validate_fda_v4_criterion_507(tmp_path) == []


def test_fda_507_is_not_evaluable_without_submission_type_oid(tmp_path):
    xml = _grouped_submission_message(["us_submission_type_3", "us_submission_type_4"])
    xml = xml.replace("2.16.840.1.113883.3.989.5.1.2.2.1.12.5", "1.2.3")
    _write_message(tmp_path, "1", xml)
    result = validate_fda_v4_criterion_507(tmp_path)


def _grouped_application_message(application_types):
    application_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.1.2"
    submission_oid = "2.16.840.1.113883.3.989.5.1.2.2.1.12.5"
    entries = "".join(
        "<componentOf1><submission><id root='20b45e49-a226-4bd4-a716-bb54eba3b0ed'/>"
        "<code code='us_submission_type_3' codeSystem='" + submission_oid + "'/>"
        "<componentOf><application><id><item root='app-" + str(index)
        + "' extension='123456'/></id><code code='" + code
        + "' codeSystem='" + application_oid + "'/></application></componentOf>"
        "</submission></componentOf1>"
        for index, code in enumerate(application_types, start=1)
    )
    return "<message><submissionUnit>" + entries + "</submissionUnit></message>"


def test_fda_509_accepts_grouped_applications_with_same_type(tmp_path):
    _write_message(tmp_path, "1", _grouped_application_message(
        ["us_application_type_1", "us_application_type_1"]
    ))
    assert validate_fda_v4_criterion_509(tmp_path) == []


def test_fda_509_reports_mixed_application_types_in_grouped_submission(tmp_path):
    _write_message(tmp_path, "1", _grouped_application_message(
        ["us_application_type_1", "us_application_type_2"]
    ))
    result = validate_fda_v4_criterion_509(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-509"
    assert result[0].severity == "ERROR"
    assert "grouped Application 2" in result[0].message


def test_fda_509_ignores_single_application_submission_unit(tmp_path):
    _write_message(tmp_path, "1", _grouped_application_message(["us_application_type_1"]))
    assert validate_fda_v4_criterion_509(tmp_path) == []


def test_fda_509_is_not_evaluable_without_fda_application_type_oid(tmp_path):
    xml = _grouped_application_message(["us_application_type_1", "us_application_type_2"])
    xml = xml.replace("2.16.840.1.113883.3.989.5.1.2.2.1.1.2", "1.2.3")
    _write_message(tmp_path, "1", xml)
    result = validate_fda_v4_criterion_509(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_509_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-509"):
        validate_fda_v4_criterion_509(tmp_path)


def test_fda_509_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _grouped_application_message(
        ["us_application_type_1", "us_application_type_2"]
    ))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(tmp_path, profile_path=profile, execution_log=execution_log)
    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-509")
    assert execution["status"] == "executed"
    assert any(item.rule_id == "US-eCTD4-509" for item in findings)


def _one_time_unit_history_message(
    *,
    sequence="1",
    unit_type="us_submission_unit_type_1",
    activity_uuid="20b45e49-a226-4bd4-a716-bb54eba3b0ed",
    application_root="app-root",
    application_number="123456",
):
    xml = _activity_history_message(
        sequence=sequence,
        activity_uuid=activity_uuid,
        application_root=application_root,
        application_number=application_number,
    )
    return xml.replace(
        "<submissionUnit>",
        "<submissionUnit><code code='" + unit_type
        + "' codeSystem='2.16.840.1.113883.3.989.5.1.2.2.1.13.2'/>",
        1,
    )


def test_fda_560_warns_when_original_unit_type_repeats_in_same_activity(tmp_path):
    _write_message(tmp_path, "1", _one_time_unit_history_message(sequence="1"))
    _write_message(tmp_path, "2", _one_time_unit_history_message(sequence="2"))
    result = validate_fda_v4_criterion_560(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-560"
    assert result[0].severity == "WARNING"
    assert "Original" in result[0].message


def test_fda_560_does_not_cross_flag_distinct_one_time_types(tmp_path):
    for sequence, unit_type in [
        ("1", "us_submission_unit_type_3"),
        ("2", "us_submission_unit_type_6"),
        ("3", "us_submission_unit_type_7"),
    ]:
        _write_message(
            tmp_path, sequence,
            _one_time_unit_history_message(sequence=sequence, unit_type=unit_type),
        )
    result = validate_fda_v4_criterion_560(tmp_path)
    assert len(result) == 0


def test_fda_560_allows_repeatable_amendment_and_resubmission_types(tmp_path):
    for sequence, unit_type in [
        ("1", "us_submission_unit_type_4"),
        ("2", "us_submission_unit_type_4"),
        ("3", "us_submission_unit_type_5"),
        ("4", "us_submission_unit_type_5"),
    ]:
        _write_message(
            tmp_path, sequence,
            _one_time_unit_history_message(sequence=sequence, unit_type=unit_type),
        )
    assert validate_fda_v4_criterion_560(tmp_path) == []


def test_fda_560_scopes_one_time_type_to_regulatory_activity_uuid(tmp_path):
    _write_message(tmp_path, "1", _one_time_unit_history_message(sequence="1"))
    _write_message(
        tmp_path, "2",
        _one_time_unit_history_message(
            sequence="2", activity_uuid="f6e34476-8288-43f2-a2ea-5860d19fcf32",
        ),
    )
    assert validate_fda_v4_criterion_560(tmp_path) == []


def test_fda_560_scopes_one_time_type_to_application_identity(tmp_path):
    _write_message(tmp_path, "1", _one_time_unit_history_message(sequence="1"))
    _write_message(
        tmp_path, "2",
        _one_time_unit_history_message(
            sequence="2", application_root="other-app", application_number="654321",
        ),
    )
    assert validate_fda_v4_criterion_560(tmp_path) == []


def test_fda_560_does_not_warn_for_same_sequence_grouped_submission(tmp_path):
    _write_message(tmp_path, "1", _one_time_unit_history_message(sequence="1"))
    _write_message(tmp_path, "1b", _one_time_unit_history_message(sequence="1"))
    assert validate_fda_v4_criterion_560(tmp_path) == []


def test_fda_560_is_not_evaluable_when_activity_uuid_is_missing(tmp_path):
    _write_message(
        tmp_path, "1",
        _one_time_unit_history_message(activity_uuid="not-a-uuid"),
    )
    result = validate_fda_v4_criterion_560(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_507_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-507"):
        validate_fda_v4_criterion_507(tmp_path)


def test_fda_507_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _grouped_submission_message(
        ["us_submission_type_3", "us_submission_type_4"]
    ))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(tmp_path, profile_path=profile, execution_log=execution_log)
    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-507")
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-507" for item in findings)


def test_fda_560_malformed_xml_is_a_failed_execution_not_a_pass(tmp_path):
    _write_message(tmp_path, "1", "<submissionUnit>")
    with pytest.raises(ValueError, match="Could not inspect US-eCTD4-560"):
        validate_fda_v4_criterion_560(tmp_path)


def test_fda_560_is_not_evaluable_without_submission_message(tmp_path):
    result = validate_fda_v4_criterion_560(tmp_path)
    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_560_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_message(tmp_path, "1", _one_time_unit_history_message(sequence="1"))
    _write_message(tmp_path, "2", _one_time_unit_history_message(sequence="2"))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log,
        as_of_date="2027-01-16",
        fda_history_manifest_path=_write_fda_history_manifest(tmp_path),
    )
    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-560"
    )
    assert execution["status"] == "executed", execution
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-560" for item in findings)


@pytest.mark.parametrize(
    "unit_type",
    [
        "us_submission_unit_type_1",  # Original
        "us_submission_unit_type_3",  # Application
        "us_submission_unit_type_6",  # Report
        "us_submission_unit_type_7",  # Correspondence
    ],
)
def test_fda_560_warns_when_each_restricted_type_repeats(tmp_path, unit_type):
    _write_message(
        tmp_path, "1",
        _one_time_unit_history_message(sequence="1", unit_type=unit_type),
    )
    _write_message(
        tmp_path, "2",
        _one_time_unit_history_message(sequence="2", unit_type=unit_type),
    )
    result = validate_fda_v4_criterion_560(tmp_path)
    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-560"
    assert result[0].severity == "WARNING"



def test_fda_527_accepts_extensions_from_official_v93_format_list(tmp_path):
    for name in ("document.pdf", "dataset.XPT", "package.rdata", "image.jpeg", "analysis.qmd"):
        (tmp_path / name).write_bytes(b"fixture")

    assert validate_fda_v4_criterion_527(tmp_path) == []


def test_fda_527_warns_for_missing_and_unlisted_extensions(tmp_path):
    (tmp_path / "README").write_text("fixture", encoding="utf-8")
    (tmp_path / "payload.unlisted").write_bytes(b"fixture")

    result = validate_fda_v4_criterion_527(tmp_path)

    assert len(result) == 2
    assert {item.rule_id for item in result} == {"US-eCTD4-527"}
    assert {item.severity for item in result} == {"WARNING"}
    assert {item.path for item in result} == {"README", "payload.unlisted"}
    assert all("v9.3" in item.message for item in result)


def test_fda_527_ignores_directories_and_symlinked_files(tmp_path):
    (tmp_path / "folder.with.dot").mkdir()
    target = tmp_path / "unlisted.bad"
    target.write_bytes(b"fixture")
    link = tmp_path / "linked.bad"
    link.symlink_to(target)

    result = validate_fda_v4_criterion_527(tmp_path)

    assert len(result) == 1
    assert result[0].path == "unlisted.bad"


def test_fda_527_returns_not_evaluable_for_empty_package(tmp_path):
    result = validate_fda_v4_criterion_527(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"


def test_fda_527_is_wired_through_the_selected_fda_profile(tmp_path):
    (tmp_path / "1").mkdir()
    _write_valid_pdf(tmp_path / "1" / "valid.pdf")
    (tmp_path / "1" / "invalid.bad").write_bytes(b"fixture")
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-527")
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-527" for item in findings)



def test_fda_528_warns_for_empty_leaf_folder_but_not_its_parent(tmp_path):
    parent = tmp_path / "1" / "m1"
    empty = parent / "empty"
    empty.mkdir(parents=True)

    result = validate_fda_v4_criterion_528(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-528"
    assert result[0].severity == "WARNING"
    assert result[0].path == "1/m1/empty"


def test_fda_528_does_not_warn_for_folders_containing_files_or_subfolders(tmp_path):
    folder = tmp_path / "1" / "m1"
    nested = folder / "nested"
    nested.mkdir(parents=True)
    _write_valid_pdf(folder / "document.pdf")
    (nested / "data.csv").write_bytes(b"fixture")

    assert validate_fda_v4_criterion_528(tmp_path) == []


def test_fda_528_warns_when_the_selected_package_root_is_empty(tmp_path):
    result = validate_fda_v4_criterion_528(tmp_path)

    assert len(result) == 1
    assert result[0].path == "."


def test_fda_528_is_wired_through_the_selected_fda_profile(tmp_path):
    empty = tmp_path / "1" / "m1" / "empty"
    empty.mkdir(parents=True)
    _write_valid_pdf(tmp_path / "1" / "m1" / "document.pdf")
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-528")
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-528" for item in findings)



def _write_valid_pdf(path: Path, *, password: str | None = None) -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    if password:
        writer.encrypt(password)
    with path.open("wb") as stream:
        writer.write(stream)


def test_fda_529_accepts_processable_pdf_contents(tmp_path):
    _write_valid_pdf(tmp_path / "readable.pdf")

    assert validate_fda_v4_criterion_529(tmp_path) == []


def test_fda_529_warns_for_corrupt_pdf_contents(tmp_path):
    broken = tmp_path / "corrupt.pdf"
    broken.write_bytes(b"%PDF-1.7\nnot a valid PDF document")

    result = validate_fda_v4_criterion_529(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-529"
    assert result[0].severity == "WARNING"
    assert result[0].path == "corrupt.pdf"


def test_fda_529_is_not_applicable_when_package_has_no_pdf(tmp_path):
    (tmp_path / "readme.txt").write_text("not a PDF", encoding="utf-8")

    result = validate_fda_v4_criterion_529(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_applicable"


def test_fda_529_does_not_misclassify_password_protected_pdf_as_corrupt(tmp_path):
    _write_valid_pdf(tmp_path / "locked.pdf", password="secret")

    result = validate_fda_v4_criterion_529(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail


def test_fda_529_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_valid_pdf(tmp_path / "valid.pdf")
    (tmp_path / "corrupt.pdf").write_bytes(b"%PDF-1.7\\ninvalid")
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-529")
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-529" for item in findings)



def _write_pdf_with_font(
    path: Path, base_font: str, *, embedded: bool = False, used: bool = True
) -> None:
    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject(base_font),
    })
    if embedded:
        font_stream = DecodedStreamObject()
        font_stream.set_data(b"synthetic embedded font program")
        font_stream_ref = writer._add_object(font_stream)
        descriptor = DictionaryObject({
            NameObject("/Type"): NameObject("/FontDescriptor"),
            NameObject("/FontName"): NameObject(base_font),
            NameObject("/FontFile2"): font_stream_ref,
        })
        font[NameObject("/FontDescriptor")] = writer._add_object(descriptor)
    font_ref = writer._add_object(font)
    font_resources = DictionaryObject({NameObject("/F1"): font_ref})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): font_resources
    })
    content = DecodedStreamObject()
    content.set_data(
        b"BT /F1 12 Tf (Hello) Tj ET" if used else b"BT ET"
    )
    page[NameObject("/Contents")] = writer._add_object(content)
    with path.open("wb") as stream:
        writer.write(stream)


def test_fda_530_accepts_fda_standard_font_without_embedding(tmp_path):
    _write_pdf_with_font(tmp_path / "standard.pdf", "/ArialMT")

    assert validate_fda_v4_criterion_530(tmp_path) == []


def test_fda_530_warns_for_used_nonstandard_font_without_embedding(tmp_path):
    _write_pdf_with_font(tmp_path / "custom.pdf", "/CustomSans")

    result = validate_fda_v4_criterion_530(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-530"
    assert result[0].severity == "WARNING"
    assert result[0].path == "custom.pdf"
    assert "CustomSans" in result[0].message


def test_fda_530_accepts_nonstandard_font_with_embedded_program(tmp_path):
    _write_pdf_with_font(tmp_path / "embedded.pdf", "/CustomSans", embedded=True)

    assert validate_fda_v4_criterion_530(tmp_path) == []


def test_fda_530_ignores_unreferenced_font_resources(tmp_path):
    _write_pdf_with_font(tmp_path / "unused.pdf", "/CustomSans", used=False)

    assert validate_fda_v4_criterion_530(tmp_path) == []


def test_fda_530_is_not_applicable_when_package_has_no_pdf(tmp_path):
    (tmp_path / "readme.txt").write_text("not a PDF", encoding="utf-8")

    result = validate_fda_v4_criterion_530(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_applicable"


def test_fda_530_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_pdf_with_font(tmp_path / "custom.pdf", "/CustomSans")
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-530")
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-530" for item in findings)


def _write_encrypted_pdf(path: Path, *, permissions_flag: int, user_password: str = "") -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.encrypt(
        user_password=user_password,
        owner_password="owner-secret",
        permissions_flag=permissions_flag,
    )
    with path.open("wb") as stream:
        writer.write(stream)


def test_fda_531_warns_when_reviewer_actions_are_restricted(tmp_path):
    _write_encrypted_pdf(tmp_path / "restricted.pdf", permissions_flag=0)

    result = validate_fda_v4_criterion_531(tmp_path)

    assert len(result) == 1
    assert result[0].rule_id == "US-eCTD4-531"
    assert result[0].severity == "WARNING"
    assert "printing" in result[0].message
    assert "text and graphics extraction" in result[0].message


def test_fda_531_accepts_encrypted_pdf_with_required_reviewer_permissions(tmp_path):
    required_permissions = sum(1 << (bit - 1) for bit in (3, 4, 5, 6, 9))
    _write_encrypted_pdf(
        tmp_path / "permitted.pdf",
        permissions_flag=required_permissions,
    )

    assert validate_fda_v4_criterion_531(tmp_path) == []


def test_fda_531_marks_password_protected_pdf_not_evaluable(tmp_path):
    _write_encrypted_pdf(
        tmp_path / "locked.pdf",
        permissions_flag=0,
        user_password="secret",
    )

    result = validate_fda_v4_criterion_531(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail


def test_fda_531_does_not_flag_recognized_fda_forms(tmp_path):
    _write_encrypted_pdf(
        tmp_path / "FDA Form 1571.pdf",
        permissions_flag=0,
    )

    assert validate_fda_v4_criterion_531(tmp_path) == []


def test_fda_531_is_not_applicable_when_package_has_no_pdf(tmp_path):
    (tmp_path / "readme.txt").write_text("not a PDF", encoding="utf-8")

    result = validate_fda_v4_criterion_531(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_applicable"


def test_fda_531_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_encrypted_pdf(tmp_path / "restricted.pdf", permissions_flag=0)
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log
    )

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-531")
    assert execution["status"] == "executed"
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-531" for item in findings)


@pytest.mark.parametrize("criterion", ["US-eCTD4-560", "US-eCTD4-561"])
def test_fda_activity_history_rules_fail_closed_without_admission_manifest(tmp_path, criterion):
    _write_message(tmp_path, "1", _activity_history_message(sequence="1"))
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    validate_submission(
        tmp_path, profile_path=profile, execution_log=execution_log,
        as_of_date="2027-01-16",
    )
    execution = next(item for item in execution_log if item["rule_id"] == criterion)
    assert execution["status"] == "not_evaluable"
    assert "fda_history_manifest_path" in execution["detail"]


def _write_pdf_with_version(path: Path, version: str) -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.pdf_header = f"%PDF-{version}".encode("ascii")
    with path.open("wb") as stream:
        writer.write(stream)


def test_fda_532_accepts_pdf_versions_14_through_17(tmp_path):
    for version in ("1.4", "1.5", "1.6", "1.7"):
        _write_pdf_with_version(tmp_path / f"accepted-{version}.pdf", version)

    assert validate_fda_v4_criterion_532(tmp_path) == []


def test_fda_532_warns_for_pdf_version_below_14(tmp_path):
    _write_pdf_with_version(tmp_path / "legacy.pdf", "1.3")

    findings = validate_fda_v4_criterion_532(tmp_path)

    assert len(findings) == 1
    assert findings[0].rule_id == "US-eCTD4-532"
    assert findings[0].severity == "WARNING"
    assert "1.3" in findings[0].message


def test_fda_532_warns_for_pdf_20_catalog_version_override(tmp_path):
    from pypdf.generic import NameObject

    path = tmp_path / "pdf20.pdf"
    _write_pdf_with_version(path, "1.7")
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(path)
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    writer._root_object[NameObject("/Version")] = NameObject("/2.0")
    with path.open("wb") as stream:
        writer.write(stream)

    findings = validate_fda_v4_criterion_532(tmp_path)

    assert len(findings) == 1
    assert findings[0].rule_id == "US-eCTD4-532"
    assert "2.0" in findings[0].message


def test_fda_532_no_pdfs_is_not_applicable(tmp_path):
    result = validate_fda_v4_criterion_532(tmp_path)

    assert isinstance(result, RuleHandlerOutcome)
    assert result.status == "not_applicable"


def test_fda_532_is_wired_through_the_selected_fda_profile(tmp_path):
    _write_pdf_with_version(tmp_path / "unsupported.pdf", "1.3")
    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        tmp_path,
        profile_path=profile,
        execution_log=execution_log,
    )

    execution = next(
        item for item in execution_log if item["rule_id"] == "US-eCTD4-532"
    )
    assert execution["status"] == "executed", execution
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-532" for item in findings)



def test_fda_536_is_wired_through_the_selected_fda_profile(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    annotation = DictionaryObject()
    annotation.update({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Text"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/Contents"): TextStringObject("Review note"),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with (tmp_path / "annotated.pdf").open("wb") as stream:
        writer.write(stream)

    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(tmp_path, profile_path=profile, execution_log=execution_log)

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-536")
    assert execution["status"] == "skipped_not_implemented", execution
    assert execution["finding_count"] == 0
    assert not any(item.rule_id == "US-eCTD4-536" for item in findings)
    assert "partial_infrastructure" in execution["detail"]



def test_fda_534_is_wired_through_the_selected_fda_profile(tmp_path):
    from pypdf.generic import Fit, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    writer.add_outline_item("Section", page, fit=Fit.xyz(0, 72, None))
    writer._root_object[NameObject("/PageMode")] = NameObject("/UseOutlines")
    with (tmp_path / "bookmarks.pdf").open("wb") as stream:
        writer.write(stream)

    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(tmp_path, profile_path=profile, execution_log=execution_log)

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-534")
    assert execution["status"] == "executed", execution
    assert execution["finding_count"] == 0
    assert not any(item.rule_id == "US-eCTD4-534" for item in findings)



def test_fda_538_is_wired_through_the_selected_fda_profile(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark_reference = writer.add_outline_item("External reference", page)
    item = bookmark_reference.get_object()
    item.pop("/Dest", None)
    action = DictionaryObject()
    action.update({
        NameObject("/S"): NameObject("/GoToR"),
        NameObject("/F"): TextStringObject("absent.pdf"),
        NameObject("/D"): ArrayObject([NameObject("/Fit")]),
    })
    item[NameObject("/A")] = writer._add_object(action)
    with (tmp_path / "source.pdf").open("wb") as stream:
        writer.write(stream)

    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(tmp_path, profile_path=profile, execution_log=execution_log)

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-538")
    assert execution["status"] == "executed", execution
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-538" for item in findings)



def test_fda_539_is_wired_through_the_selected_fda_profile(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark_reference = writer.add_outline_item("Remote PDF", page)
    item = bookmark_reference.get_object()
    item.pop("/Dest", None)
    action = DictionaryObject()
    action.update({
        NameObject("/S"): NameObject("/GoToR"),
        NameObject("/F"): TextStringObject("corrupt.pdf"),
        NameObject("/D"): ArrayObject([NameObject("/Fit")]),
    })
    item[NameObject("/A")] = writer._add_object(action)
    with (tmp_path / "bookmarks.pdf").open("wb") as stream:
        writer.write(stream)
    (tmp_path / "corrupt.pdf").write_bytes(b"%PDF-1.7\nnot a valid PDF structure")

    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(tmp_path, profile_path=profile, execution_log=execution_log)

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-539")
    assert execution["status"] == "not_evaluable", execution
    assert execution["finding_count"] == 1
    assert "corrupt.pdf" in execution["detail"]
    assert any(item.rule_id == "US-eCTD4-539" for item in findings)


def test_fda_550_is_wired_through_the_selected_fda_profile(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    action = DictionaryObject({
        NameObject("/S"): NameObject("/URI"),
        NameObject("/URI"): TextStringObject("https://example.invalid"),
    })
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/A"): writer._add_object(action),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with (tmp_path / "external-link.pdf").open("wb") as stream:
        writer.write(stream)

    profile = Path(__file__).resolve().parents[1] / "profiles" / "fda_ectd_4_0.yaml"
    execution_log = []
    findings = validate_submission(tmp_path, profile_path=profile, execution_log=execution_log)

    execution = next(item for item in execution_log if item["rule_id"] == "US-eCTD4-550")
    assert execution["finding_count"] == 1
    assert any(item.rule_id == "US-eCTD4-550" for item in findings)
