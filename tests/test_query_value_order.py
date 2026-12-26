import pytest
from quart import Quart

from fast_app.utils.api_utils import collect_list_values


@pytest.mark.asyncio
async def test_list_values_preserve_plain_items_and_trim_only_csv_entries() -> None:
    app = Quart(__name__)
    async with app.test_request_context("/?tag[]=x,y&tag=+a+&tag=+b+,,c,+&tag=&tag[]=x"):
        assert collect_list_values("tag") == [" a ", "b", "c", "", "x", "y", "x"]
        assert collect_list_values("missing") == []
