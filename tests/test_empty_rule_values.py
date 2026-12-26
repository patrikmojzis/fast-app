import pytest
from fast_validation import ValidationRuleException

from fast_app import Model
from fast_app.core.validation_rules.exists_validator_rule import ExistsValidatorRule
from fast_app.core.validation_rules.unique_validator_rule import UniqueValidatorRule


@pytest.mark.asyncio
@pytest.mark.parametrize("rule_type", [ExistsValidatorRule, UniqueValidatorRule])
@pytest.mark.parametrize("empty", [None, "", []])
async def test_empty_values_do_not_need_model_discovery(
    rule_type: type[ExistsValidatorRule] | type[UniqueValidatorRule], empty: object
) -> None:
    rule = rule_type(allow_null=True, each=True)
    await rule.validate(value=empty, data={}, loc=())

    with pytest.raises(ValueError, match="unable to resolve model"):
        await rule.validate(value=["missing"], data={}, loc=())

    required = rule_type(model=Model)
    with pytest.raises(ValidationRuleException, match="required"):
        await required.validate(value=None, data={}, loc=("ref_id",))
