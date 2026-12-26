import pytest
from pydantic import BaseModel
from quart import Quart

from fast_app.core.api import get_query


class Labels(BaseModel):
    title: str
    tags: list[str]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("title[]=&title[]=second", ""),
        ("title[]=first&title[]=second", "first"),
        ("title[]=fallback&title=plain", "plain"),
    ],
)
async def test_bracket_scalar_uses_the_first_value_without_affecting_lists(
    query: str, expected: str,
) -> None:
    app = Quart(__name__)
    async with app.test_request_context(f"/?{query}&tags[]=one&tags[]=two"):
        assert get_query(Labels) == {"title": expected, "tags": ["one", "two"]}
