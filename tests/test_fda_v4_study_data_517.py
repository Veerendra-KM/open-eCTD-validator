from pathlib import Path
from types import SimpleNamespace

from open_ectd_validator.v4 import fda_study_data

STUDY_ID = "STUDY-517"
VALUE_OID = "1.2.3.4"
KEYWORD_OID = "1.2.3.5"
CONTEXT_OID = "1.2.3.6"
DOC_TYPE_OID = "1.2.3.7"


def _package(tmp_path, monkeypatch, documents, *, heading="ich_4.2.3.1"):
    root = tmp_path / "package"
    sequence = root / "1"
    sequence.mkdir(parents=True)
    context_xml = []
    document_xml = []
    for index, (doc_id, relative_path, doc_type) in enumerate(documents):
        doc_type_xml = (
            f'<keyword><code code="{doc_type}" codeSystem="{DOC_TYPE_OID}"/></keyword>'
            if doc_type else ""
        )
        context_xml.append(
            f"""
            <component><contextOfUse><id root="cou-{index}"/>
              <code code="{heading}" codeSystem="{CONTEXT_OID}"/>
              <statusCode code="active"/>
              <derivedFrom><documentReference><id root="{doc_id}"/></documentReference></derivedFrom>
              <referencedBy>
                <keyword><code code="{STUDY_ID}" codeSystem="{VALUE_OID}"/></keyword>
                {doc_type_xml}
              </referencedBy>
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
        target.write_bytes(b"standardized dataset or define placeholder")

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <message><controlActProcess><subject><submissionUnit>
      <id root="unit-517"/>
      {''.join(context_xml)}
      <componentOf1><sequenceNumber value="1"/><submission><componentOf><application>
        <id root="app-517"/>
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
    document_type_vocabulary = SimpleNamespace(
        vocabulary_id="ich-document-type",
        code_system_oid=DOC_TYPE_OID,
        codes=frozenset({
            "data-tabulation-dataset-sdtm",
            "data-tabulation-dataset-send",
            "analysis-dataset-adam",
            "data-tabulation-data-definition",
            "analysis-data-definition",
        }),
        labels={},
    )
    ich_package = SimpleNamespace(
        vocabularies=(context_vocabulary, document_type_vocabulary),
        keyword_type_by_oid={},
    )
    monkeypatch.setattr(fda_study_data, "load_ich_cv_package", lambda _path: ich_package)
    monkeypatch.setattr(
        fda_study_data, "_sender_defined_keyword_types",
        lambda _root, _package: {(STUDY_ID, VALUE_OID): "ich_keyword_type_8"},
    )
    return root


def test_517_accepts_send_dataset_document_type(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [("doc-send", "m4/datasets/study-517/tabulations/send/dm.xpt", "data-tabulation-dataset-send")],
    )
    result = fda_study_data.validate_fda_v4_criterion_517(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()


def test_517_rejects_wrong_dataset_document_type(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [("doc-send", "m4/datasets/study-517/tabulations/send/dm.xpt", "data-tabulation-dataset-sdtm")],
    )
    result = fda_study_data.validate_fda_v4_criterion_517(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-517"
    assert result.findings[0].severity == "ERROR"
    assert "data-tabulation-dataset-send" in result.findings[0].message


def test_517_reports_missing_dataset_document_type(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [("doc-send", "m4/datasets/study-517/tabulations/send/dm.xpt", None)],
    )
    result = fda_study_data.validate_fda_v4_criterion_517(root, "official-ich-cv.zip")
    assert len(result.findings) == 1
    assert "expected 'data-tabulation-dataset-send'" in result.findings[0].message


def test_517_accepts_sdtm_and_adam_document_types(tmp_path, monkeypatch):
    sdtm_root = _package(
        tmp_path / "sdtm", monkeypatch,
        [("doc-sdtm", "m5/datasets/study-517/tabulations/sdtm/dm.xpt", "data-tabulation-dataset-sdtm")],
        heading="ich_5.3.1.1",
    )
    sdtm = fda_study_data.validate_fda_v4_criterion_517(sdtm_root, "official-ich-cv.zip")
    assert sdtm.findings == ()

    adam_root = _package(
        tmp_path / "adam", monkeypatch,
        [("doc-adam", "m5/datasets/study-517/analysis/adam/datasets/adsl.xpt", "analysis-dataset-adam")],
        heading="ich_5.3.1.1",
    )
    adam = fda_study_data.validate_fda_v4_criterion_517(adam_root, "official-ich-cv.zip")
    assert adam.findings == ()


def test_517_accepts_define_xml_document_type_for_tabulation(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-send", "m4/datasets/study-517/tabulations/send/dm.xpt", "data-tabulation-dataset-send"),
            ("doc-define", "m4/datasets/study-517/tabulations/send/define.xml", "data-tabulation-data-definition"),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_517(root, "official-ich-cv.zip")
    assert result.findings == ()


def test_517_infers_root_define_xml_from_single_dataset_family(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-send", "m4/datasets/study-517/tabulations/send/dm.xpt", "data-tabulation-dataset-send"),
            ("doc-define", "m4/datasets/study-517/define.xml", "data-tabulation-data-definition"),
        ],
    )
    result = fda_study_data.validate_fda_v4_criterion_517(root, "official-ich-cv.zip")
    assert result.findings == ()


def test_517_marks_root_define_xml_ambiguous_for_mixed_families(tmp_path, monkeypatch):
    root = _package(
        tmp_path, monkeypatch,
        [
            ("doc-send", "m5/datasets/study-517/tabulations/sdtm/dm.xpt", "data-tabulation-dataset-sdtm"),
            ("doc-adam", "m5/datasets/study-517/analysis/adam/datasets/adsl.xpt", "analysis-dataset-adam"),
            ("doc-define", "m5/datasets/study-517/define.xml", "data-tabulation-data-definition"),
        ],
        heading="ich_5.3.1.1",
    )
    result = fda_study_data.validate_fda_v4_criterion_517(root, "official-ich-cv.zip")
    assert result.status == "not_evaluable"
    assert result.findings == ()
    assert "cannot be associated unambiguously" in result.detail


def test_517_requires_ich_cv_package(tmp_path):
    result = fda_study_data.validate_fda_v4_criterion_517(tmp_path, None)
    assert result.status == "not_evaluable"
    assert "ICH CV package" in result.detail
