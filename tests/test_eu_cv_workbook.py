from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import Workbook

from open_ectd_validator.v4.controlled_vocabulary import load_eu_cv_workbook


def _workbook(path: Path) -> Path:
    workbook = Workbook()
    index = workbook.active
    index.title = "Index"
    index.append(["Code System", None, None, None, "Location"])
    index.append(["Type", "Code Set Name", "Short-name", "Code System OID", "Package Version"])
    index.append(["EU", "EU Application Submission Type", "eu-application-submission-type",
                  "2.16.840.1.113883.3.6905.1.11.3", "EU eCTD v4.0 CV v4"])
    index.append(["EU", "EU Context of Use", "eu-context-of-use",
                  "2.16.840.1.113883.3.6905.1.17.3", "EU eCTD v4.0 CV v4"])

    submission = workbook.create_sheet("EU Application Submission Type")
    submission.append(["codeSystem Name", "EU Application Submission Type"])
    submission.append(["Description", "Provides submission types"])
    submission.append(["XPATH", "/message/submission/code/@code"])
    submission.append(["codeSystem OID", "2.16.840.1.113883.3.6905.1.11.3"])
    submission.append(["EU Support Period Start Date", "2026-12"])
    submission.append(["Revision Notes", "2 new terms"])
    submission.append([None] * 9)
    submission.append(["Code", "Description", "Remarks", "Status", "Operation"])
    submission.append([100000155689, "Initial Marketing Authorisation Application", "-", "Active", "-"])
    submission.append([100000155690, "Variation Type IA", "-", "Active", "Added"])

    context = workbook.create_sheet("EU Context of Use")
    context.append(["codeSystem Name", "EU Context of Use"])
    context.append(["Description", "Indicates CTD heading"])
    context.append(["XPATH 1", "/message/contextOfUse/code/@code"])
    context.append(["XPATH 2", "/message/contextOfUse/referencedBy/keyword/code/@code"])
    context.append(["codeSystem OID", "2.16.840.1.113883.3.6905.1.17.3"])
    context.append(["EU Support Period Start Date", "2026-12"])
    context.append(["Revision Notes", "Updated optional keywords"])
    context.append([None] * 15)
    context.append(["Code", "Description", "Keyword Language", "Keyword Country",
                    "Keyword DocType", "Keyword PI Doc Type", "Keyword Product Form",
                    "Keyword Strength", "Keyword Group title", "Status", "Operation"])
    context.append([100000164029, "M1.0 Cover Letter", "R", "R", "R", "-", "-", "-", "-",
                    "Active", "-"])
    context.append([100000164039, "M1.4.1 Expert on Quality", "-", "-", "-", "-", "-", "-", "O",
                    "Active", "Updated"])

    workbook.save(path)
    return path


def test_loads_eu_cv_v4_sheets_with_explicit_oids_and_status(tmp_path: Path) -> None:
    registry = load_eu_cv_workbook(_workbook(tmp_path / "eu-cv.xlsx"))

    submission = registry.get("eu-application-submission-type", "4")
    context = registry.get("eu-context-of-use", "4")
    assert submission is not None
    assert context is not None
    assert submission.code_system_oid == "2.16.840.1.113883.3.6905.1.11.3"
    assert context.code_system_oid == "2.16.840.1.113883.3.6905.1.17.3"
    assert submission.labels["100000155689"] == "Initial Marketing Authorisation Application"
    assert submission.source_sha256 and len(submission.source_sha256) == 64
    assert registry.validate("eu-application-submission-type", "100000155689", "4") is None
    assert registry.validate("eu-application-submission-type", "999999", "4") is not None
    assert len(registry.entries()) == 2


def test_rejects_non_workbook_and_empty_version(tmp_path: Path) -> None:
    source = tmp_path / "not-a-workbook.txt"
    source.write_text("not xlsx", encoding="utf-8")
    with pytest.raises(ValueError, match="xlsx workbook"):
        load_eu_cv_workbook(source)
    with pytest.raises(ValueError, match="version"):
        load_eu_cv_workbook(_workbook(tmp_path / "eu-cv.xlsx"), version=" ")
