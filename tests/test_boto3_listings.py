import sys
from threading import get_ident
from types import SimpleNamespace
from typing import Any, Iterator

import pytest

from fast_app.integrations.storage_drivers.boto3_driver import Boto3Driver


@pytest.fixture
def disk(monkeypatch: pytest.MonkeyPatch) -> Boto3Driver:
    main_thread = get_ident()

    def pages(
        *, Bucket: str, Prefix: str, Delimiter: str = ""
    ) -> Iterator[dict[str, Any]]:
        assert Bucket == "test"
        assert Prefix == "a/b/"
        if Delimiter == "/":
            yield {
                "Contents": [{"Key": "a/b/z"}],
                "CommonPrefixes": [{"Prefix": "a/b/d/"}],
            }
            yield {
                "Contents": [{"Key": "a/b/c"}],
                "CommonPrefixes": [{"Prefix": "a/b/e/"}],
            }
        else:
            yield {"Contents": [{"Key": "a/b/"}, {"Key": "a/b/d/one"}]}
            yield {"Contents": [{"Key": "a/b/d/sub/two"}, {"Key": "a/b/e/"}]}

    def paginate(**kwargs: Any) -> Iterator[dict[str, Any]]:
        assert get_ident() != main_thread
        yield from pages(**kwargs)

    client = SimpleNamespace(
        list_objects_v2=lambda **kwargs: next(pages(**kwargs)),
        get_paginator=lambda name: SimpleNamespace(paginate=paginate),
    )
    monkeypatch.setitem(
        sys.modules, "boto3", SimpleNamespace(client=lambda *args, **kwargs: client)
    )
    monkeypatch.setitem(
        sys.modules, "botocore.exceptions", SimpleNamespace(ClientError=KeyError)
    )
    return Boto3Driver({"bucket": "test"})


@pytest.mark.asyncio
async def test_files_include_later_pages(disk: Boto3Driver) -> None:
    assert await disk.files("a/b") == ["a/b/c", "a/b/z"]


@pytest.mark.asyncio
async def test_recursive_files_skip_directory_markers(disk: Boto3Driver) -> None:
    assert await disk.files("/a/b/", recursive=True) == ["a/b/d/one", "a/b/d/sub/two"]


@pytest.mark.asyncio
async def test_directories_include_later_pages(
    disk: Boto3Driver,
) -> None:
    assert await disk.directories("/a/b") == ["a/b/d", "a/b/e"]


@pytest.mark.asyncio
async def test_recursive_directories_exclude_ancestors(disk: Boto3Driver) -> None:
    assert await disk.directories("a/b/", recursive=True) == [
        "a/b/d",
        "a/b/d/sub",
        "a/b/e",
    ]
