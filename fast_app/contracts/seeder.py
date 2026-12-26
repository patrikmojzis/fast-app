"""Seeder contract for app-local database seeders."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable
from typing import Any
# from fast_app.app_provider import boot


class Seeder(ABC):
    def boot(self) -> Awaitable[None] | None:
        """Optional sync or async setup before running the seeder."""
        import fast_app.boot
        return None

    @abstractmethod
    async def seed(self) -> Any:
        """Run the seeder asynchronously."""
        raise NotImplementedError


