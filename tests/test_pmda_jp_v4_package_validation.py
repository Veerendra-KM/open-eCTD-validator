from __future__ import annotations

import hashlib
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject

from open_ectd_validator.v4.package_validation import validate_pmda_jp_v4_package
from open_ectd_validator.validator import validate_submission


def _write_pdf(path: Path, *, annotated: bool = False, widget: bool = False) -> None:
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    if annotated:
        annotation = DictionaryObject()
        annotation.update({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Widget" if widget else "/Text"),
            NameObject("/Rect"): ArrayObject([
                NumberObject(10), NumberObject(10),
                NumberObject(30), NumberObject(30),
            ]),
        })
        page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    with path.open("wb") as stream:
        writer.write(stream)


def _package(tmp_path: Path, *, annotated: bool = False):
    receipt = tmp_path / "receipt-123"
    sequence = receipt / "1"
    (sequence / "m2").mkdir(parents=True)
    (sequence / "m1" / "jp").mkdir(parents=True, exist_ok=True)
    _write_pdf(sequence / "m1" / "jp" / "cover.pdf")
    message = sequence / "submissionunit.xml"
    message.write_text('<PORP_IN000001UV><submissionUnit><componentOf1><sequenceNumber>1</sequenceNumber></componentOf1></submissionUnit><document><text><reference value="m2/overview.pdf"/></text></document></PORP_IN000001UV>', encoding="utf-8")
    document = sequence / "m2" / "overview.pdf"
    _write_pdf(document, annotated=annotated)
    checksum = hashlib.sha256(message.read_bytes()).hexdigest()
    (sequence / "sha256.txt").write_text(checksum + "  submissionunit.xml\n", encoding="utf-8")
    return receipt, message, sequence


def test_pmda_jp_package_accepts_pdf_and_matching_message_checksum(tmp_path: Path):
    receipt, message, _ = _package(tmp_path)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert findings == ()


def test_pmda_jp_027_rejects_non_pdf_non_xlsx_dossier_file(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    invalid = sequence / "m3" / "report.docx"
    invalid.parent.mkdir()
    invalid.write_bytes(b"not a real office document")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-027" in {item.rule_id for item in findings}


def test_pmda_jp_025_and_026_reject_short_extension_and_archive_in_module_2(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    archive = sequence / "m2" / "data.zip"
    archive.write_bytes(b"zip-placeholder")
    short_extension = sequence / "m3" / "x.ab"
    short_extension.parent.mkdir()
    short_extension.write_bytes(b"x")

    findings = validate_pmda_jp_v4_package(receipt, message)
    rule_ids = {item.rule_id for item in findings}

    assert "JP-eCTD4-025" in rule_ids
    assert "JP-eCTD4-026" in rule_ids
    assert "JP-eCTD4-027" in rule_ids


def test_pmda_jp_026_does_not_apply_to_module_1_archive(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    module_one_archive = sequence / "m1" / "jp" / "support.zip"
    module_one_archive.parent.mkdir(parents=True, exist_ok=True)
    module_one_archive.write_bytes(b"zip-placeholder")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-026" not in {item.rule_id for item in findings}


def test_pmda_jp_029_rejects_annotated_pdf(tmp_path: Path):
    receipt, message, _ = _package(tmp_path, annotated=True)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-029" in {item.rule_id for item in findings}


def test_pmda_jp_030_rejects_mismatched_message_checksum(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    (sequence / "sha256.txt").write_text("0" * 64 + "\n", encoding="utf-8")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-030" in {item.rule_id for item in findings}



def test_pmda_jp_025_accepts_four_character_xlsx_extension(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    workbook = sequence / "m3" / "summary.xlsx"
    workbook.parent.mkdir()
    workbook.write_bytes(b"placeholder workbook bytes")

    findings = validate_pmda_jp_v4_package(receipt, message)
    rule_ids = {item.rule_id for item in findings}

    assert "JP-eCTD4-025" not in rule_ids
    assert "JP-eCTD4-027" not in rule_ids



def test_pmda_jp_028_rejects_dossier_file_larger_than_500_mb_without_reading_it(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    oversized = sequence / "m2" / "large.pdf"
    with oversized.open("wb") as stream:
        stream.truncate(500 * 1024 * 1024 + 1)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-028" in {item.rule_id for item in findings}



def test_pmda_jp_027_uses_warning_severity_from_official_tool_manual(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    invalid = sequence / "m3" / "report.docx"
    invalid.parent.mkdir()
    invalid.write_bytes(b"not a real office document")

    findings = validate_pmda_jp_v4_package(receipt, message)
    finding = next(item for item in findings if item.rule_id == "JP-eCTD4-027")

    assert finding.severity == "warning"


def test_pmda_jp_029_uses_warning_severity_and_excludes_form_widgets(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    _write_pdf(sequence / "m2" / "form.pdf", annotated=True, widget=True)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-029" not in {item.rule_id for item in findings}


def test_pmda_jp_026_still_checks_compressed_archives_in_m5_datasets(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    dataset_archive = sequence / "m5" / "datasets" / "data.zip"
    dataset_archive.parent.mkdir(parents=True)
    dataset_archive.write_bytes(b"zip-placeholder")

    findings = validate_pmda_jp_v4_package(receipt, message)
    rule_ids = {item.rule_id for item in findings}

    assert "JP-eCTD4-026" in rule_ids
    assert "JP-eCTD4-025" not in rule_ids
    assert "JP-eCTD4-027" not in rule_ids



def test_pmda_jp_027_only_exempts_the_actual_m1_jp_cover_letter(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    (sequence / "m1" / "jp").mkdir(parents=True, exist_ok=True)
    _write_pdf(sequence / "m1" / "jp" / "cover.pdf")
    unrelated = sequence / "m2" / "cover.docx"
    unrelated.write_bytes(b"not a permitted dossier format")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-027" in {item.rule_id for item in findings}


def test_pmda_jp_031_rejects_unreferenced_submission_unit_file(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    orphan = sequence / "m3" / "orphan.pdf"
    orphan.parent.mkdir()
    _write_pdf(orphan)

    findings = validate_pmda_jp_v4_package(receipt, message)

    finding = next(item for item in findings if item.rule_id == "JP-eCTD4-031")
    assert "m3/orphan.pdf" in finding.message


def test_pmda_jp_031_allows_checksum_and_exact_m1_jp_cover_letter(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    cover = sequence / "m1" / "jp" / "cover.pdf"
    cover.parent.mkdir(parents=True, exist_ok=True)
    _write_pdf(cover)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-031" not in {item.rule_id for item in findings}


def test_pmda_jp_031_counts_referenced_electronic_study_data_files(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    dataset = sequence / "m5" / "datasets" / "data.xpt"
    dataset.parent.mkdir(parents=True)
    dataset.write_bytes(b"study-data")
    message.write_text(
        '<PORP_IN000001UV><document><text><reference value="m2/overview.pdf"/></text></document>'
        '<document><text><reference value="m5/datasets/data.xpt"/></text></document></PORP_IN000001UV>',
        encoding="utf-8",
    )
    checksum = hashlib.sha256(message.read_bytes()).hexdigest()
    (sequence / "sha256.txt").write_text(checksum + "  submissionunit.xml\n", encoding="utf-8")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-031" not in {item.rule_id for item in findings}



def test_japan_profile_executes_pmda_package_checks_and_records_ledger(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        receipt,
        profile_path=profile_path,
        execution_log=execution_log,
    )

    assert "JP-ECTD4-PKG-PRECHECK" in {item["rule_id"] for item in execution_log}
    assert "JP-eCTD4-031" not in {item.rule_id for item in findings}

    orphan = sequence / "m2" / "orphan.pdf"
    _write_pdf(orphan)
    execution_log.clear()
    findings = validate_submission(
        receipt,
        profile_path=profile_path,
        execution_log=execution_log,
    )

    assert "JP-eCTD4-031" in {item.rule_id for item in findings}
    execution = next(item for item in execution_log if item["rule_id"] == "JP-ECTD4-PKG-PRECHECK")
    assert execution["status"] == "executed"



def test_pmda_package_checks_fail_closed_for_malformed_submissionunit_xml(tmp_path: Path):
    receipt, message, _ = _package(tmp_path)
    message.write_text("<broken", encoding="utf-8")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "PMDA-PKG-SETUP-001" in {item.rule_id for item in findings}


def test_pmda_jp_002_requires_sequence_folder_to_match_xml_sequence_number(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    wrong_sequence = receipt / "2"
    sequence.rename(wrong_sequence)

    findings = validate_pmda_jp_v4_package(receipt, wrong_sequence / "submissionunit.xml")

    assert "JP-eCTD4-002" in {item.rule_id for item in findings}


def test_pmda_jp_016_rejects_uppercase_and_unsupported_filename_characters(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    invalid = sequence / "m2" / "Bad Name.pdf"
    _write_pdf(invalid)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-016" in {item.rule_id for item in findings}


def test_pmda_jp_017_restricts_electronic_study_data_names(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    invalid = sequence / "m5" / "datasets" / "Bad Data.xpt"
    invalid.parent.mkdir(parents=True)
    invalid.write_bytes(b"study-data")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-017" in {item.rule_id for item in findings}


def test_pmda_jp_018_enforces_180_character_non_study_path_limit(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    directory = sequence / "m2"
    for _ in range(3):
        directory = directory / ("a" * 60)
        directory.mkdir()
    _write_pdf(directory / "x.pdf")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-018" in {item.rule_id for item in findings}


def test_pmda_jp_019_enforces_160_character_m5_study_data_path_limit(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    directory = sequence / "m5" / "datasets"
    directory.mkdir(parents=True)
    for _ in range(5):
        directory = directory / ("b" * 32)
        directory.mkdir()
    (directory / "x.xpt").write_bytes(b"study-data")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-019" in {item.rule_id for item in findings}


def test_pmda_jp_020_rejects_non_study_folder_names_over_64_characters(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    directory = sequence / "m2" / ("c" * 65)
    directory.mkdir()
    _write_pdf(directory / "x.pdf")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-020" in {item.rule_id for item in findings}


def test_pmda_jp_021_rejects_study_data_folder_names_over_32_characters(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    directory = sequence / "m5" / "datasets" / ("d" * 33)
    directory.mkdir(parents=True)
    (directory / "x.xpt").write_bytes(b"study-data")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-021" in {item.rule_id for item in findings}


def test_pmda_jp_022_rejects_non_study_file_names_over_64_characters(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    filename = ("e" * 65) + ".pdf"
    _write_pdf(sequence / "m2" / filename)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-022" in {item.rule_id for item in findings}


def test_pmda_jp_023_limits_dataset_file_names_to_32_characters(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    filename = ("f" * 33) + ".xpt"
    dataset = sequence / "m5" / "datasets" / filename
    dataset.parent.mkdir(parents=True)
    dataset.write_bytes(b"study-data")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-023" in {item.rule_id for item in findings}


def test_pmda_jp_024_rejects_double_file_extensions(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    _write_pdf(sequence / "m2" / "report.v1.pdf")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-024" in {item.rule_id for item in findings}


def test_pmda_jp_003_rejects_extra_items_in_sequence_folder(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    (sequence / "readme.txt").write_text("unexpected", encoding="utf-8")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-003" in {item.rule_id for item in findings}


def test_pmda_jp_004_rejects_more_than_six_folder_levels(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    directory = sequence / "m2"
    for _ in range(7):
        directory = directory / "a"
        directory.mkdir()
    _write_pdf(directory / "x.pdf")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-004" in {item.rule_id for item in findings}


def test_pmda_jp_005_rejects_empty_third_level_folder(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    (sequence / "m3" / "empty").mkdir(parents=True)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-005" in {item.rule_id for item in findings}


def test_pmda_jp_007_requires_m1_jp_folder(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    cover = sequence / "m1" / "jp" / "cover.pdf"
    cover.unlink()
    cover.parent.rmdir()

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-007" in {item.rule_id for item in findings}


def test_pmda_jp_008_requires_module_one_files_under_m1_jp(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    _write_pdf(sequence / "m1" / "outside.pdf")

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-008" in {item.rule_id for item in findings}


def test_japan_profile_reports_missing_message_and_checksum_files(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    message.unlink()
    (sequence / "sha256.txt").unlink()
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        receipt,
        profile_path=profile_path,
        execution_log=execution_log,
    )

    rule_ids = {item.rule_id for item in findings}
    assert "JP-eCTD4-003" in rule_ids
    assert "JP-eCTD4-030" in rule_ids
    assert next(
        item for item in execution_log if item["rule_id"] == "JP-ECTD4-PKG-PRECHECK"
    )["status"] == "executed"


def test_japan_profile_distinguishes_numeric_receipt_folder_from_sequence_folder(tmp_path: Path):
    receipt, message, _ = _package(tmp_path)
    numeric_receipt = tmp_path / "123456789"
    receipt.rename(numeric_receipt)
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        numeric_receipt,
        profile_path=profile_path,
        execution_log=execution_log,
    )

    assert "JP-eCTD4-002" not in {item.rule_id for item in findings}
    assert next(
        item for item in execution_log if item["rule_id"] == "JP-ECTD4-PKG-PRECHECK"
    )["status"] == "executed"


def test_japan_profile_accepts_selected_sequence_folder_as_root(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    execution_log = []

    findings = validate_submission(
        sequence,
        profile_path=profile_path,
        execution_log=execution_log,
    )

    assert "JP-eCTD4-002" not in {item.rule_id for item in findings}
    assert next(
        item for item in execution_log if item["rule_id"] == "JP-ECTD4-PKG-PRECHECK"
    )["status"] == "executed"


def test_pmda_jp_031_rejects_symlinked_directories(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    _write_pdf(outside / "hidden.pdf")
    link = sequence / "m3" / "linked"
    link.parent.mkdir(parents=True)
    link.symlink_to(outside, target_is_directory=True)

    findings = validate_pmda_jp_v4_package(receipt, message)

    assert "JP-eCTD4-031" in {item.rule_id for item in findings}


def test_pmda_jp_002_accepts_zero_padded_numeric_sequence_folder(tmp_path: Path):
    receipt, message, sequence = _package(tmp_path)
    zero_padded = receipt / "0001"
    sequence.rename(zero_padded)

    findings = validate_pmda_jp_v4_package(receipt, zero_padded / "submissionunit.xml")

    assert "JP-eCTD4-002" not in {item.rule_id for item in findings}
