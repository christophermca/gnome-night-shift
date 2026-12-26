"""`gnome-night-shift services ...`: set up and control the systemd timers.

core/cli.py parses the command line and calls run() for `services`.
"""

import sys

from gnome_night_shift.core.data_store.main import (
    extension_schema_dir,
    EXTENSION_SCHEMA_ID,
    NO_SYSTEM_SCHEMAS,
    _gsettings,
)


def night_shift_schema(schema_dir: str):
    """The Night Shift extension's schema compiled in `schema_dir`, or None.

    Looked up by its ID, the way nocturne-shift (0.7.3+) finds it, so a
    folder of some other app's schemas is never mistaken for it.
    """

    try:
        source = _gsettings(schema_dir, "list-schemas", env=NO_SYSTEM_SCHEMAS)
    except LookupError:
        return None  # not a folder, or no gschemas.compiled in it
    if source.returncode != 0:
        return None
    if EXTENSION_SCHEMA_ID in source.stdout.split():
        return EXTENSION_SCHEMA_ID
    return None


def check_schema_path(schema_dir) -> None:
    """Raise ValueError unless `schema_dir` holds the extension's schema.

    Without it the timers would run but couldn't save anything, and only
    log "settings unavailable" every minute. Say so now instead.
    """
    if night_shift_schema(schema_dir) is None:
        raise ValueError(
            f"{schema_dir} doesn't contain the Night Shift extension's "
            f"compiled schema ({EXTENSION_SCHEMA_ID})"
        )


def check_extension_installed() -> None:
    """Raise ValueError unless the extension's compiled schema is there.

    Without it the timers still run, every minute, but have nowhere to read
    or save their settings, so they do nothing. Say so now instead.
    """
    schemas = extension_schema_dir()  # looked up now: it depends on $HOME
    if night_shift_schema(schemas) is None:
        raise ValueError(
            "the Night Shift extension isn't installed "
            f"(no compiled schema in {schemas}). "
            "Install it from extensions.gnome.org first, then run setup again."
        )


def forget_last_fetch() -> None:
    """Clear `timestamp`, so the extension shows its setup reminder again.

    gsettings has saved the value by the time DataStore.set() returns, so
    nothing needs syncing.
    """
    from gnome_night_shift.core.data_store.main import DataStore

    store = DataStore(str(extension_schema_dir()))
    if not store.available:
        return
    store.set("timestamp", "")


def run(args):
    from . import NightShiftServices

    services = NightShiftServices()
    if args.subcommand == "setup":
        try:
            if args.schema is None:
                check_extension_installed()
            else:
                check_schema_path(args.schema)
            return services.setup(args.schema, args.build_only)
        except ValueError as e:
            sys.exit(f"gnome-night-shift setup: {e}")

    elif args.subcommand == "start":
        return services.start()

    elif args.subcommand == "stop":
        return services.stop()

    elif args.subcommand == "run-once":
        return services.run_once()

    elif args.subcommand == "teardown":
        result = services.destroy()
        forget_last_fetch()
        return result
