from datetime import date

import pytest
from openpyxl import Workbook

from open_ectd_validator.v4.jp_cv_package import (
    JapanCVPackage,
    JapanOIDRegistration,
    _oid_registrations,
    _parse_oid_availability,
    select_pmda_oid_for_application,
)


def _registration(version, oid, kind, start=None, end=None, raw=""):
    return JapanOIDRegistration(
        code_set_name="ICH Context of Use",
        version=version,
        oid=oid,
        availability_text=raw,
        availability_kind=kind,
        available_from=start,
        available_until=end,
    )


def _package(registrations):
    return JapanCVPackage(
        package_version="1.6.0.5",
        cv_version="2026-12",
        oid_release="2026-12-18",
        package_sha256="package",
        cv_workbook_sha256="cv",
        oid_workbook_sha256="oid",
        code_sets=(),
        registry=None,
        oid_crosswalk_verified=True,
        context_keyword_matrix={},
        oid_registrations=tuple(registrations),
    )


def test_parse_pmda_oid_availability_supports_unrestricted_bounded_and_open_ranges():
    assert _parse_oid_availability("-") == ("unrestricted", None, None)
    assert _parse_oid_availability("申請日が2022年4月1日～2026年3月31日の間") == (
        "bounded", date(2022, 4, 1), date(2026, 3, 31)
    )
    assert _parse_oid_availability("申請日が2022年4月1日以降") == (
        "from", date(2022, 4, 1), None
    )
    assert _parse_oid_availability("") == ("unknown", None, None)


def test_select_pmda_oid_uses_application_date_and_highest_eligible_version():
    package = _package([
        _registration("1", "1.2.3.1", "unrestricted"),
        _registration("2", "1.2.3.2", "unrestricted"),
        _registration("3", "1.2.3.3", "bounded", date(2022, 4, 1), date(2023, 1, 27)),
        _registration("4", "1.2.3.4", "bounded", date(2022, 4, 1), date(2026, 3, 31)),
        _registration("5", "1.2.3.5", "from", date(2022, 4, 1)),
    ])

    before_transition = select_pmda_oid_for_application(
        package, "ICH Context of Use", "2021-12-31"
    )
    assert before_transition.status == "selected"
    assert before_transition.registration.version == "2"
    assert before_transition.oid == "1.2.3.2"

    after_transition = select_pmda_oid_for_application(
        package, "ICH Context of Use", date(2026, 4, 1)
    )
    assert after_transition.status == "selected"
    assert after_transition.registration.version == "5"
    assert after_transition.oid == "1.2.3.5"


def test_unknown_availability_is_not_silently_treated_as_unrestricted():
    package = _package([
        _registration("1", "1.2.3.1", "unknown", raw=""),
    ])
    result = select_pmda_oid_for_application(
        package, "ICH Context of Use", "2025-01-01"
    )
    assert result.status == "undetermined"
    assert result.registration is None


def test_invalid_application_date_is_rejected():
    package = _package([])
    with pytest.raises(ValueError, match="ISO date"):
        select_pmda_oid_for_application(package, "ICH Context of Use", "01/02/2025")


def test_oid_workbook_rows_preserve_date_scope_and_version_identity():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "JP OID Listing"
    sheet.append(["header"])
    sheet.append(["section"])
    sheet.append(["section"])
    sheet.append(["ICH Context of Use", 1, "2.16.840.1.113883.3.989.2.2.1.1.1", "-", "", ""])
    sheet.append([None, 2, "2.16.840.1.113883.3.989.2.2.1.1.2", "-", "", ""])
    sheet.append([None, 3, "2.16.840.1.113883.3.989.2.2.1.1.3", "申請日が2022年4月1日～2023年1月27日の間", "", ""])
    sheet.append([None, 4, "2.16.840.1.113883.3.989.2.2.1.1.4", "申請日が2022年4月1日～2026年3月31日の間", "", ""])
    sheet.append([None, 5, "2.16.840.1.113883.3.989.2.2.1.1.5", "申請日が2022年4月1日以降", "", ""])

    registrations = _oid_registrations(workbook)
    assert [item.version for item in registrations] == ["1", "2", "3", "4", "5"]
    assert registrations[2].available_from == date(2022, 4, 1)
    assert registrations[2].available_until == date(2023, 1, 27)
    assert registrations[4].availability_kind == "from"
    assert registrations[4].available_until is None
