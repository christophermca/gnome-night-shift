def setup_services_cli(subparsers):
    services_parser = subparsers.add_parser(
        "services",
        prog="gnome-night-shift services",
        help="Handle gnome-night-shift services",
    )

    _add_service_actions(
        services_parser.add_subparsers(
            dest="subcommand",
            prog="gnome-night-shift services",
        )
    )

    return services_parser


def setup_check_cli(subparsers):
    check_parser = subparsers.add_parser(
        "check",
        prog="gnome-night-shift check",
        help="Checks the current time with sunrise/sunset times",
    )

    check_parser.add_argument(
        "--schema",
        metavar="SCHEMA_DIR",
        help="folder with the compiled schema (default: the extension's)",
    )

    check_parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="prints more information",
    )

    return check_parser


def setup_fetcher_cli(subparsers):
    fetch_parser = subparsers.add_parser(
        "fetch",
        prog="gnome-night-shift fetch",
        help="Get sunrise/sunset times for location in schema",
    )

    fetch_parser.add_argument(
        "--force",
        action="store_true",
    )

    fetch_parser.add_argument(
        "--schema",
        metavar="SCHEMA_DIR",
        help="folder with the compiled schema (default: the extension's)",
    )

    fetch_parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="prints more information",
    )

    return fetch_parser


# The 1.x commands, before they moved under `services`. Still accepted so
# existing instructions (the extension's setup notice, the install script)
# keep working, but left out of --help.
LEGACY_SERVICE_ACTIONS = ("setup", "start", "stop", "run-once", "teardown")


def setup_legacy_aliases(subparsers):
    """`gnome-night-shift setup|start|stop|run-once|teardown`, hidden."""
    _add_service_actions(subparsers, hidden=True)


def _add_service_actions(action_parser, hidden=False):
    """setup/start/stop/run-once/teardown, under `services` or, hidden, at
    the top level. argparse only lists a subcommand in --help when it's
    given help=, so the hidden ones get none."""

    def add(name, help_text):
        if hidden:
            return action_parser.add_parser(name)
        return action_parser.add_parser(name, help=help_text)

    add("stop", "Stops night-shift services")
    add("start", "Starts night-shift services")
    add(
        "run-once",
        "Runs the services now: fetch the times, then check day or night",
    )

    build_action_parser = add("setup", "Builds night-shift services")

    build_action_parser.add_argument(
        "--build-only",
        action="store_true",
        help="Only build service units",
    )

    build_action_parser.add_argument(
        "schema",
        type=str,
        action="store",
        nargs="?",
        help="Path to GObject schema",
    )

    add("teardown", "Removes linked systemd units")
