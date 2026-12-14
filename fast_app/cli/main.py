#!/usr/bin/env python3
"""FastApp CLI - Laravel-inspired Python framework."""

import argparse
from pathlib import Path

from .command_base import _ensure_project_path_on_syspath
from .exec_command import ExecCommand
from .indexes_command import IndexesCommand
from .init_command import InitCommand
from .make_command import MakeCommand
from .migrate_command import MigrateCommand
from .mongo_command import MongoCommand
from .publish_command import PublishCommand
from .seed_command import SeedCommand
from .serve_command import ServeCommand
from .version_command import VersionCommand
from .work_command import WorkCommand


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="FastApp CLI - Modular Python framework for building backend apps",
        prog="fast-app"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Auto-register commands
    commands = [
        InitCommand(),
        MakeCommand(), 
        PublishCommand(),
        WorkCommand(),
        ServeCommand(),
        SeedCommand(),
        MigrateCommand(),
        MongoCommand(),
        IndexesCommand(),
        VersionCommand(),
    ]
    
    command_map = {}
    for command in commands:
        cmd_parser = subparsers.add_parser(command.name, help=command.help)
        command.configure_parser(cmd_parser)
        command_map[command.name] = command

    # exec subcommand for app-local commands
    exec_cmd = ExecCommand()
    exec_parser = subparsers.add_parser(exec_cmd.name, help=exec_cmd.help)
    exec_cmd.configure_parser(exec_parser)
    command_map[exec_cmd.name] = exec_cmd
    
    args = parser.parse_args()
    
    if args.command in command_map:
        # These commands load app.app_config before boot adds the project root.
        if args.command in {"indexes", "mongo", "work"}:
            _ensure_project_path_on_syspath(Path.cwd())
        command = command_map[args.command]
        command.exit_on_error = True
        command.execute(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
