"""Base command for built-in FastApp CLI operations (synchronous)."""

import argparse
import importlib
import importlib.util
import sys
from abc import ABC, abstractmethod
from pathlib import Path
from types import ModuleType


def _ensure_project_path_on_syspath(project_path: Path) -> None:
    project_str = str(project_path)
    if project_str not in sys.path:
        sys.path.insert(0, project_str)
        importlib.invalidate_caches()


class CommandBase(ABC):
    """Base class for all built-in CLI commands (sync)."""

    exit_on_error = False

    def _load_module(self, path: Path) -> ModuleType | None:
        spec = importlib.util.spec_from_file_location(path.stem, path)
        if spec is None or spec.loader is None:
            return None

        module = importlib.util.module_from_spec(spec)
        previous = sys.modules.get(spec.name)
        sys.modules[spec.name] = module
        try:
            spec.loader.exec_module(module)
        finally:
            if previous is None:
                sys.modules.pop(spec.name, None)
            else:
                sys.modules[spec.name] = previous
        return module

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

