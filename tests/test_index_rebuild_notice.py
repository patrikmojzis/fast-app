import argparse
from unittest.mock import AsyncMock

import pytest

from fast_app.cli.indexes_command import IndexesCommand
from tests.test_indexes_command import _make_plan


@pytest.mark.asyncio
@pytest.mark.parametrize("rebuild", [True, False])
async def test_sync_preview_distinguishes_rebuilds_from_missing_indexes(
    rebuild: bool, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan = _make_plan(True)
    collection = plan.collections[0]
    if rebuild:
        index = collection.missing.pop()
        collection.changed.append((index, {"name": index.name, "unique": True}))
    command = IndexesCommand()
    monkeypatch.setattr(command, "_load_plan", AsyncMock(return_value=plan))
    args = argparse.Namespace(path=None, dry_run=True, drop_stale=False, verbose=False)

    with pytest.raises(SystemExit) as result:
        await command._sync(args)

    output = capsys.readouterr()
    assert result.value.code == 3
    assert "order_business" in output.out
    assert ("dropped before" in output.err) is rebuild
