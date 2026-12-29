from pathlib import Path
import hashlib

import yaml
from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests" / "fixtures" / "golden_corpus_manifest.yaml"


def test_corpus_manifest_has_unique_safe_fixture_paths_and_explicit_provenance():
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    fixtures = manifest["fixtures"]
    assert fixtures
    ids = [item["fixture_id"] for item in fixtures]
    paths = [item["path"] for item in fixtures]
    assert len(ids) == len(set(ids))
    assert len(paths) == len(set(paths))

    root = MANIFEST.parent.resolve()
    for item in fixtures:
        relative = Path(item["path"])
        assert not relative.is_absolute()
        assert ".." not in relative.parts
        target = (root / relative).resolve()
        assert root in target.parents
        assert target.is_file()
        assert item["provenance"] in {"synthetic", "public_official", "authorized_deidentified"}
        assert item["evidence_status"] in {
            "synthetic_regression_only", "candidate_pending_review", "gold_standard_accepted"
        }
        etree.parse(str(target))
        if item["evidence_status"] == "gold_standard_accepted":
            assert item["provenance"] != "synthetic"
            assert item["sha256"] and len(item["sha256"]) == 64
            assert item.get("review_record")
            actual = hashlib.sha256(target.read_bytes()).hexdigest()
            assert actual == item["sha256"]
        elif item["provenance"] == "synthetic":
            assert item["evidence_status"] == "synthetic_regression_only"


def test_current_synthetic_fixtures_are_not_misrepresented_as_golden():
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["acceptance_policy"]["synthetic_fixtures_must_not_be_counted_as_real_submission_coverage"]
    assert manifest["acceptance_policy"]["missing_hash_or_source_evidence_is_not_a_pass"]
    assert all(item["evidence_status"] == "synthetic_regression_only" for item in manifest["fixtures"])
    assert all(item["sha256"] is None for item in manifest["fixtures"])
