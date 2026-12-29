from open_ectd_validator.v4.application_history import V4ApplicationHistory, snapshot_message
from open_ectd_validator.v4.context_lifecycle import (
    project_admitted_application_history,
    project_current_contexts,
)
from open_ectd_validator.v4.models import V4ContextOfUse, V4Message, V4SubmissionUnit



def _project(messages):
    return project_current_contexts(messages, history_complete=True)


def test_projection_requires_explicit_history_completeness_attestation():
    result = project_current_contexts([_message(1, _context("cou-1"))])
    assert result.status == "not_evaluable"
    assert any("completeness was not explicitly attested" in error for error in result.errors)


def test_projection_allows_sparse_lifecycle_message_sequences_when_history_is_attested():
    # A complete application can contain sequences with no lifecycle message.
    result = project_current_contexts(
        [_message(1, _context("cou-1")), _message(3, _context("cou-3"))],
        history_complete=True,
    )
    assert result.status == "resolved"
    assert {item.context.context_of_use_id for item in result.current_contexts} == {"cou-1", "cou-3"}




def test_admitted_history_projection_matches_the_exact_snapshot_inventory():
    message = _message(1, _context("cou-1"))
    history = V4ApplicationHistory(
        application_id="app-1",
        snapshots=(snapshot_message(message),),
        issues=(),
        complete=True,
        completeness_basis="source_verified_admitted_from_sequence_one",
    )

    result = project_admitted_application_history(history, [message])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["cou-1"]


def test_admitted_history_projection_rejects_a_different_or_partial_message_set():
    first = _message(1, _context("cou-1"))
    second = _message(2, _context("cou-2"))
    history = V4ApplicationHistory(
        application_id="app-1",
        snapshots=(snapshot_message(first), snapshot_message(second)),
        issues=(),
        complete=True,
        completeness_basis="source_verified_admitted_from_sequence_one",
    )

    result = project_admitted_application_history(history, [first])

    assert result.status == "not_evaluable"
    assert any("do not exactly match" in error for error in result.errors)


def test_admitted_history_projection_rejects_non_admitted_completeness_basis():
    message = _message(1, _context("cou-1"))
    history = V4ApplicationHistory(
        application_id="app-1",
        snapshots=(snapshot_message(message),),
        issues=(),
        complete=True,
        completeness_basis="observed_from_sequence_one",
    )

    result = project_admitted_application_history(history, [message])

    assert result.status == "not_evaluable"
    assert any("not assembled from source-verified" in error for error in result.errors)

def _context(
    context_id, *, status="active", related=(), document_id="__default__",
    code="m5-32", code_system="1.2.3.4",
    keyword_pairs=(("study-123", "1.2.3.5"),),
):
    if document_id == "__default__":
        document_id = f"doc-{context_id}" if status == "active" else None
    return V4ContextOfUse(
        context_of_use_id=context_id,
        document_reference_id=document_id,
        status_code=status,
        related_context_of_use_ids=tuple(related),
        code=code,
        code_system=code_system,
        keyword_pairs=tuple(keyword_pairs),
    )


def _message(sequence, *contexts):
    return V4Message(
        message_id=f"message-{sequence}",
        application_id="app-1",
        submission_unit=V4SubmissionUnit(
            submission_unit_id=f"unit-{sequence}",
            sequence_number=sequence,
            context_of_use=tuple(contexts),
        ),
    )


def test_projection_keeps_active_unreplaced_contexts():
    result = _project([_message(1, _context("cou-1"))])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["cou-1"]
    assert result.suspended_context_ids == ()
    assert result.replaced_context_ids == ()


def test_projection_excludes_suspended_context_after_same_id_update():
    result = _project([
        _message(1, _context("cou-1")),
        _message(2, _context("cou-1", status="suspended")),
    ])

    assert result.status == "resolved"
    assert result.current_contexts == ()
    assert result.suspended_context_ids == ("cou-1",)


def test_projection_marks_replaced_context_obsolete_in_effective_view():
    result = _project([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",))),
    ])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new"]
    assert result.replaced_context_ids == ("old",)


def test_projection_supports_one_to_many_replacement():
    result = _project([
        _message(1, _context("old")),
        _message(
            2,
            _context("new-a", related=("old",)),
            _context("new-b", related=("old",)),
        ),
    ])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new-a", "new-b"]
    assert result.replaced_context_ids == ("old",)


def test_projection_supports_many_to_one_replacement():
    result = _project([
        _message(1, _context("old-a"), _context("old-b")),
        _message(2, _context("new", related=("old-a", "old-b"))),
    ])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new"]
    assert result.replaced_context_ids == ("old-a", "old-b")


def test_projection_is_not_evaluable_for_unresolved_replacement_reference():
    result = _project([
        _message(2, _context("new", related=("missing",))),
    ])

    assert result.status == "not_evaluable"
    assert any("unknown or non-prior CoU" in error for error in result.errors)


def test_projection_is_not_evaluable_for_unknown_status():
    result = _project([
        _message(1, _context("cou-1", status="obsolete")),
    ])

    assert result.status == "not_evaluable"
    assert any("unknown or missing status" in error for error in result.errors)


def test_projection_is_not_evaluable_for_active_context_without_document():
    result = _project([
        _message(1, _context("cou-1", document_id=None)),
    ])

    assert result.status == "not_evaluable"
    assert any("no Document Reference" in error for error in result.errors)


def test_projection_is_not_evaluable_for_duplicate_sequence_numbers():
    result = _project([
        _message(1, _context("cou-1")),
        _message(1, _context("cou-2")),
    ])

    assert result.status == "not_evaluable"
    assert any("more than one message" in error for error in result.errors)


def test_projection_uses_sequence_order_not_input_order():
    result = _project([
        _message(2, _context("new", related=("old",))),
        _message(1, _context("old")),
    ])

    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new"]



def test_projection_rejects_replacement_when_context_of_use_code_changes():
    result = _project([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",), code="m5-33")),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_rejects_replacement_when_context_code_system_changes():
    result = _project([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",), code_system="9.9.9")),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_rejects_replacement_when_keyword_code_changes():
    result = _project([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",), keyword_pairs=(("study-456", "1.2.3.5"),))),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_rejects_replacement_when_keyword_code_system_changes():
    result = _project([
        _message(1, _context("old")),
        _message(2, _context("new", related=("old",), keyword_pairs=(("study-123", "9.9.9"),))),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_preserves_keyword_multiplicity_in_group_identity():
    result = _project([
        _message(1, _context("old", keyword_pairs=(("study-123", "1.2.3.5"), ("study-123", "1.2.3.5")))),
        _message(2, _context("new", related=("old",), keyword_pairs=(("study-123", "1.2.3.5"),))),
    ])
    assert result.status == "not_evaluable"
    assert any("changes the coded context group" in error for error in result.errors)


def test_projection_rejects_replacement_when_group_identity_is_incomplete():
    result = _project([
        _message(1, _context("old", code=None)),
        _message(2, _context("new", related=("old",), code=None)),
    ])
    assert result.status == "not_evaluable"
    assert any("identity is incomplete" in error for error in result.errors)


def test_projection_rejects_replacement_of_previously_suspended_context():
    result = _project([
        _message(1, _context("old")),
        _message(2, _context("old", status="suspended")),
        _message(3, _context("new", related=("old",))),
    ])
    assert result.status == "not_evaluable"
    assert any("was not active" in error for error in result.errors)


def test_projection_rejects_replacing_same_context_again_in_later_sequence():
    result = _project([
        _message(1, _context("old")),
        _message(2, _context("new-a", related=("old",))),
        _message(3, _context("new-b", related=("old",))),
    ])
    assert result.status == "not_evaluable"
    assert any("already replaced in an earlier sequence" in error for error in result.errors)


def test_projection_allows_keyword_order_to_differ_when_group_is_identical():
    result = _project([
        _message(1, _context("old", keyword_pairs=(("study-123", "1.2.3.5"), ("indication-a", "1.2.3.6")))),
        _message(2, _context("new", related=("old",), keyword_pairs=(("indication-a", "1.2.3.6"), ("study-123", "1.2.3.5")))),
    ])
    assert result.status == "resolved"
    assert [item.context.context_of_use_id for item in result.current_contexts] == ["new"]


def test_official_ich_v17_xml_parser_to_lifecycle_projection_when_configured(tmp_path):
    """Exercise schema validation, XML parsing and lifecycle projection end to end.

    The official ICH package is intentionally supplied by the operator/CI
    environment rather than vendored into this repository. Without it, this
    integration test is skipped and model-level lifecycle tests remain active.
    """
    import os
    from pathlib import Path

    import pytest
    from lxml import etree

    from open_ectd_validator.v4.message_parser import parse_v4_message
    from open_ectd_validator.v4.schema import inspect_schema_package, load_v4_schema, validate_v4_message

    package_root_value = os.environ.get("OPEN_ECTD_ICH_V4_SCHEMA_ROOT")
    if not package_root_value:
        pytest.skip("Official ICH v1.7 package not mounted in this environment.")

    fixture = Path(__file__).parent / "fixtures" / "v4_0" / "ich_v17_valid_message.xml"
    package = inspect_schema_package(package_root_value)
    entry = package.schemas / "PORP_IN000001UV.xsd"
    assert entry.is_file()
    schema = load_v4_schema(entry, package_root=package.root)

    first_path = tmp_path / "sequence-1.xml"
    second_path = tmp_path / "sequence-2.xml"
    first_path.write_bytes(fixture.read_bytes())

    document = etree.parse(str(fixture), etree.XMLParser(resolve_entities=False, no_network=True))
    root = document.getroot()
    sequence_nodes = root.xpath("//*[local-name()='sequenceNumber']")
    assert len(sequence_nodes) == 1
    sequence_nodes[0].set("value", "2")
    context_nodes = root.xpath("//*[local-name()='contextOfUse']")
    assert len(context_nodes) == 1
    context_status = context_nodes[0].xpath("./*[local-name()='statusCode']")
    assert len(context_status) == 1
    context_status[0].set("code", "suspended")
    document.write(str(second_path), encoding="UTF-8", xml_declaration=True)

    assert validate_v4_message(first_path, schema) == []
    assert validate_v4_message(second_path, schema) == []

    first = parse_v4_message(first_path, implementation_guide_version="1.7")
    second = parse_v4_message(second_path, implementation_guide_version="1.7")
    assert first.application_id == second.application_id
    assert first.submission_unit.context_of_use[0].context_of_use_id == second.submission_unit.context_of_use[0].context_of_use_id
    assert first.submission_unit.context_of_use[0].status_code == "active"
    assert second.submission_unit.context_of_use[0].status_code == "suspended"

    projection = _project((first, second))
    assert projection.status == "resolved"
    assert projection.current_contexts == ()
    assert projection.suspended_context_ids == (
        first.submission_unit.context_of_use[0].context_of_use_id,
    )



def test_official_ich_v17_xml_replacement_relationships_project_end_to_end(tmp_path):
    """Validate and parse real v1.7-shaped replacement XML for 1:N and N:1."""
    import copy
    import os
    from pathlib import Path

    import pytest
    from lxml import etree

    from open_ectd_validator.v4.message_parser import parse_v4_message
    from open_ectd_validator.v4.schema import inspect_schema_package, load_v4_schema, validate_v4_message

    package_root_value = os.environ.get("OPEN_ECTD_ICH_V4_SCHEMA_ROOT")
    if not package_root_value:
        pytest.skip("Official ICH v1.7 package not mounted in this environment.")

    fixture = Path(__file__).parent / "fixtures" / "v4_0" / "ich_v17_valid_message.xml"
    package = inspect_schema_package(package_root_value)
    schema = load_v4_schema(
        package.schemas / "PORP_IN000001UV.xsd",
        package_root=package.root,
    )

    def make_message(sequence, context_ids, replacements):
        document = etree.parse(
            str(fixture),
            etree.XMLParser(resolve_entities=False, no_network=True),
        )
        root = document.getroot()
        unit = root.xpath("//*[local-name()='submissionUnit']")[0]
        sequence_node = root.xpath("//*[local-name()='sequenceNumber']")[0]
        sequence_node.set("value", str(sequence))

        original_component = root.xpath(
            "//*[local-name()='submissionUnit']/*[local-name()='component'][*[local-name()='contextOfUse']]"
        )[0]
        template = original_component
        unit.remove(original_component)

        for index, context_id in enumerate(context_ids):
            component = copy.deepcopy(template)
            context = component.xpath("./*[local-name()='contextOfUse']")[0]
            context.xpath("./*[local-name()='id']")[0].set("root", context_id)
            for replacement_id in replacements.get(context_id, ()):
                replacement = etree.Element(
                    "{urn:hl7-org:v3}replacementOf",
                    typeCode="RPLC",
                )
                related = etree.SubElement(
                    replacement, "{urn:hl7-org:v3}relatedContextOfUse"
                )
                etree.SubElement(
                    related,
                    "{urn:hl7-org:v3}id",
                    root=replacement_id,
                )
                # The published message structure places replacementOf before
                # derivedFrom within Context of Use.
                derived = context.xpath("./*[local-name()='derivedFrom']")
                insert_at = context.index(derived[0]) if derived else len(context)
                context.insert(insert_at, replacement)
            priority = component.xpath("./*[local-name()='priorityNumber']")[0]
            priority.set("value", str(index + 1))
            unit.insert(unit.index(root.xpath(
                "//*[local-name()='componentOf1']"
            )[0]), component)

        return document

    scenarios = (
        # One prior CoU is replaced by two current CoUs.
        (("old",), ("new-a", "new-b"), {"new-a": ("old",), "new-b": ("old",)}),
        # Two prior CoUs are replaced by one current CoU.
        (("old-a", "old-b"), ("new",), {"new": ("old-a", "old-b")}),
        # Two prior CoUs are replaced by two current CoUs (many-to-many).
        (
            ("old-a", "old-b"),
            ("new-a", "new-b"),
            {"new-a": ("old-a", "old-b"), "new-b": ("old-a", "old-b")},
        ),
    )

    for case_index, (old_ids, new_ids, replacements) in enumerate(scenarios, start=1):
        first_doc = make_message(1, old_ids, {})
        second_doc = make_message(2, new_ids, replacements)
        first_path = tmp_path / f"replacement-{case_index}-sequence-1.xml"
        second_path = tmp_path / f"replacement-{case_index}-sequence-2.xml"
        first_doc.write(str(first_path), encoding="UTF-8", xml_declaration=True)
        second_doc.write(str(second_path), encoding="UTF-8", xml_declaration=True)

        assert validate_v4_message(first_path, schema) == []
        assert validate_v4_message(second_path, schema) == []

        first = parse_v4_message(first_path, implementation_guide_version="1.7")
        second = parse_v4_message(second_path, implementation_guide_version="1.7")
        assert set(
            context.context_of_use_id
            for context in second.submission_unit.context_of_use
        ) == set(new_ids)
        assert {
            context.context_of_use_id: context.related_context_of_use_ids
            for context in second.submission_unit.context_of_use
        } == replacements

        projection = _project((first, second))
        assert projection.status == "resolved"
        assert {
            event.context.context_of_use_id
            for event in projection.current_contexts
        } == set(new_ids)
        assert set(projection.replaced_context_ids) == set(old_ids)
