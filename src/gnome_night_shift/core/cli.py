import argparse
import sys
import importlib.metadata
from pathlib import Path
from .commands_cli import (
    setup_services_cli,
    setup_fetcher_cli,
    setup_check_cli,
)
from .data_store import DataStore, extension_schema_dir

store_path: str = extension_schema_dir()

try:
    __version__ = importlib.metadata.version("gnome-night-shift")
except importlib.metadata.PackageNotFoundError:
    __version__ = "unknown"


def main(argv=None):
    """The `gnome-night-shift` command: setup/start/stop/run-once/teardown.

    gnome-night-shift needs a command of its own so `pipx install
    gnome-night-shift` links one onto PATH (pipx only links the commands of
    the package it installs, not those of its dependencies). It runs the same
    code as `nocturne-shift services ...`.
    """
    parser = argparse.ArgumentParser(
        prog="gnome-night-shift",
        description="Set up the systemd timers that run nocturne-shift",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command")

    check_parser = setup_check_cli(subparsers)
    fetcher_parser = setup_fetcher_cli(subparsers)
    services_parser = setup_services_cli(subparsers)

    args = parser.parse_args(argv)

    if args.command == "services":
        if args.subcommand is None:
            services_parser.print_help()
            return 2
        from gnome_night_shift.services.cli import run as services_handler

        services_handler(args)
        return 0

    if args.command == "fetch":
        from ..core.bin.fetch import fetch as fetcher

        store = DataStore(args.schema or store_path)
        fetcher(store, verbose=args.verbose)
        return 0

    if args.command == "check":
        from ..core.bin.check import check

        store = DataStore(args.schema or store_path)
        check(store, verbose=args.verbose)
        return 0

    parser.print_help()
    return 2
