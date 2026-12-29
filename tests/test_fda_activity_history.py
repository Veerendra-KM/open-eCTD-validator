from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from open_ectd_validator.v4.fda_activity_history import load_admitted_fda_activity_projection


def _write_message(root: Path, sequence: int, *, application_id='app-root', activity_id='activity-uuid') -> Path:
    folder = root / str(sequence)
    folder.mkdir(parents=True)
    path = folder / 'submissionunit.xml'
    xml = (
        f'<message><id root="message-{sequence}"/><submissionUnit>'
        f'<id root="unit-{sequence}"/><code code="us_submission_unit_type_1" codeSystem="2.16.840.1.113883.3.989.5.1.2.2.1.13.2"/><componentOf1>'
        f'<sequenceNumber value="{sequence}"/><submission>'
        f'<id><item root="{activity_id}"/></id>'
        '<code code="type-a" codeSystem="1.2.3"/>'
        f'<componentOf><application><id><item root="{application_id}" extension="123"/>'
        '</id></application></componentOf></submission></componentOf1>'
        '</submissionUnit></message>'
    )
    path.write_text(xml, encoding='utf-8')
    return path


def _write_manifest(root: Path, paths: list[Path], *, application_id='app-root#123') -> Path:
    manifest = root / 'fda-history-manifest.json'
    manifest.write_text(json.dumps({
        'schema_version': 1,
        'application_id': application_id,
        'history_complete': True,
        'attested_by': 'controlled-test-reviewer',
        'attested_at': '2026-12-23T10:00:00+05:30',
        'evidence_reference': 'fixture-export-001',
        'messages': [
            {'path': path.relative_to(root).as_posix(),
             'sequence_number': int(path.parent.name),
             'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in paths
        ],
    }), encoding='utf-8')
    return manifest


def test_load_admitted_projection_groups_activity_across_sequences(tmp_path):
    first = _write_message(tmp_path, 1)
    second = _write_message(tmp_path, 2)
    manifest = _write_manifest(tmp_path, [first, second])
    projection = load_admitted_fda_activity_projection(tmp_path, manifest)
    assert projection.evaluable
    assert projection.application_id == 'app-root#123'
    assert len(projection.activities) == 1
    activity = projection.activities[0]
    assert activity.sequence_numbers == (1, 2)
    assert activity.message_ids == ('message-1', 'message-2')
    assert activity.submission_types == (('type-a', '1.2.3'),)
    assert len(activity.declarations) == 2
    assert {item.submission_unit_type_code for item in activity.declarations} == {
        'us_submission_unit_type_1'
    }
    assert {item.submission_unit_type_code_system for item in activity.declarations} == {
        '2.16.840.1.113883.3.989.5.1.2.2.1.13.2'
    }
    assert {item.sequence_number for item in activity.declarations} == {1, 2}
    assert {item.message_id for item in activity.declarations} == {
        'message-1', 'message-2'
    }
    assert all(item.source_xml and item.source_xml.endswith('submissionunit.xml')
               for item in activity.declarations)


def test_load_admitted_projection_rejects_manifest_application_mismatch(tmp_path):
    message = _write_message(tmp_path, 1)
    manifest = _write_manifest(tmp_path, [message], application_id='wrong-app')
    with pytest.raises(ValueError, match='does not match parsed XML application identity'):
        load_admitted_fda_activity_projection(tmp_path, manifest)


def test_load_admitted_projection_rejects_missing_submission_identity(tmp_path):
    message = _write_message(tmp_path, 1, activity_id='')
    manifest = _write_manifest(tmp_path, [message])
    with pytest.raises(ValueError, match='could not be projected safely'):
        load_admitted_fda_activity_projection(tmp_path, manifest)


def test_source_verified_activity_projection_accepts_exact_admitted_history(tmp_path):
    from open_ectd_validator.v4.application_history import V4ApplicationHistory, snapshot_message
    from open_ectd_validator.v4.fda_activity_history import project_source_verified_fda_activity_history
    from open_ectd_validator.v4.message_parser import parse_v4_message

    first = _write_message(tmp_path, 1)
    second = _write_message(tmp_path, 2)
    messages = [
        parse_v4_message(first, implementation_guide_version="1.7"),
        parse_v4_message(second, implementation_guide_version="1.7"),
    ]
    history = V4ApplicationHistory(
        application_id="app-root#123",
        snapshots=tuple(snapshot_message(message) for message in messages),
        issues=(),
        complete=True,
        completeness_basis="source_verified_admitted_from_sequence_one",
    )

    projection = project_source_verified_fda_activity_history(history, messages)

    assert projection.evaluable
    assert projection.application_id == "app-root#123"
    assert projection.activities[0].sequence_numbers == (1, 2)


def test_source_verified_activity_projection_rejects_partial_message_set(tmp_path):
    from open_ectd_validator.v4.application_history import V4ApplicationHistory, snapshot_message
    from open_ectd_validator.v4.fda_activity_history import project_source_verified_fda_activity_history
    from open_ectd_validator.v4.message_parser import parse_v4_message

    first = _write_message(tmp_path, 1)
    second = _write_message(tmp_path, 2)
    messages = [
        parse_v4_message(first, implementation_guide_version="1.7"),
        parse_v4_message(second, implementation_guide_version="1.7"),
    ]
    history = V4ApplicationHistory(
        application_id="app-root#123",
        snapshots=tuple(snapshot_message(message) for message in messages),
        issues=(),
        complete=True,
        completeness_basis="source_verified_admitted_from_sequence_one",
    )

    with pytest.raises(ValueError, match="do not exactly match"):
        project_source_verified_fda_activity_history(history, messages[:1])
