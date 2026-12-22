import argparse
import sys
import importlib.metadata
from pathlib import Path
from .helpers import _add_service_actions, setup_arguments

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

    services_parser = setup_arguments(subparsers)

    args = parser.parse_args(argv)

    if args.command == "services":
        if args.subcommand is None:
            services_parser.print_help()
            return 2
        from gnome_night_shift.services.cli import run

        run(args)
        return 0
    if args.command == "fetch":
        print("fetch is coming soon")
        return 0

    parser.print_help()
    return 2
