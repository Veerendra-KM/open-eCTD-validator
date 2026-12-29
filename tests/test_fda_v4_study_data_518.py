from pathlib import Path
from types import SimpleNamespace

from open_ectd_validator.v4 import fda_study_data

STUDY_ID = "STUDY-518"
VALUE_OID = "1.2.3.4"
KEYWORD_OID = "1.2.3.5"
CONTEXT_OID = "1.2.3.6"


def _package(tmp_path, monkeypatch, documents, *, heading="ich_4.2.3.1"):
    root = tmp_path / "package"
    sequence = root / "1"
    sequence.mkdir(parents=True)
    context_xml = []
    document_xml = []
    for index, (doc_id, relative_path) in enumerate(documents):
        context_xml.append(
            f"""
            <component><contextOfUse><id root="cou-{index}"/>
              <code code="{heading}" codeSystem="{CONTEXT_OID}"/>
              <statusCode code="active"/>
              <derivedFrom><documentReference><id root="{doc_id}"/></documentReference></derivedFrom>
              <referencedBy><keyword><code code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></keyword></referencedBy>
            </contextOfUse></component>
            """
        )
        document_xml.append(
            f"""
            <component><document><id root="{doc_id}"/>
              <title value="{Path(relative_path).name}"/>
              <text><reference value="{relative_path}"/></text>
            </document></component>
            """
        )
        target = sequence / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"study data placeholder")

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <message><controlActProcess><subject><submissionUnit>
      <id root="unit-518"/>
      {''.join(context_xml)}
      <componentOf1><sequenceNumber value="1"/><submission><componentOf><application>
        <id root="app-518"/>
        {''.join(document_xml)}
        <referencedBy><keywordDefinition>
          <code code="ich_keyword_type_8" codeSystem="{KEYWORD_OID}"/>
          <statusCode code="active"/><value><item code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></value>
        </keywordDefinition></referencedBy>
      </application></componentOf></submission></componentOf1>
    </submissionUnit></subject></controlActProcess></message>"""
    (sequence / "submissionunit.xml").write_text(xml, encoding="utf-8")

    context_vocabulary = SimpleNamespace(
        vocabulary_id="ich-context-of-use",
        code_system_oid=CONTEXT_OID,
        codes=frozenset({"ich_4.2.3.1", "ich_5.3.1.1"}),
        labels={
            "ich_4.2.3.1": "4.2.3.1 Single dose toxicity",
            "ich_5.3.1.1": "5.3.1.1 Biopharmaceutic studies",
        },
    )
    ich_package = SimpleNamespace(
        vocabularies=(context_vocabulary,),
        keyword_type_by_oid={},
    )
    monkeypatch.setattr(fda_study_data, "load_ich_cv_package", lambda _path: ich_package)
    monkeypatch.setattr(
        fda_study_data, "_sender_defined_keyword_types",
        lambda _root, _package: {(STUDY_ID, VALUE_OID): "ich_keyword_type_8"},
    )
    return root


def test_518_accepts_send_dm_and_define(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-dm", "m4/datasets/study-518/tabulations/send/dm.xpt"),
            ("doc-define", "m4/datasets/study-518/tabulations/send/define.xml"),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_518(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()


def test_518_reports_missing_send_dm_dataset(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-ae", "m4/datasets/study-518/tabulations/send/ae.xpt"),
            ("doc-define", "m4/datasets/study-518/tabulations/send/define.xml"),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_518(root, "official-ich-cv.zip")
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-518"
    assert "dm.xpt" in result.findings[0].message


def test_518_reports_missing_define_xml(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [("doc-dm", "m4/datasets/study-518/tabulations/send/dm.xpt")],
    )
    result = fda_study_data.validate_fda_v4_criterion_518(root, "official-ich-cv.zip")
    assert len(result.findings) == 1
    assert "no corresponding define.xml" in result.findings[0].message


def test_518_accepts_sdtm_dm_and_define(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-dm", "m5/datasets/study-518/tabulations/sdtm/dm.xpt"),
            ("doc-define", "m5/datasets/study-518/tabulations/sdtm/define.xml"),
        ],
        heading="ich_5.3.1.1",
    )
    result = fda_study_data.validate_fda_v4_criterion_518(root, "official-ich-cv.zip")
    assert result.findings == ()


def test_518_reports_missing_adam_adsl_dataset(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-adae", "m5/datasets/study-518/analysis/adam/datasets/adae.xpt"),
            ("doc-define", "m5/datasets/study-518/analysis/adam/define.xml"),
        ],
        heading="ich_5.3.1.1",
    )
    result = fda_study_data.validate_fda_v4_criterion_518(root, "official-ich-cv.zip")
    assert len(result.findings) == 1
    assert "adsl.xpt" in result.findings[0].message


def test_518_infers_root_define_xml_for_single_family(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-dm", "m4/datasets/study-518/tabulations/send/dm.xpt"),
            ("doc-define", "m4/datasets/study-518/define.xml"),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_518(root, "official-ich-cv.zip")
    assert result.findings == ()


def test_518_marks_root_define_xml_ambiguous_for_mixed_families(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-dm", "m5/datasets/study-518/tabulations/sdtm/dm.xpt"),
            ("doc-adsl", "m5/datasets/study-518/analysis/adam/datasets/adsl.xpt"),
            ("doc-define", "m5/datasets/study-518/define.xml"),
        ],
        heading="ich_5.3.1.1",
    )
    result = fda_study_data.validate_fda_v4_criterion_518(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()
    assert "cannot be associated unambiguously" in result.detail


def test_518_is_not_applicable_without_standardized_dataset_folders(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [("doc-legacy", "m4/datasets/study-518/legacy/dm.xpt")],
    )
    result = fda_study_data.validate_fda_v4_criterion_518(root, "official-ich-cv.zip")
    assert result.status == "not_applicable"
    assert result.findings == ()


def test_518_requires_ich_cv_package(tmp_path):
    result = fda_study_data.validate_fda_v4_criterion_518(tmp_path, None)
    assert result.status == "not_evaluable"
    assert "ICH CV package" in result.detail
