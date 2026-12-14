import pytest
from fast_validation import ValidationRuleException

from fast_app.core.validation_rules.unique_validator_rule import UniqueValidatorRule


class Article:
    @classmethod
    async def exists(cls, query: dict[str, object]) -> bool:
        slugs = {"first", "second"}
        rule = query["slug"]
        if isinstance(rule, dict):
            slugs.discard(rule["$ne"])
            if "$eq" in rule:
                return rule["$eq"] in slugs
            return bool(slugs)
        return rule in slugs


@pytest.mark.asyncio
async def test_unique_validates_the_current_id_key() -> None:
    rule = UniqueValidatorRule(
        model=Article, current_id_key="slug", current_id_resolver=lambda: "first"
    )

    await rule.validate(value="first", data={}, loc=("slug",))
    await rule.validate(value="new", data={}, loc=("slug",))
    with pytest.raises(ValidationRuleException, match="must be unique"):
        await rule.validate(value="second", data={}, loc=("slug",))
