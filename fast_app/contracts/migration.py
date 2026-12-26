"""Migration contract for app-local database/file migrations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable
from typing import Any
# from fast_app.app_provider import boot


class Migration(ABC):
    def boot(self) -> Awaitable[None] | None:
        """Optional sync or async setup before running the migration."""
        import fast_app.boot
        return None

    @abstractmethod
    def migrate(self) -> Any:
        """Run the migration asynchronously."""
        raise NotImplementedError


