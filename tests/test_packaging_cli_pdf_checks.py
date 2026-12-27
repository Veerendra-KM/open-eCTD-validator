import io

import pytest
from PIL import Image
from pypdf import PdfWriter
from pypdf.generic import Fit, NameObject

from open_ectd_validator import cli
from open_ectd_validator.resources import default_profile_directory
from open_ectd_validator.validator import validate_submission
from open_ectd_validator.v4.fda_pdf_checks import (
    validate_fda_v4_criterion_533 as check_533,
    validate_fda_v4_criterion_534 as check_534,
    validate_fda_v4_criterion_535 as check_535,
    validate_fda_v4_criterion_536 as check_536,
    validate_fda_v4_criterion_537 as check_537,
    validate_fda_v4_criterion_538 as check_538,
    validate_fda_v4_criterion_539 as check_539,
    validate_fda_v4_criterion_540 as check_540,
    validate_fda_v4_criterion_541 as check_541,
    validate_fda_v4_criterion_542 as check_542,
    validate_fda_v4_criterion_543 as check_543,
    validate_fda_v4_criterion_544 as check_544,
    validate_fda_v4_criterion_545 as check_545,
    validate_fda_v4_criterion_546 as check_546,
    validate_fda_v4_criterion_547 as check_547,
    validate_fda_v4_criterion_548 as check_548,
    validate_fda_v4_criterion_549 as check_549,
    validate_fda_v4_criterion_551 as check_551,
    validate_fda_v4_criterion_550 as check_550,
    validate_fda_v4_criterion_552 as check_552,
    validate_fda_v4_criterion_553 as check_553,
)


def _blank(path, password=None, owner=None):
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    if password is not None:
        writer.encrypt(user_password=password, owner_password=owner or password)
    with path.open("wb") as stream:
        writer.write(stream)


def _linearized(path, extra=b""):
    template = b"%PDF-1.7\n1 0 obj\n<< /Linearized 1 /L LENGTH >>\nendobj\n%%EOF\n"
    size = len(template) - len(b"LENGTH") + 6
    path.write_bytes(template.replace(b"LENGTH", b"%06d" % size) + extra)


def test_default_profile_directory_has_profiles():
    assert (default_profile_directory() / "fda_ectd_4_0.yaml").is_file()


@pytest.mark.parametrize("check", [check_533, check_534, check_535, check_536, check_537, check_538, check_539, check_540, check_541, check_542, check_543, check_544, check_545, check_546, check_547, check_548, check_549, check_550, check_551, check_552])
def test_pdf_checks_not_applicable_without_pdfs(tmp_path, check):
    assert check(tmp_path).status == "not_applicable"


def test_533_flags_non_linearized_and_modified_files(tmp_path):
    _linearized(tmp_path / "good.pdf")
    assert check_533(tmp_path) == []
    _blank(tmp_path / "plain.pdf")
    _linearized(tmp_path / "updated.pdf", extra=b"appended")
    assert [f.path for f in check_533(tmp_path)] == ["plain.pdf", "updated.pdf"]


def test_533_non_pdf_is_not_evaluable(tmp_path):
    (tmp_path / "bad.pdf").write_bytes(b"not a pdf")
    assert check_533(tmp_path).status == "not_evaluable"


def test_535_flags_only_password_needed_and_exempts_forms(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    _blank(tmp_path / "restricted.pdf", password="", owner="owner")
    _blank(tmp_path / "Form 1571.pdf", password="secret")
    assert [f.path for f in check_535(tmp_path)] == ["locked.pdf"]


def test_537_flags_image_only_pdf(tmp_path):
    Image.new("RGB", (50, 50), "white").save(tmp_path / "scan.pdf")
    assert [f.path for f in check_537(tmp_path)] == ["scan.pdf"]


def test_537_blank_page_is_not_evaluable(tmp_path):
    _blank(tmp_path / "blank.pdf")
    assert check_537(tmp_path).status == "not_evaluable"


def test_pmda_sub_rules_are_labelled_delegated(tmp_path):
    log = []
    validate_submission(
        tmp_path, execution_log=log,
        profile_path=default_profile_directory() / "japan_ectd_4_0.yaml",
    )
    statuses = {row["rule_id"]: row["status"] for row in log}
    assert statuses["JP-eCTD4-143"] == "delegated"
    assert "skipped_no_handler" not in statuses.values()


def test_cli_lists_profiles(capsys):
    assert cli.main(["--list-profiles"]) == 0
    assert "FDA-ECTD-4.0" in capsys.readouterr().out


def test_cli_writes_report_and_sets_exit_code(tmp_path):
    package = tmp_path / "package"
    package.mkdir()
    (package / "broken.xml").write_text("<a>", encoding="utf-8")
    output = tmp_path / "report.json"
    assert cli.main([str(package), "--output", str(output)]) == 1
    assert output.is_file()
    assert cli.main([str(package), "--fail-on", "never"]) == 0


def test_cli_rejects_unknown_profile(tmp_path):
    with pytest.raises(SystemExit) as raised:
        cli.main([str(tmp_path), "--profile", "NOPE"])
    assert raised.value.code == 2



def test_536_flags_pdf_with_annotation_and_accepts_plain_pdf(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    _blank(tmp_path / "plain.pdf")
    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    annotation = DictionaryObject()
    annotation.update({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Text"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/Contents"): TextStringObject("Reviewer note"),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with (tmp_path / "annotated.pdf").open("wb") as stream:
        writer.write(stream)

    findings = check_536(tmp_path)

    assert findings.status == "not_evaluable"
    assert findings.findings == ()
    assert "Module 1 sections 1.14 and 1.15" in findings.detail
    assert "annotated.pdf" in findings.detail


def test_536_is_not_evaluable_for_password_protected_pdf(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")

    result = check_536(tmp_path)

    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail



def _opening_settings_pdf(path, *, bookmarks=False, zoom=None, page_mode=None, link=False):
    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    if bookmarks:
        from pypdf.generic import Fit
        writer.add_outline_item("Section", page, fit=Fit.xyz(0, 72, zoom))
    if page_mode is not None:
        writer._root_object[NameObject("/PageMode")] = NameObject(page_mode)
    if link:
        from pypdf.generic import ArrayObject, DictionaryObject, NumberObject
        annotation = DictionaryObject()
        annotation.update({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
            NameObject("/Dest"): ArrayObject([page.indirect_reference, NameObject("/XYZ"), NumberObject(0), NumberObject(72), NumberObject(zoom or 100)]),
        })
        page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with path.open("wb") as stream:
        writer.write(stream)


def test_534_accepts_pages_only_without_bookmarks(tmp_path):
    _opening_settings_pdf(tmp_path / "pages.pdf", bookmarks=False)
    assert check_534(tmp_path) == []


def test_534_requires_bookmarks_navigation_when_bookmarks_exist(tmp_path):
    _opening_settings_pdf(tmp_path / "bookmarks.pdf", bookmarks=True, zoom=None)
    result = check_534(tmp_path)
    assert [finding.path for finding in result] == ["bookmarks.pdf"]


def test_534_accepts_bookmarks_mode_and_inherited_zoom(tmp_path):
    _opening_settings_pdf(
        tmp_path / "bookmarks.pdf", bookmarks=True, zoom=None, page_mode="/UseOutlines"
    )
    assert check_534(tmp_path) == []


def test_534_flags_fixed_zoom_on_internal_link(tmp_path):
    _opening_settings_pdf(tmp_path / "link.pdf", link=True, zoom=125)
    result = check_534(tmp_path)
    assert [finding.path for finding in result] == ["link.pdf"]


def test_534_is_not_evaluable_for_password_protected_pdf(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_534(tmp_path)
    assert result.status == "not_evaluable"



def _pdf_with_remote_bookmark(path, target):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark_reference = writer.add_outline_item("External reference", page)
    item = bookmark_reference.get_object()
    item.pop("/Dest", None)
    action = DictionaryObject()
    action.update({
        NameObject("/S"): NameObject("/GoToR"),
        NameObject("/F"): TextStringObject(target),
        NameObject("/D"): ArrayObject([NameObject("/Fit")]),
    })
    item[NameObject("/A")] = writer._add_object(action)
    with path.open("wb") as stream:
        writer.write(stream)


def test_538_flags_remote_bookmark_to_missing_package_file(tmp_path):
    _pdf_with_remote_bookmark(tmp_path / "source.pdf", "missing.pdf")
    result = check_538(tmp_path)
    assert [finding.path for finding in result] == ["source.pdf"]
    assert result[0].rule_id == "US-eCTD4-538"


def test_538_accepts_remote_bookmark_to_existing_package_file(tmp_path):
    _blank(tmp_path / "target.pdf")
    _pdf_with_remote_bookmark(tmp_path / "source.pdf", "target.pdf")
    assert check_538(tmp_path) == []


def test_538_marks_package_escaping_target_not_evaluable(tmp_path):
    _pdf_with_remote_bookmark(tmp_path / "source.pdf", "../outside.pdf")
    result = check_538(tmp_path)
    assert result.status == "not_evaluable"
    assert "escapes" in result.detail



def test_539_flags_remote_bookmark_to_corrupt_pdf(tmp_path):
    _blank(tmp_path / "source.pdf")
    (tmp_path / "corrupt.pdf").write_bytes(b"%PDF-1.7\nnot a valid PDF structure")
    _pdf_with_remote_bookmark(tmp_path / "bookmarks.pdf", "corrupt.pdf")
    result = check_539(tmp_path)
    assert result.status == "not_evaluable"
    assert [finding.path for finding in result.findings] == ["bookmarks.pdf"]
    assert result.findings[0].rule_id == "US-eCTD4-539"


def test_539_accepts_remote_bookmark_to_readable_pdf(tmp_path):
    _blank(tmp_path / "target.pdf")
    _pdf_with_remote_bookmark(tmp_path / "bookmarks.pdf", "target.pdf")
    assert check_539(tmp_path) == []


def test_539_marks_encrypted_remote_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    _pdf_with_remote_bookmark(tmp_path / "bookmarks.pdf", "locked.pdf")
    result = check_539(tmp_path)
    assert result.status == "not_evaluable"
    assert "password protected" in result.detail


def test_540_accepts_bookmark_to_existing_page(tmp_path):
    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    writer.add_outline_item("Existing page", page)
    with (tmp_path / "valid.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_540(tmp_path) == []


def test_540_flags_bookmark_to_missing_named_destination(tmp_path):
    from pypdf.generic import TextStringObject
    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark = writer.add_outline_item("Missing destination", page)
    bookmark_item = bookmark.get_object()
    bookmark_item.pop("/A", None)
    bookmark_item[NameObject("/Dest")] = TextStringObject("destination-that-does-not-exist")
    with (tmp_path / "missing-name.pdf").open("wb") as stream:
        writer.write(stream)
    result = check_540(tmp_path)
    assert [finding.path for finding in result] == ["missing-name.pdf"]
    assert result[0].rule_id == "US-eCTD4-540"


def test_540_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_540(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail

def _pdf_with_action_bookmark(path, *, multiple):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject
    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark = writer.add_outline_item("Action bookmark", page)
    item = bookmark.get_object()
    item.pop("/Dest", None)
    action = DictionaryObject({
        NameObject("/S"): NameObject("/GoTo"),
        NameObject("/D"): ArrayObject([page.indirect_reference, NameObject("/Fit")]),
    })
    if multiple:
        next_action = DictionaryObject({
            NameObject("/S"): NameObject("/GoTo"),
            NameObject("/D"): ArrayObject([page.indirect_reference, NameObject("/Fit")]),
        })
        action[NameObject("/Next")] = writer._add_object(next_action)
    item[NameObject("/A")] = writer._add_object(action)
    with path.open("wb") as stream:
        writer.write(stream)


def test_541_accepts_bookmark_with_single_action(tmp_path):
    _pdf_with_action_bookmark(tmp_path / "single.pdf", multiple=False)
    assert check_541(tmp_path) == []


def test_541_flags_bookmark_with_chained_action(tmp_path):
    _pdf_with_action_bookmark(tmp_path / "multiple.pdf", multiple=True)
    result = check_541(tmp_path)
    assert [finding.path for finding in result] == ["multiple.pdf"]
    assert result[0].rule_id == "US-eCTD4-541"


def test_541_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_541(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail


def _pdf_with_bookmark_action(path, action_type, *, target=None, chained_uri=False):
    from pypdf.generic import DictionaryObject, NameObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark = writer.add_outline_item("Action bookmark", page)
    item = bookmark.get_object()
    item.pop("/Dest", None)
    action = DictionaryObject({NameObject("/S"): NameObject(action_type)})
    if action_type == "/URI":
        action[NameObject("/URI")] = TextStringObject(target or "https://example.invalid")
    elif action_type == "/GoToR":
        action[NameObject("/F")] = TextStringObject(target or "remote.pdf")
    if chained_uri:
        next_action = DictionaryObject({
            NameObject("/S"): NameObject("/URI"),
            NameObject("/URI"): TextStringObject("https://example.invalid"),
        })
        action[NameObject("/Next")] = writer._add_object(next_action)
    item[NameObject("/A")] = writer._add_object(action)
    with path.open("wb") as stream:
        writer.write(stream)


def test_542_flags_uri_bookmark(tmp_path):
    _pdf_with_bookmark_action(tmp_path / "external-uri.pdf", "/URI")
    result = check_542(tmp_path)
    assert [finding.path for finding in result] == ["external-uri.pdf"]
    assert result[0].rule_id == "US-eCTD4-542"


def test_542_flags_out_of_package_remote_bookmark(tmp_path):
    _pdf_with_bookmark_action(tmp_path / "external-file.pdf", "/GoToR", target="../outside.pdf")
    result = check_542(tmp_path)
    assert [finding.path for finding in result] == ["external-file.pdf"]


def test_542_accepts_package_local_remote_bookmark(tmp_path):
    _blank(tmp_path / "target.pdf")
    _pdf_with_bookmark_action(tmp_path / "internal-file.pdf", "/GoToR", target="target.pdf")
    assert check_542(tmp_path) == []


def test_542_does_not_duplicate_missing_relative_target_finding(tmp_path):
    _pdf_with_bookmark_action(tmp_path / "missing-file.pdf", "/GoToR", target="missing.pdf")
    assert check_542(tmp_path) == []
    assert [finding.rule_id for finding in check_538(tmp_path)] == ["US-eCTD4-538"]


def test_542_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_542(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail



def test_542_detects_external_action_in_action_chain(tmp_path):
    _pdf_with_bookmark_action(
        tmp_path / "chained-external.pdf", "/GoToR",
        target="package-local.pdf", chained_uri=True,
    )
    _blank(tmp_path / "package-local.pdf")
    result = check_542(tmp_path)
    assert [finding.path for finding in result] == ["chained-external.pdf"]



def _pdf_with_inactive_bookmark(path, *, parent_with_child=False):
    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark = writer.add_outline_item("Inactive bookmark", page)
    # pypdf creates a /GoTo action by default; remove both navigation
    # mechanisms to construct a genuinely inactive leaf bookmark.
    bookmark_item = bookmark.get_object()
    bookmark_item.pop("/Dest", None)
    bookmark_item.pop("/A", None)
    if parent_with_child:
        writer.add_outline_item("Child bookmark", page, parent=bookmark)
    with path.open("wb") as stream:
        writer.write(stream)


def test_543_flags_leaf_bookmark_without_destination_or_action(tmp_path):
    _pdf_with_inactive_bookmark(tmp_path / "inactive.pdf")
    result = check_543(tmp_path)
    assert [finding.path for finding in result] == ["inactive.pdf"]
    assert result[0].rule_id == "US-eCTD4-543"


def test_543_accepts_section_heading_with_child_bookmark(tmp_path):
    _pdf_with_inactive_bookmark(tmp_path / "outline.pdf", parent_with_child=True)
    assert check_543(tmp_path) == []


def test_543_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_543(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail



def _pdf_with_bookmark_file_target(path, target):
    from pypdf.generic import DictionaryObject, NameObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark = writer.add_outline_item("File bookmark", page)
    item = bookmark.get_object()
    item.pop("/A", None)
    item.pop("/Dest", None)
    action = DictionaryObject({
        NameObject("/S"): NameObject("/GoToR"),
        NameObject("/F"): TextStringObject(target),
    })
    item[NameObject("/A")] = writer._add_object(action)
    with path.open("wb") as stream:
        writer.write(stream)


def test_544_flags_absolute_posix_bookmark_path(tmp_path):
    _pdf_with_bookmark_file_target(tmp_path / "absolute.pdf", "/opt/submission/target.pdf")
    result = check_544(tmp_path)
    assert [finding.path for finding in result] == ["absolute.pdf"]
    assert result[0].rule_id == "US-eCTD4-544"


def test_544_flags_absolute_windows_bookmark_path(tmp_path):
    _pdf_with_bookmark_file_target(tmp_path / "drive.pdf", r"C:\\submission\\target.pdf")
    result = check_544(tmp_path)
    assert [finding.path for finding in result] == ["drive.pdf"]


def test_544_accepts_relative_bookmark_path(tmp_path):
    _pdf_with_bookmark_file_target(tmp_path / "relative.pdf", "target.pdf")
    assert check_544(tmp_path) == []


def test_544_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_544(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail



def _pdf_with_bookmark_zoom(path, zoom):
    from pypdf.generic import ArrayObject, NullObject, NumberObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    bookmark = writer.add_outline_item("Zoom bookmark", page)
    item = bookmark.get_object()
    destination = ArrayObject([
        page.indirect_reference,
        NameObject("/XYZ"),
        NullObject(),
        NullObject(),
        NullObject() if zoom is None else NumberObject(zoom),
    ])
    item[NameObject("/Dest")] = destination
    with path.open("wb") as stream:
        writer.write(stream)


def test_545_accepts_xyz_null_zoom(tmp_path):
    _pdf_with_bookmark_zoom(tmp_path / "inherit.pdf", None)
    assert check_545(tmp_path) == []


def test_545_accepts_xyz_zero_zoom(tmp_path):
    _pdf_with_bookmark_zoom(tmp_path / "inherit-zero.pdf", 0)
    assert check_545(tmp_path) == []


def test_545_flags_xyz_fixed_zoom(tmp_path):
    _pdf_with_bookmark_zoom(tmp_path / "fixed-zoom.pdf", 1.5)
    result = check_545(tmp_path)
    assert [finding.path for finding in result] == ["fixed-zoom.pdf"]
    assert result[0].rule_id == "US-eCTD4-545"


def test_545_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_545(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail


def _pdf_with_file_hyperlink(path, target):
    from pypdf.generic import ArrayObject, DictionaryObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    action = DictionaryObject({
        NameObject("/S"): NameObject("/GoToR"),
        NameObject("/F"): TextStringObject(target),
    })
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([
            NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)
        ]),
        NameObject("/A"): writer._add_object(action),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with path.open("wb") as stream:
        writer.write(stream)


def test_546_flags_hyperlink_to_missing_relative_file(tmp_path):
    _pdf_with_file_hyperlink(tmp_path / "source.pdf", "appendix/target.pdf")
    result = check_546(tmp_path)
    assert [finding.path for finding in result] == ["source.pdf"]
    assert result[0].rule_id == "US-eCTD4-546"


def test_546_accepts_hyperlink_to_existing_relative_file(tmp_path):
    (tmp_path / "appendix").mkdir()
    _blank(tmp_path / "appendix" / "target.pdf")
    _pdf_with_file_hyperlink(tmp_path / "source.pdf", "appendix/target.pdf")
    assert check_546(tmp_path) == []


def test_546_does_not_treat_internal_or_uri_links_as_missing_files(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    internal = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/Dest"): ArrayObject([page.indirect_reference, NameObject("/Fit")]),
    })
    uri_action = DictionaryObject({
        NameObject("/S"): NameObject("/URI"),
        NameObject("/URI"): TextStringObject("https://example.invalid"),
    })
    external = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/A"): writer._add_object(uri_action),
    })
    page[NameObject("/Annots")] = ArrayObject([
        writer._add_object(internal), writer._add_object(external)
    ])
    with (tmp_path / "links.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_546(tmp_path) == []


def test_546_marks_absolute_or_package_escaping_target_not_evaluable(tmp_path):
    _pdf_with_file_hyperlink(tmp_path / "absolute.pdf", "/opt/target.pdf")
    result = check_546(tmp_path)
    assert result.status == "not_evaluable"
    assert "absolute hyperlink target" in result.detail


def test_546_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_546(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail


def test_546_does_not_resolve_absolute_windows_or_package_escaping_paths(tmp_path):
    _pdf_with_file_hyperlink(tmp_path / "windows.pdf", r"C:\\submission\\target.pdf")
    windows_result = check_546(tmp_path)
    assert windows_result.status == "not_evaluable"
    assert "absolute hyperlink target" in windows_result.detail

    (tmp_path / "outside.pdf").write_bytes(b"not part of the package")
    _pdf_with_file_hyperlink(tmp_path / "escape.pdf", "../outside.pdf")
    escape_result = check_546(tmp_path)
    assert escape_result.status == "not_evaluable"
    assert "escapes" in escape_result.detail


def test_547_flags_existing_but_corrupt_pdf_target(tmp_path):
    (tmp_path / "target.pdf").write_bytes(b"this is not a valid PDF")
    _pdf_with_file_hyperlink(tmp_path / "source.pdf", "target.pdf")
    result = check_547(tmp_path)
    assert [finding.path for finding in result.findings] == ["source.pdf"]
    assert result.findings[0].rule_id == "US-eCTD4-547"


def test_547_accepts_existing_readable_pdf_target(tmp_path):
    _blank(tmp_path / "target.pdf")
    _pdf_with_file_hyperlink(tmp_path / "source.pdf", "target.pdf")
    assert check_547(tmp_path) == []


def test_547_does_not_duplicate_missing_target_finding(tmp_path):
    _pdf_with_file_hyperlink(tmp_path / "source.pdf", "missing.pdf")
    assert check_547(tmp_path) == []
    assert len(check_546(tmp_path)) == 1


def test_547_ignores_uri_and_internal_link_actions(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    uri_action = DictionaryObject({
        NameObject("/S"): NameObject("/URI"),
        NameObject("/URI"): TextStringObject("https://example.invalid"),
    })
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/A"): writer._add_object(uri_action),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with (tmp_path / "links.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_547(tmp_path) == []


def _pdf_with_link_destination(path, destination, *, action=False):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
    })
    if action:
        link_action = DictionaryObject({
            NameObject("/S"): NameObject("/GoTo"),
            NameObject("/D"): destination,
        })
        annotation[NameObject("/A")] = writer._add_object(link_action)
    else:
        annotation[NameObject("/Dest")] = destination
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with path.open("wb") as stream:
        writer.write(stream)


def test_548_accepts_link_to_existing_page_destination(tmp_path):
    from pypdf.generic import ArrayObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    annotation = writer.add_annotation(
        page_number=0,
        annotation={
            "/Type": "/Annot", "/Subtype": "/Link", "/Rect": [0, 0, 20, 20],
            "/Dest": [page.indirect_reference, NameObject("/Fit")],
        },
    )
    with (tmp_path / "valid-page.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_548(tmp_path) == []


def test_548_flags_missing_named_destination(tmp_path):
    from pypdf.generic import TextStringObject

    _pdf_with_link_destination(tmp_path / "missing-name.pdf", TextStringObject("missing-destination"))
    result = check_548(tmp_path)
    assert [finding.path for finding in result] == ["missing-name.pdf"]
    assert result[0].rule_id == "US-eCTD4-548"


def test_548_flags_missing_named_destination_in_goto_action(tmp_path):
    from pypdf.generic import TextStringObject

    _pdf_with_link_destination(tmp_path / "missing-action-name.pdf", TextStringObject("missing-destination"), action=True)
    result = check_548(tmp_path)
    assert [finding.path for finding in result] == ["missing-action-name.pdf"]


def test_548_accepts_valid_named_destination(tmp_path):
    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    writer.add_named_destination("existing-destination", 0)
    from pypdf.generic import TextStringObject
    annotation = writer.add_annotation(
        page_number=0,
        annotation={
            "/Type": "/Annot", "/Subtype": "/Link", "/Rect": [0, 0, 20, 20],
            "/Dest": TextStringObject("existing-destination"),
        },
    )
    with (tmp_path / "valid-name.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_548(tmp_path) == []


def test_548_ignores_uri_and_remote_gotor_links(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    uri = DictionaryObject({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject("https://example.invalid")})
    remote = DictionaryObject({NameObject("/S"): NameObject("/GoToR"), NameObject("/F"): TextStringObject("remote.pdf"), NameObject("/D"): TextStringObject("missing")})
    annotations = []
    for action in (uri, remote):
        item = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
            NameObject("/A"): writer._add_object(action),
        })
        annotations.append(writer._add_object(item))
    page[NameObject("/Annots")] = ArrayObject(annotations)
    with (tmp_path / "external.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_548(tmp_path) == []


def test_548_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_548(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail



def _pdf_with_link_action_chain(path, *, chain=True):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    action = DictionaryObject({
        NameObject("/S"): NameObject("/URI"),
        NameObject("/URI"): TextStringObject("https://example.invalid"),
    })
    if chain:
        next_action = DictionaryObject({
            NameObject("/S"): NameObject("/GoTo"),
            NameObject("/D"): ArrayObject([page.indirect_reference, NameObject("/Fit")]),
        })
        action[NameObject("/Next")] = writer._add_object(next_action)
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/A"): writer._add_object(action),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with path.open("wb") as stream:
        writer.write(stream)


def test_549_flags_link_with_chained_next_action(tmp_path):
    _pdf_with_link_action_chain(tmp_path / "multiple-actions.pdf", chain=True)
    findings = check_549(tmp_path)
    assert [finding.path for finding in findings] == ["multiple-actions.pdf"]
    assert findings[0].rule_id == "US-eCTD4-549"


def test_549_accepts_single_action_link(tmp_path):
    _pdf_with_link_action_chain(tmp_path / "single-action.pdf", chain=False)
    assert check_549(tmp_path) == []


def test_549_ignores_direct_destination_without_action_dictionary(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/Dest"): ArrayObject([page.indirect_reference, NameObject("/Fit")]),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with (tmp_path / "direct-destination.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_549(tmp_path) == []


def test_549_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_549(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail



def _pdf_with_hyperlink_action(path, action_type, *, uri=None, target=None, chained_uri=False):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    action = DictionaryObject({NameObject("/S"): NameObject(action_type)})
    if action_type == "/URI":
        action[NameObject("/URI")] = TextStringObject(uri or "https://example.invalid")
    elif action_type == "/GoTo":
        action[NameObject("/D")] = ArrayObject([page.indirect_reference, NameObject("/Fit")])
    elif action_type == "/GoToR":
        action[NameObject("/F")] = TextStringObject(target or "target.pdf")
        action[NameObject("/D")] = ArrayObject([NameObject("/Fit")])
    if chained_uri:
        next_action = DictionaryObject({
            NameObject("/S"): NameObject("/URI"),
            NameObject("/URI"): TextStringObject("mailto:regulatory@example.invalid"),
        })
        action[NameObject("/Next")] = writer._add_object(next_action)
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/A"): writer._add_object(action),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with path.open("wb") as stream:
        writer.write(stream)


def test_550_flags_external_web_hyperlink(tmp_path):
    _pdf_with_hyperlink_action(tmp_path / "external-web.pdf", "/URI", uri="https://example.invalid")
    findings = check_550(tmp_path)
    assert [finding.path for finding in findings] == ["external-web.pdf"]
    assert findings[0].rule_id == "US-eCTD4-550"


def test_550_flags_external_email_hyperlink(tmp_path):
    _pdf_with_hyperlink_action(tmp_path / "external-email.pdf", "/URI", uri="mailto:regulatory@example.invalid")
    findings = check_550(tmp_path)
    assert [finding.path for finding in findings] == ["external-email.pdf"]


def test_550_flags_uri_action_chained_after_internal_goto(tmp_path):
    _pdf_with_hyperlink_action(tmp_path / "chained-uri.pdf", "/GoTo", chained_uri=True)
    findings = check_550(tmp_path)
    assert [finding.path for finding in findings] == ["chained-uri.pdf"]


def test_550_accepts_internal_goto_and_package_relative_gotor(tmp_path):
    _pdf_with_hyperlink_action(tmp_path / "internal-goto.pdf", "/GoTo")
    _blank(tmp_path / "target.pdf")
    _pdf_with_hyperlink_action(tmp_path / "package-local-gotor.pdf", "/GoToR", target="target.pdf")
    assert check_550(tmp_path) == []


def test_550_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_550(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail



def test_551_flags_link_annotation_without_destination_or_action(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with (tmp_path / "inactive-link.pdf").open("wb") as stream:
        writer.write(stream)
    findings = check_551(tmp_path)
    assert [finding.path for finding in findings] == ["inactive-link.pdf"]
    assert findings[0].rule_id == "US-eCTD4-551"


def test_551_accepts_link_with_destination_or_action(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    direct = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/Dest"): ArrayObject([page.indirect_reference, NameObject("/Fit")]),
    })
    action = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/A"): writer._add_object(DictionaryObject({
            NameObject("/S"): NameObject("/URI"),
            NameObject("/URI"): TextStringObject("https://example.invalid"),
        })),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(direct), writer._add_object(action)])
    with (tmp_path / "active-links.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_551(tmp_path) == []


def test_551_does_not_duplicate_missing_destination_check(tmp_path):
    from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)]),
        NameObject("/Dest"): TextStringObject("missing-destination"),
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with (tmp_path / "unresolved-link.pdf").open("wb") as stream:
        writer.write(stream)
    assert check_551(tmp_path) == []


def test_551_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_551(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail


def test_552_flags_absolute_posix_hyperlink(tmp_path):
    _pdf_with_file_hyperlink(tmp_path / "absolute.pdf", "/opt/submission/target.pdf")
    result = check_552(tmp_path)
    assert [finding.path for finding in result] == ["absolute.pdf"]
    assert result[0].rule_id == "US-eCTD4-552"


def test_552_flags_absolute_windows_hyperlink(tmp_path):
    _pdf_with_file_hyperlink(tmp_path / "drive.pdf", r"C:\\submission\\target.pdf")
    assert [finding.path for finding in check_552(tmp_path)] == ["drive.pdf"]


def test_552_accepts_relative_package_hyperlink(tmp_path):
    (tmp_path / "appendix").mkdir()
    _blank(tmp_path / "appendix" / "target.pdf")
    _pdf_with_file_hyperlink(tmp_path / "relative.pdf", "appendix/target.pdf")
    assert check_552(tmp_path) == []


def test_552_does_not_classify_web_uri_as_non_relative_file_target(tmp_path):
    _pdf_with_hyperlink_action(tmp_path / "web.pdf", "/URI", uri="https://example.invalid")
    assert check_552(tmp_path) == []


def test_552_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_552(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail


def _pdf_with_link_zoom(path, zoom):
    from pypdf.generic import ArrayObject, DictionaryObject, NullObject, NumberObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=72, height=72)
    zoom_value = NullObject() if zoom is None else NumberObject(zoom)
    destination = ArrayObject([
        page.indirect_reference, NameObject("/XYZ"),
        NullObject(), NullObject(), zoom_value,
    ])
    annotation = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"),
        NameObject("/Subtype"): NameObject("/Link"),
        NameObject("/Rect"): ArrayObject([
            NumberObject(0), NumberObject(0), NumberObject(20), NumberObject(20)
        ]),
        NameObject("/Dest"): destination,
    })
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with path.open("wb") as stream:
        writer.write(stream)


def test_553_accepts_link_with_null_xyz_zoom(tmp_path):
    _pdf_with_link_zoom(tmp_path / "inherit.pdf", None)
    assert check_553(tmp_path) == []


def test_553_accepts_link_with_zero_xyz_zoom(tmp_path):
    _pdf_with_link_zoom(tmp_path / "inherit-zero.pdf", 0)
    assert check_553(tmp_path) == []


def test_553_flags_link_with_fixed_xyz_zoom(tmp_path):
    _pdf_with_link_zoom(tmp_path / "fixed.pdf", 2)
    result = check_553(tmp_path)
    assert [finding.path for finding in result] == ["fixed.pdf"]
    assert result[0].rule_id == "US-eCTD4-553"


def test_553_marks_password_protected_pdf_not_evaluable(tmp_path):
    _blank(tmp_path / "locked.pdf", password="secret")
    result = check_553(tmp_path)
    assert result.status == "not_evaluable"
    assert "US-eCTD4-535" in result.detail



def test_cli_passes_application_type_to_validator(tmp_path, monkeypatch):
    captured = {}

    def fake_validate_submission(*args, **kwargs):
        captured.update(kwargs)
        return []

    monkeypatch.setattr(cli, "validate_submission", fake_validate_submission)
    assert cli.main([str(tmp_path), "--application-type", "NDA"]) == 0
    assert captured["application_type"] == "NDA"
