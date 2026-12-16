from pathlib import Path

from open_ectd_validator.sequence_history import build_sequence_history


XLINK = "http://www.w3.org/1999/xlink"


def _write_sequence(root: Path, number: str, leaves: str):
    folder = root / number
    folder.mkdir(parents=True)
    (folder / "index.xml").write_text(
        f'<root xmlns:xlink="{XLINK}">{leaves}</root>', encoding="utf-8"
    )


def test_history_processes_sequences_in_numeric_order_not_creation_order(tmp_path: Path):
    # Deliberately create the later sequence first. History reconstruction must
    # still apply the initial New before the subsequent Replace operation.
    _write_sequence(
        tmp_path,
        "0002",
        '<leaf ID="replacement" operation="Replace" '
        'modified-file="m3/original.pdf" xlink:href="m3/revised.pdf"/>',
    )
    _write_sequence(
        tmp_path,
        "0001",
        '<leaf ID="original" operation="New" xlink:href="m3/original.pdf"/>',
    )

    result = build_sequence_history(tmp_path)

    assert [event["sequence"] for event in result["events"]] == ["0001", "0002"]
    assert [event["status"] for event in result["events"]] == ["added", "replaced"]
    assert [item["href"] for item in result["active_documents"]] == ["m3/revised.pdf"]
