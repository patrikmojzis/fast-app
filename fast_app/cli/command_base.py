"""Base command for built-in FastApp CLI operations (synchronous)."""

import argparse
import importlib
import sys
from abc import ABC, abstractmethod
from collections.abc import Awaitable
from pathlib import Path


def _ensure_project_path_on_syspath(project_path: Path) -> None:
    project_str = str(project_path)
    if project_str not in sys.path:
        sys.path.insert(0, project_str)
        importlib.invalidate_caches()


async def _await_result(result: Awaitable[object]) -> None:
    await result


class CommandBase(ABC):
    """Base class for all built-in CLI commands (sync)."""

    exit_on_error = False

    def _fail(self, message: str) -> None:
        print(f"❌ {message}")
        if self.exit_on_error:
            raise SystemExit(1)

    @property
    @abstractmethod
    def name(self) -> str:
        """Command name."""
        pass

    @property
    @abstractmethod
    def help(self) -> str:
        """Command help text."""
        pass

    def configure_parser(self, parser: argparse.ArgumentParser) -> None:
        """Configure command-specific arguments. Override if needed."""
        pass

    @abstractmethod
    def execute(self, args: argparse.Namespace) -> None:
        """Execute the command."""
        pass

