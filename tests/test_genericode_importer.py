from __future__ import annotations

from pathlib import Path

import pytest

from open_ectd_validator.v4.controlled_vocabulary import import_genericode


GENERICODE_NS = "http://docs.oasis-open.org/codelist/ns/genericode/1.0/"


def _write(path: Path, xml: str) -> Path:
    path.write_text(xml, encoding="utf-8")
    return path


def _codelist(rows: str, *, namespace: bool = True) -> str:
    xmlns = f' xmlns="{GENERICODE_NS}"' if namespace else ""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<CodeList{xmlns}>
  <Identification><ShortName>sample-vocabulary</ShortName><Version>1</Version></Identification>
  <ColumnSet>
    <Column Id="code"><ShortName>Code</ShortName></Column>
    <Column Id="label"><ShortName>Label</ShortName></Column>
    <Column Id="status"><ShortName>Status</ShortName></Column>
  </ColumnSet>
  <SimpleCodeList>{rows}</SimpleCodeList>
</CodeList>"""


def _row(code: str, label: str, status: str = "Active") -> str:
    return f"""<Row>
      <Value ColumnRef="code"><SimpleValue>{code}</SimpleValue></Value>
      <Value ColumnRef="label"><SimpleValue>{label}</SimpleValue></Value>
      <Value ColumnRef="status"><SimpleValue>{status}</SimpleValue></Value>
    </Row>"""


def test_imports_namespaced_genericode_and_preserves_metadata(tmp_path: Path) -> None:
    source = _write(
        tmp_path / "sample.xml",
        _codelist(_row("JP-A", "Initial application") + _row("JP-B", "Variation", "Retired")),
    )

    vocabulary = import_genericode(
        source, "jp-submission-type", "2026-11", "code", "label"
    )

    assert vocabulary.vocabulary_id == "jp-submission-type"
    assert vocabulary.version == "2026-11"
    assert vocabulary.codes == frozenset({"JP-A", "JP-B"})
    assert vocabulary.labels == {
        "JP-A": "Initial application",
        "JP-B": "Variation",
    }
    assert vocabulary.statuses == {"JP-A": "Active", "JP-B": "Retired"}
    assert vocabulary.source_file == "sample.xml"
    assert vocabulary.source_sha256 and len(vocabulary.source_sha256) == 64


def test_imports_genericode_without_default_namespace(tmp_path: Path) -> None:
    source = _write(
        tmp_path / "plain.xml",
        _codelist(_row("A1", "Plain namespace"), namespace=False),
    )

    vocabulary = import_genericode(source, "plain", "1", "code", "label")

    assert vocabulary.codes == frozenset({"A1"})
    assert vocabulary.labels["A1"] == "Plain namespace"


def test_supports_nested_column_ref_representation(tmp_path: Path) -> None:
    xml = f"""<CodeList xmlns="{GENERICODE_NS}">
      <SimpleCodeList><Row>
        <Value><ColumnRef Ref="code"/><SimpleValue>JP-C</SimpleValue></Value>
        <Value><ColumnRef Ref="label"/><SimpleValue>Nested reference</SimpleValue></Value>
      </Row></SimpleCodeList>
    </CodeList>"""
    source = _write(tmp_path / "nested.xml", xml)

    vocabulary = import_genericode(source, "nested", "1", "code", "label")

    assert vocabulary.codes == frozenset({"JP-C"})
    assert vocabulary.labels == {"JP-C": "Nested reference"}


def test_rejects_duplicate_codes(tmp_path: Path) -> None:
    source = _write(
        tmp_path / "duplicate.xml",
        _codelist(_row("DUP", "First") + _row("DUP", "Second")),
    )

    with pytest.raises(ValueError, match="Duplicate code 'DUP'"):
        import_genericode(source, "duplicates", "1", "code", "label")


def test_rejects_missing_selected_code_column_values(tmp_path: Path) -> None:
    source = _write(
        tmp_path / "wrong-column.xml",
        _codelist(_row("A1", "Known label")),
    )

    with pytest.raises(ValueError, match="No codes found"):
        import_genericode(source, "wrong-column", "1", "not-a-column")


@pytest.mark.parametrize(
    ("vocabulary_id", "version", "code_column"),
    [
        (" ", "1", "code"),
        ("valid", " ", "code"),
        ("valid", "1", " "),
    ],
)
def test_requires_explicit_nonempty_mapping_inputs(
    tmp_path: Path, vocabulary_id: str, version: str, code_column: str
) -> None:
    source = _write(tmp_path / "valid.xml", _codelist(_row("A1", "Label")))

    with pytest.raises(ValueError, match="required"):
        import_genericode(source, vocabulary_id, version, code_column)


def test_rejects_non_codelist_root_and_malformed_xml(tmp_path: Path) -> None:
    wrong_root = _write(tmp_path / "wrong.xml", "<NotCodeList/>")
    malformed = _write(tmp_path / "malformed.xml", "<CodeList><SimpleCodeList>")

    with pytest.raises(ValueError, match="not a Genericode CodeList"):
        import_genericode(wrong_root, "wrong", "1", "code")
    with pytest.raises(ValueError, match="Could not parse"):
        import_genericode(malformed, "malformed", "1", "code")


def test_rejects_non_xml_input(tmp_path: Path) -> None:
    source = tmp_path / "codes.csv"
    source.write_text("code,label\nA1,Label\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Genericode XML"):
        import_genericode(source, "csv", "1", "code")


def test_external_entities_are_not_expanded(tmp_path: Path) -> None:
    secret = _write(tmp_path / "secret.txt", "SHOULD_NOT_BE_READ")
    source = _write(
        tmp_path / "external-entity.xml",
        f'''<?xml version="1.0"?>
<!DOCTYPE CodeList [<!ENTITY ext SYSTEM "{secret.as_uri()}">]>
<CodeList xmlns="{GENERICODE_NS}">
  <SimpleCodeList><Row>
    <Value ColumnRef="code"><SimpleValue>&ext;</SimpleValue></Value>
  </Row></SimpleCodeList>
</CodeList>''',
    )

    # With entity resolution disabled, the external entity cannot supply a code.
    with pytest.raises(ValueError, match="No codes found"):
        import_genericode(source, "xxe", "1", "code")
