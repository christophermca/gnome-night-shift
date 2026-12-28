import shlex
from pathlib import Path

from gnome_night_shift.core.logger import logr
from ..main import units_dir

OLD_PROGRAM = "nocturne-shift"
FLAGS = {"FETCH": ("-w", "--watch"), "CHECK": ("-c", "--check-now")}


def _exec_starts(units: Path):
    search_key = "ExecStart="

    for unit in sorted(units.glob("*.service")):
        try:
            text = unit.read_text(encoding="utf-8")
        except OSError:
            continue
        for line in text.splitlines():
            if line.startswith(search_key):
                yield shlex.split(line.removeprefix(search_key))


def _unescape(value: str) -> str:
    """Undo the $/% doubleing setup did when it wrote the path into a unit"""
    return value.replace("%%", "%").replace("$$", "$")


def has_old_units(units: Path) -> bool:
    return any(
        command and Path(command[0]).name == OLD_PROGRAM
        for command in _exec_starts(units)
    )


def old_schema(units: Path) -> str | None:
    for command in _exec_starts(units):
        if Path(command[0]).name != OLD_PROGRAM:
            continue
        args = command[1:]
        if len(args) >= 2 and args[0] in FLAGS["FETCH"] + FLAGS["CHECK"]:
            return _unescape(args[1])
    return None


def migrate_units(units: Path | None = None, services=None) -> bool:
    units = Path(units) if units else units_dir()
    if not units.is_dir() or not has_old_units(units):
        return False

    if services is None:
        from gnome_night_shift.services import NightShiftServices

        services = NightShiftServices()

    schema = old_schema(units)
    services._create_units(schema, units)
    services._daemon_reload()

    logr.warning(
        "updated the Night Shift timers to run gnome-night-shift "
        "instead of nocturne-shift"
    )
    return True


def _command(argv: list[str]) -> list[str]:
    name = "fetch" if argv and argv[0] in FLAGS["FETCH"] else "check"
    schema = argv[1] if len(argv) > 1 else None
    return [name, "--schema", schema] if schema else [name]


def legacy(argv: list[str]) -> int:
    try:
        migrate_units()
    except Exception:
        logr.exception("could not update the Night Shift timers")

    from gnome_night_shift.core.cli import main

    return main(_command(argv)) or 0
