from pathlib import Path

import yaml


def test_pmda_cv_pipeline_wrapper_requires_both_source_packages():
    profile_path = Path(__file__).resolve().parents[1] / "profiles" / "japan_ectd_4_0.yaml"
    profile = yaml.safe_load(profile_path.read_text(encoding="utf-8"))
    wrapper = next(
        rule for rule in profile["rules"]
        if rule["rule_id"] == "JP-ECTD4-CV-PRECHECK"
    )

    assert wrapper["status"] == "implemented_generic"
    assert wrapper["regulatory_criterion"] is False
    assert set(wrapper["source_ids"]) == {
        "pmda_package", "pmda_cv", "pmda_oid", "ich_cv"
    }
