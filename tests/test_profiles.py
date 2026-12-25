from pathlib import Path

import pytest

from open_ectd_validator.profiles import load_profile


ROOT = Path(__file__).resolve().parents[1]
FDA_PROFILE = ROOT / "profiles" / "fda_ectd_3_2_2.yaml"
FDA_V4_PROFILE = ROOT / "profiles" / "fda_ectd_4_0.yaml"


def test_fda_profile_loads_with_versioned_metadata() -> None:
    profile = load_profile(FDA_PROFILE)
    assert profile.profile_id == "FDA-ECTD-3.2.2"
    assert profile.ectd_version == "3.2.2"
    assert profile.module_1_version == "3.3"
    assert profile.sources["fda_standards"]["version"]


def test_profile_distinguishes_generic_checks_from_regulatory_criteria() -> None:
    profile = load_profile(FDA_PROFILE)
    sequence_rule = next(rule for rule in profile.rules if rule.rule_id == "SEQ-001")
    criteria_rule = next(rule for rule in profile.rules if rule.rule_id == "FDA-VAL-001")
    assert sequence_rule.status == "implemented_generic"
    assert sequence_rule.regulatory_criterion is False
    assert criteria_rule.status == "not_implemented"
    assert criteria_rule.regulatory_criterion is True
    criterion_2 = next(rule for rule in profile.rules if rule.rule_id == "FDA-CRIT-0002")
    assert criterion_2.status == "implemented_independent_precheck"
    assert criterion_2.regulatory_criterion is True


def test_fda_v4_profile_loads_with_incremental_implemented_prechecks() -> None:
    profile = load_profile(FDA_V4_PROFILE)
    assert profile.profile_id == "FDA-ECTD-4.0"
    assert profile.ectd_version == "4.0"
    assert profile.module_1_version == "FDA Regional eCTD v4.0 IG 1.9"
    assert profile.sources["fda_validation_criteria"]["version"].startswith("1.7")
    statuses = {rule.rule_id: rule.status for rule in profile.rules}
    assert statuses["ICH-ECTD4-MSG-001"] == "implemented_independent_precheck"
    assert statuses["ICH-ECTD4-CV-001"] == "partial_infrastructure"
    assert statuses["FDA-ECTD4-M1-001"] == "not_implemented"
    assert statuses["FDA-ECTD4-VAL-001"] == "not_implemented"
    assert statuses["US-eCTD4-501"] == "implemented_independent_precheck"
    assert statuses["US-eCTD4-558"] == "implemented_independent_precheck"
    assert statuses["US-eCTD4-554"] == "implemented_independent_precheck"
    # Internal supporting checks may be implemented without being FDA-numbered
    # regulatory criteria. Keep this exception explicit so it cannot inflate
    # the profile's regulatory-criterion coverage.
    assert statuses["FDA-FC-ALIAS-001"] == "implemented_independent_precheck"
    assert statuses["US-eCTD4-563"] == "implemented_independent_precheck"
    alias_precheck = next(rule for rule in profile.rules if rule.rule_id == "FDA-FC-ALIAS-001")
    assert alias_precheck.regulatory_criterion is False
    assert all(
        rule.regulatory_criterion
        or rule.status == "implemented_generic"
        or rule.rule_id == "FDA-FC-ALIAS-001"
        for rule in profile.rules
    )


def test_fda_v4_profile_does_not_claim_v3_specific_rule_support() -> None:
    profile = load_profile(FDA_V4_PROFILE)
    rule_ids = {rule.rule_id for rule in profile.rules}
    assert "FDA-CRIT-0002" not in rule_ids
    assert "FDA-ECTD4-VAL-001" in rule_ids
    assert "ICH-ECTD4-MSG-001" in rule_ids
    assert "FDA-ECTD4-M1-001" in rule_ids


def test_profile_rejects_unknown_source_reference(tmp_path: Path) -> None:
    invalid = tmp_path / "invalid.yaml"
    invalid.write_text(
        "profile_id: test\nname: Test\nauthority: Test\nectd_version: '3'\n"
        "module_1_version: '1'\ndescription: Test\nsources: {}\n"
        "rules:\n  - rule_id: R1\n    title: Rule\n    status: planned\n"
        "    regulatory_criterion: true\n    description: Test\n"
        "    source_ids: [missing]\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unknown source"):
        load_profile(invalid)


def test_profile_rejects_duplicate_rule_ids(tmp_path: Path) -> None:
    invalid = tmp_path / "duplicate-rule.yaml"
    invalid.write_text(
        "profile_id: test\nname: Test\nauthority: Test\nectd_version: '3'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  source: {title: Source, version: '1', url: 'https://example.test'}\n"
        "rules:\n"
        "  - rule_id: R1\n    title: First\n    status: planned\n"
        "    regulatory_criterion: true\n    description: First rule\n"
        "    source_ids: [source]\n"
        "  - rule_id: R1\n    title: Duplicate\n    status: planned\n"
        "    regulatory_criterion: true\n    description: Duplicate rule\n"
        "    source_ids: [source]\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unique"):
        load_profile(invalid)


REGIONAL_PROFILES = [
    ROOT / "profiles" / "eu_ectd_3_2_2.yaml",
    ROOT / "profiles" / "eu_ectd_4_0.yaml",
    ROOT / "profiles" / "health_canada_ectd_3_2_2.yaml",
    ROOT / "profiles" / "australia_ectd_3_2_2.yaml",
    ROOT / "profiles" / "australia_ectd_4_0.yaml",
    ROOT / "profiles" / "japan_ectd_4_0.yaml",
]


@pytest.mark.parametrize("profile_path", REGIONAL_PROFILES, ids=lambda path: path.stem)
def test_regional_profiles_load_and_keep_regulatory_rules_unimplemented(profile_path: Path) -> None:
    profile = load_profile(profile_path)
    assert profile.profile_id
    assert profile.ectd_version in {"3.2.2", "4.0"}
    assert profile.sources
    assert profile.rules
    assert all(rule.status in {"not_implemented", "planned", "partial_infrastructure", "implemented_generic", "implemented_independent_precheck"} for rule in profile.rules)
    assert all(
        rule.regulatory_criterion or rule.status == "implemented_generic"
        for rule in profile.rules
    )
    assert all(rule.source_ids for rule in profile.rules)


def test_regional_profiles_do_not_inherit_us_fda_criterion_2() -> None:
    for profile_path in REGIONAL_PROFILES:
        profile = load_profile(profile_path)
        assert all(rule.rule_id != "FDA-CRIT-0002" for rule in profile.rules)


def test_eu_v3_profile_marks_only_limited_regional_prechecks_as_implemented() -> None:
    profile = load_profile(ROOT / "profiles" / "eu_ectd_3_2_2.yaml")
    statuses = {rule.rule_id: rule.status for rule in profile.rules}
    assert statuses["EU-M1-001"] == "implemented_independent_precheck"
    assert statuses["DTD-001"] == "implemented_generic"
    assert statuses["DTD-002"] == "implemented_independent_precheck"
    assert statuses["EU-VAL-001"] == "not_implemented"
    assert statuses["EU-FMT-001"] == "not_implemented"


def test_profile_loads_and_validates_declarative_executable_rule(tmp_path: Path) -> None:
    profile_path = tmp_path / "declarative.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '3.2.2'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC: {title: Spec, version: '1', url: 'https://example.org/spec'}\n"
        "rules:\n  - rule_id: RULE-01\n    title: Test rule\n"
        "    status: implemented_independent_precheck\n    regulatory_criterion: true\n"
        "    description: Test\n    source_ids: [SRC]\n"
        "    executable_rule:\n      rule_id: RULE-01\n      severity: ERROR\n"
        "      message: Missing file\n      predicate: {operator: path_missing, path: test.xml}\n",
        encoding="utf-8",
    )
    profile = load_profile(profile_path)
    assert profile.rules[0].executable_rule["predicate"]["operator"] == "path_missing"


def test_profile_rejects_unapproved_executable_predicate(tmp_path: Path) -> None:
    profile_path = tmp_path / "unsafe-predicate.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '3.2.2'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC: {title: Spec, version: '1', url: 'https://example.org/spec'}\n"
        "rules:\n  - rule_id: RULE-01\n    title: Test rule\n"
        "    status: implemented_independent_precheck\n    regulatory_criterion: true\n"
        "    description: Test\n    source_ids: [SRC]\n"
        "    executable_rule:\n      rule_id: RULE-01\n      predicate: {operator: python_eval, path: x}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Unsupported predicate"):
        load_profile(profile_path)



def test_fda_v4_criterion_501_warns_when_description_limits_are_exceeded(tmp_path: Path) -> None:
    from open_ectd_validator.rule_engine import execute_profile

    sequence = tmp_path / "0001"
    sequence.mkdir()
    unit_title = "U" * 129
    document_title = "D" * 513
    display_name = "K" * 513
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <PORP_IN000001UV xmlns="urn:hl7-org:v3">
      <controlActProcess><subject><submissionUnit>
        <title value="{unit_title}"/>
        <componentOf1><submission><componentOf><application>
          <component><document><title value="{document_title}"/></document></component>
        </application></componentOf></submission></componentOf1>
        <keywordDefinition><displayName value="{display_name}"/></keywordDefinition>
      </submissionUnit></subject></controlActProcess>
    </PORP_IN000001UV>"""
    (sequence / "submissionunit.xml").write_text(xml, encoding="utf-8")

    result = execute_profile(FDA_V4_PROFILE, tmp_path)
    execution = next(item for item in result.executions if item.rule_id == "US-eCTD4-501")

    assert execution.status == "executed"
    assert execution.finding_count == 1
    assert len(result.findings) == 1
    assert result.findings[0].rule_id == "US-eCTD4-501"
    assert result.findings[0].severity == "WARNING"


def test_fda_v4_criterion_501_accepts_exact_description_boundaries(tmp_path: Path) -> None:
    from open_ectd_validator.rule_engine import execute_profile

    sequence = tmp_path / "0001"
    sequence.mkdir()
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <PORP_IN000001UV xmlns="urn:hl7-org:v3">
      <controlActProcess><subject><submissionUnit>
        <title value="{"U" * 128}"/>
        <componentOf1><submission><componentOf><application>
          <component><document><title value="{"D" * 512}"/></document></component>
        </application></componentOf></submission></componentOf1>
        <keywordDefinition><displayName value="{"K" * 512}"/></keywordDefinition>
      </submissionUnit></subject></controlActProcess>
    </PORP_IN000001UV>"""
    (sequence / "submissionunit.xml").write_text(xml, encoding="utf-8")

    result = execute_profile(FDA_V4_PROFILE, tmp_path)
    execution = next(item for item in result.executions if item.rule_id == "US-eCTD4-501")

    assert execution.status == "executed"
    assert execution.finding_count == 0
    assert not [finding for finding in result.findings if finding.rule_id == "US-eCTD4-501"]



V4_REGIONAL_PROFILES = [
    ROOT / "profiles" / "fda_ectd_4_0.yaml",
    ROOT / "profiles" / "eu_ectd_4_0.yaml",
    ROOT / "profiles" / "australia_ectd_4_0.yaml",
    ROOT / "profiles" / "japan_ectd_4_0.yaml",
]


@pytest.mark.parametrize("profile_path", V4_REGIONAL_PROFILES, ids=lambda path: path.stem)
def test_v4_regional_package_inventory_records_source_evidence(profile_path: Path) -> None:
    profile = load_profile(profile_path)
    assert profile.package_inventory.source_ids
    assert all(source_id in profile.sources for source_id in profile.package_inventory.source_ids)
    if profile.profile_id == "AU-ECTD-4.0":
        assert profile.package_inventory.status == "configured"
        assert profile.package_inventory.allowed_files == ("warnings.xml",)
        assert profile.package_inventory.source_ids == ("tga_v4_module_1",)
    else:
        assert profile.package_inventory.status == "not_configured"
        assert profile.package_inventory.allowed_files == ()


@pytest.mark.parametrize("allow_list", ["../outside.txt", "/absolute/file.txt", r"1\\regional.xml", "."])
def test_profile_rejects_unsafe_package_inventory_allow_list_paths(tmp_path: Path, allow_list: str) -> None:
    profile_path = tmp_path / "unsafe-inventory.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC: {title: Spec, version: '1', url: 'https://example.org/spec'}\n"
        "package_inventory:\n  status: configured\n  allowed_files:\n"
        f"    - '{allow_list}'\n"
        "rules: []\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Unsafe package inventory"):
        load_profile(profile_path)


def test_profile_rejects_configured_inventory_without_explicit_files(tmp_path: Path) -> None:
    profile_path = tmp_path / "empty-configured-inventory.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\nsources: {}\nrules: []\n"
        "package_inventory:\n  status: configured\n  allowed_files: []\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="must contain at least one"):
        load_profile(profile_path)



def test_fda_v4_503_profile_preserves_official_severity_and_effective_date() -> None:
    profile = load_profile(FDA_V4_PROFILE)
    rule = next(item for item in profile.rules if item.rule_id == "US-eCTD4-503")

    assert rule.status == "implemented_independent_precheck"
    assert rule.regulatory_severity == "High Error"
    assert rule.effective_date == "2024-09-16"
    assert rule.source_ids == (
        "fda_validation_criteria",
        "fda_regional_implementation_guide",
    )


def test_profile_rejects_invalid_regulatory_effective_date(tmp_path: Path) -> None:
    invalid = tmp_path / "invalid-effective-date.yaml"
    invalid.write_text(
        "profile_id: test\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC: {title: Spec, version: '1', url: 'https://example.test'}\n"
        "rules:\n  - rule_id: R1\n    title: Rule\n    status: not_implemented\n"
        "    regulatory_criterion: true\n    regulatory_severity: High Error\n"
        "    effective_date: 2026-13-40\n    description: Test\n    source_ids: [SRC]\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="effective_date"):
        load_profile(invalid)



def test_implemented_fda_v4_criteria_retain_official_severity_and_effective_dates() -> None:
    profile = load_profile(FDA_V4_PROFILE)
    rules = {item.rule_id: item for item in profile.rules}

    assert (rules["US-eCTD4-501"].regulatory_severity, rules["US-eCTD4-501"].effective_date) == (
        "Warning", "2024-09-16"
    )
    assert (rules["US-eCTD4-502"].regulatory_severity, rules["US-eCTD4-502"].effective_date) == (
        "High Error", "2024-09-16"
    )
    assert (rules["US-eCTD4-503"].regulatory_severity, rules["US-eCTD4-503"].effective_date) == (
        "High Error", "2024-09-16"
    )
    assert (rules["US-eCTD4-558"].regulatory_severity, rules["US-eCTD4-558"].effective_date) == (
        "High Error", "2025-02-18"
    )



def test_fda_v4_505_profile_preserves_warning_severity_and_effective_date() -> None:
    profile = load_profile(FDA_V4_PROFILE)
    rule = next(item for item in profile.rules if item.rule_id == "US-eCTD4-505")

    assert rule.status == "implemented_independent_precheck"
    assert rule.regulatory_severity == "Warning"
    assert rule.effective_date == "2024-09-16"
    assert rule.source_ids == ("fda_validation_criteria", "ich_implementation_guide")


def test_profile_source_release_metadata_and_artifact_fingerprint_are_preserved(tmp_path: Path) -> None:
    profile_path = tmp_path / "source-provenance.yaml"
    fingerprint = "A" * 64
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC:\n    title: Regional guide\n    version: '1.2'\n"
        "    url: https://example.org/guide\n    release_status: draft\n"
        "    published_date: '2026-12-08'\n    retrieved_date: '2026-12-18'\n"
        "    artifact_name: guide.zip\n    artifact_sha256: " + fingerprint + "\n"
        "rules: []\n",
        encoding="utf-8",
    )
    source = load_profile(profile_path).sources["SRC"]
    assert source["release_status"] == "draft"
    assert source["published_date"] == "2026-12-08"
    assert source["retrieved_date"] == "2026-12-18"
    assert source["artifact_name"] == "guide.zip"
    assert source["artifact_sha256"] == fingerprint.lower()


def test_profile_source_without_lifecycle_metadata_defaults_to_unknown(tmp_path: Path) -> None:
    profile_path = tmp_path / "unknown-source-status.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC: {title: Spec, version: '1', url: 'https://example.org/spec'}\n"
        "rules: []\n",
        encoding="utf-8",
    )
    assert load_profile(profile_path).sources["SRC"]["release_status"] == "unknown"


@pytest.mark.parametrize(
    ("metadata", "message"),
    [
        ("release_status: unofficial", "release_status"),
        ("published_date: '2026-13-40'", "published_date"),
        ("artifact_sha256: 'not-a-hash'", "artifact_sha256"),
        ("artifact_name: '../guide.zip'", "artifact_name"),
    ],
)
def test_profile_rejects_invalid_source_provenance_metadata(
    tmp_path: Path, metadata: str, message: str
) -> None:
    profile_path = tmp_path / "invalid-source-provenance.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC:\n    title: Spec\n    version: '1'\n"
        "    url: https://example.org/spec\n    " + metadata + "\n"
        "rules: []\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=message):
        load_profile(profile_path)


def test_profile_source_artifact_verification_matches_and_detects_mismatch(tmp_path: Path) -> None:
    from open_ectd_validator.profiles import verify_profile_source_artifact

    artifact = tmp_path / "guide.zip"
    artifact.write_bytes(b"verified source artifact")
    digest = __import__("hashlib").sha256(artifact.read_bytes()).hexdigest()
    profile_path = tmp_path / "pinned-source.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC:\n    title: Guide\n    version: '1'\n"
        "    url: https://example.org/guide\n    artifact_name: guide.zip\n"
        "    artifact_sha256: " + digest + "\nrules: []\n",
        encoding="utf-8",
    )
    profile = load_profile(profile_path)
    assert verify_profile_source_artifact(profile, "SRC", artifact).status == "matched"

    artifact.write_bytes(b"modified artifact")
    result = verify_profile_source_artifact(profile, "SRC", artifact)
    assert result.status == "mismatch"
    assert result.actual_sha256 != result.expected_sha256


def test_profile_source_artifact_without_fingerprint_is_not_a_match(tmp_path: Path) -> None:
    from open_ectd_validator.profiles import verify_profile_source_artifact

    artifact = tmp_path / "guide.zip"
    artifact.write_bytes(b"source")
    profile_path = tmp_path / "unpinned-source.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC: {title: Guide, version: '1', url: 'https://example.org/guide'}\n"
        "rules: []\n",
        encoding="utf-8",
    )
    result = verify_profile_source_artifact(load_profile(profile_path), "SRC", artifact)
    assert result.status == "fingerprint_not_configured"
    assert result.actual_sha256 is not None
    assert result.expected_sha256 is None


def test_profile_source_artifact_rejects_symlink(tmp_path: Path) -> None:
    from open_ectd_validator.profiles import verify_profile_source_artifact

    target = tmp_path / "target.zip"
    target.write_bytes(b"source")
    link = tmp_path / "link.zip"
    link.symlink_to(target)
    profile_path = tmp_path / "source.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC: {title: Guide, version: '1', url: 'https://example.org/guide'}\n"
        "rules: []\n",
        encoding="utf-8",
    )
    result = verify_profile_source_artifact(load_profile(profile_path), "SRC", link)
    assert result.status == "unsafe_path"
    assert result.actual_sha256 is None


def test_profile_source_artifact_reports_missing_file_and_unknown_source(tmp_path: Path) -> None:
    from open_ectd_validator.profiles import verify_profile_source_artifact

    profile_path = tmp_path / "source.yaml"
    profile_path.write_text(
        "profile_id: TEST\nname: Test\nauthority: Test\nectd_version: '4.0'\n"
        "module_1_version: '1'\ndescription: Test\n"
        "sources:\n  SRC: {title: Guide, version: '1', url: 'https://example.org/guide'}\n"
        "rules: []\n",
        encoding="utf-8",
    )
    profile = load_profile(profile_path)
    assert verify_profile_source_artifact(profile, "SRC", tmp_path / "missing.zip").status == "missing_file"
    with pytest.raises(KeyError, match="Unknown profile source"):
        verify_profile_source_artifact(profile, "UNKNOWN", tmp_path / "missing.zip")
