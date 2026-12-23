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
        help="Checks the current time with sunrise/sunset times:w",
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


def _add_service_actions(action_parser):
    """setup/start/stop/run-once/teardown, shared by both commands."""
    stop_action_parser = action_parser.add_parser(
        "stop", help="Stops night-shift services"
    )

    start_action_parser = action_parser.add_parser(
        "start", help="Starts night-shift services"
    )

    run_once_action_parser = action_parser.add_parser(
        "run-once",
        help="Runs the services now: fetch the times, then check day or night",
    )

    build_action_parser = action_parser.add_parser(
        "setup", help="Builds night-shift services"
    )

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

    teardown_action_parser = action_parser.add_parser(
        "teardown", help="Removes linked systemd units"
    )
