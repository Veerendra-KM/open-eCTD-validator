from pathlib import Path

from open_ectd_validator.v4.history_discovery import discover_v4_message_paths


def _xml(submission_units=1):
    units = "".join("<submissionUnit/>" for _ in range(submission_units))
    return f"<document>{units}</document>"


def test_discovery_finds_nested_submission_unit_xml_and_skips_other_xml(tmp_path: Path):
    (tmp_path / "0001").mkdir()
    (tmp_path / "0002" / "nested").mkdir(parents=True)
    first = tmp_path / "0001" / "submissionunit.xml"
    second = tmp_path / "0002" / "nested" / "submissionunit.xml"
    other = tmp_path / "0002" / "metadata.xml"
    first.write_text(_xml(), encoding="utf-8")
    second.write_text(_xml(), encoding="utf-8")
    other.write_text("<metadata/>", encoding="utf-8")

    result = discover_v4_message_paths(tmp_path)

    assert result.root == tmp_path.resolve()
    assert result.inspected_xml_files == 3
    assert result.skipped_non_message_xml == 1
    assert result.candidate_paths == tuple(sorted((first.resolve(), second.resolve())))
    assert result.issues == ()


def test_discovery_reports_multiple_submission_units_and_malformed_xml(tmp_path: Path):
    (tmp_path / "multiple.xml").write_text(_xml(2), encoding="utf-8")
    (tmp_path / "broken.xml").write_text("<submissionUnit>", encoding="utf-8")
    (tmp_path / "other.xml").write_text("<other/>", encoding="utf-8")

    result = discover_v4_message_paths(tmp_path)

    assert result.candidate_paths == ()
    assert result.skipped_non_message_xml == 1
    assert {issue.code for issue in result.issues} == {
        "MULTIPLE_SUBMISSION_UNITS", "XML_PARSE_ERROR",
    }


def test_discovery_does_not_follow_directory_or_file_symlinks(tmp_path: Path):
    root = tmp_path / "dossier"
    external = tmp_path / "external"
    root.mkdir()
    external.mkdir()
    (external / "outside.xml").write_text(_xml(), encoding="utf-8")
    (root / "linked.xml").symlink_to(external / "outside.xml")
    (root / "linked-dir").symlink_to(external, target_is_directory=True)

    result = discover_v4_message_paths(root)

    assert result.candidate_paths == ()
    assert result.skipped_non_message_xml == 1
    assert any(issue.code == "SYMLINK_XML_SKIPPED" for issue in result.issues)


def test_discovery_enforces_explicit_xml_scan_limit(tmp_path: Path):
    for index in range(3):
        (tmp_path / f"{index}.xml").write_text("<metadata/>", encoding="utf-8")

    result = discover_v4_message_paths(tmp_path, max_xml_files=2)

    assert result.inspected_xml_files == 2
    assert result.scan_limit_reached
    assert any(issue.code == "SCAN_LIMIT_REACHED" for issue in result.issues)
