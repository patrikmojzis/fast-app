from unittest.mock import Mock

import pytest
from pydantic import BaseModel, Field
from quart import Quart, g

from fast_app.core import api
from fast_app.exceptions.http_exceptions import UnprocessableEntityException


@pytest.mark.asyncio
async def test_empty_query_skips_field_collection_but_still_validates(monkeypatch: pytest.MonkeyPatch) -> None:
    class Filters(BaseModel):
        labels: list[str] = Field(default_factory=list, alias="tag")

    class Required(BaseModel):
        code: int

    specs = Mock(wraps=api._get_query_field_specs)
    monkeypatch.setattr(api, "_get_query_field_specs", specs)
    app = Quart(__name__)
    async with app.test_request_context("/"):
        assert (await api.validate_query(Filters)).labels == []
        assert g.validated_query == {"labels": []}
        with pytest.raises(UnprocessableEntityException):
            await api.validate_query(Required)
        specs.assert_not_called()

    async with app.test_request_context("/?tag[]=blue"):
        assert (await api.validate_query(Filters)).labels == ["blue"]
        specs.assert_called_once_with(Filters)
