import pytest
from pydantic import ValidationError

from fast_app import Schema
from fast_app.core.pydantic_types import IntFromStrField, ShortStr


class Plan(Schema):
    plan: ShortStr
    quota: IntFromStrField


@pytest.mark.parametrize("quota", [1000, 1000.0, "1 000", "1\u00a0000"])
def test_plan_trims_the_name_and_accepts_whole_units(quota: object) -> None:
    data = Plan.model_validate({"plan": "  " + "a" * 255 + "  ", "quota": quota})
    assert data.plan == "a" * 255
    assert data.quota == 1000
    assert type(data.quota) is int


@pytest.mark.parametrize("value", [True, False, 1.5, "1.5", " "])
def test_invalid_quota_reports_the_field(value: object) -> None:
    with pytest.raises(ValidationError) as exc:
        Plan.model_validate({"plan": "basic", "quota": value})
    assert [error["loc"] for error in exc.value.errors()] == [("quota",)]


@pytest.mark.parametrize("name", ["    ", "a" * 256])
def test_plan_name_must_fit_after_trimming(name: str) -> None:
    with pytest.raises(ValidationError) as exc:
        Plan.model_validate({"plan": name, "quota": 0})
    assert [error["loc"] for error in exc.value.errors()] == [("plan",)]
