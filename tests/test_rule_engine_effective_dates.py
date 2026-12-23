from datetime import date
from pathlib import Path

import pytest

from open_ectd_validator.rule_engine import execute_profile
from open_ectd_validator.profiles import load_profile


PROFILE = (
    Path(__file__).resolve().parents[1]
    / "profiles"
    / "fda_ectd_4_0.yaml"
)


def _execute(as_of_date):
    profile = load_profile(PROFILE)
    calls = []
    result = execute_profile(
        profile,
        Path.cwd(),
        handlers={
            "US-eCTD4-560": lambda context: calls.append("560") or [],
            "US-eCTD4-561": lambda context: calls.append("561") or [],
            "US-eCTD4-563": lambda context: calls.append("563") or [],
        },
        options={"as_of_date": as_of_date},
    )
    executions = {item.rule_id: item for item in result.executions}
    return calls, executions


@pytest.mark.parametrize("rule_id", ["US-eCTD4-560", "US-eCTD4-561", "US-eCTD4-563"])
def test_future_fda_activity_rule_is_not_executed_before_effective_date(rule_id):
    calls, executions = _execute("2027-01-15")

    assert rule_id not in calls
    assert executions[rule_id].status == "skipped_not_yet_effective"
    assert "2027-01-16" in executions[rule_id].detail


@pytest.mark.parametrize("as_of_date", ["2027-01-16", date(2027, 1, 17)])
@pytest.mark.parametrize("rule_id", ["US-eCTD4-560", "US-eCTD4-561", "US-eCTD4-563"])
def test_fda_activity_rule_becomes_eligible_on_and_after_effective_date(
    rule_id, as_of_date
):
    calls, executions = _execute(as_of_date)

    assert rule_id.split("-")[-1] in calls
    assert executions[rule_id].status == "executed"


def test_invalid_effective_date_override_is_rejected():
    with pytest.raises(ValueError, match="ISO date"):
        _execute("16-01-2027")
