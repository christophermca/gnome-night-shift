"""1.x units (`nocturne-shift -w`/`-c`) are moved to the 2.x commands."""

import shlex
from importlib.metadata import entry_points
from pathlib import Path
from unittest.mock import patch

import pytest

import gnome_night_shift.services
from gnome_night_shift.services import NightShiftServices
from gnome_night_shift.services.src.migrate import (
    _command,
    has_old_units,
    legacy,
    migrate_units,
    old_schema,
)

UNIT_DIR = (
    Path(gnome_night_shift.services.__file__).parent / "systemd" / "user"
)
VENV_BIN = "/home/me/.local/share/pipx/venvs/gnome-night-shift/bin"

# What 1.x setup wrote: its own units, with the venv's nocturne-shift and,
# when setup was given one, the schema folder after the flag
OLD_FETCH = f"ExecStart={VENV_BIN}/nocturne-shift -w{{schema}}\n"
OLD_CHECK = f"ExecStart={VENV_BIN}/nocturne-shift -c{{schema}}\n"


def _write_old_units(units: Path, schema: str = "") -> None:
    units.mkdir(parents=True, exist_ok=True)
    suffix = f" {shlex.quote(schema)}" if schema else ""
    for name, line in (
        ("get-sunrise-sunset.service", OLD_FETCH),
        ("night-shift.service", OLD_CHECK),
    ):
        (units / name).write_text(
            "[Service]\nType=oneshot\n" + line.format(schema=suffix)
        )
    for name in ("get-sunrise-sunset.timer", "night-shift.timer"):
        (units / name).write_text("[Timer]\nOnCalendar=daily\n")


def _exec_start(unit: Path) -> list[str]:
    for line in unit.read_text().splitlines():
        if line.startswith("ExecStart="):
            return shlex.split(line.removeprefix("ExecStart="))
    raise AssertionError(f"{unit.name} has no ExecStart=")


@pytest.fixture(autouse=True)
def mock_systemd():
    """Nothing here may talk to the real session bus."""
    with patch("gnome_night_shift.services.main.SystemdManager") as manager:
        yield manager.return_value


@pytest.fixture
def units(tmp_path):
    return tmp_path / "gnome-night-shift" / "units"


@pytest.fixture
def services(tmp_path):
    return NightShiftServices(UNIT_DIR, tmp_path / "systemd" / "user")


# --- finding 1.x units ----------------------------------------------------------


def test_old_units_are_found(units):
    _write_old_units(units)

    assert has_old_units(units)
    assert old_schema(units) is None


def test_old_schema_is_read_back_unescaped(units):
    # 1.x doubled % and $ so systemd wouldn't expand them
    _write_old_units(units, "/home/me/100%%/$$x/schemas")

    assert old_schema(units) == "/home/me/100%/$x/schemas"


def test_2x_units_are_not_old(units, services):
    services._create_units(None, units)

    assert not has_old_units(units)


# --- rewriting them ---------------------------------------------------------------


@pytest.mark.parametrize("schema", [None, "/home/me/my/ schemas"])
def test_old_units_are_rewritten_for_2x(units, services, mock_systemd, schema):
    _write_old_units(units, schema or "")

    assert migrate_units(units, services) is True

    fetch = _exec_start(units / "get-sunrise-sunset.service")
    check = _exec_start(units / "night-shift.service")
    assert Path(fetch[0]).name == "gnome-night-shift"
    assert Path(check[0]).name == "gnome-night-shift"
    rest = ["--schema", schema] if schema else []
    assert fetch[1:] == ["fetch", *rest]
    assert check[1:] == ["check", *rest]
    assert not has_old_units(units)
    mock_systemd.reload.assert_called()  # the next run uses the new units


def test_migrate_units_makes_its_own_services(units, services):
    # What legacy() does: no services passed in, so migrate_units makes one.
    # It's swapped for the fixture's, so no links land in the real ~/.local
    _write_old_units(units)

    with patch(
        "gnome_night_shift.services.NightShiftServices", return_value=services
    ) as make_services:
        result = migrate_units(units)

    assert result is True
    make_services.assert_called_once_with()
    assert not has_old_units(units)


def test_the_timers_are_linked_from_systemds_folder(units, services):
    _write_old_units(units)

    migrate_units(units, services)

    link = Path(services.target_dir) / "night-shift.service"
    assert link.is_symlink()
    assert link.resolve() == (units / "night-shift.service").resolve()


def test_rewriting_twice_does_nothing_the_second_time(
    units, services, mock_systemd
):
    _write_old_units(units)
    migrate_units(units, services)
    mock_systemd.reload.reset_mock()

    assert migrate_units(units, services) is False
    mock_systemd.reload.assert_not_called()


def test_nothing_happens_without_units(units, services, mock_systemd):
    assert migrate_units(units, services) is False
    mock_systemd.reload.assert_not_called()


# --- the hand-off from nocturne-shift ---------------------------------------------


@pytest.mark.parametrize(
    "argv, command",
    [
        (["-w"], ["fetch"]),
        (["-w", "/s"], ["fetch", "--schema", "/s"]),
        (["-c"], ["check"]),
        (["-c", "/s"], ["check", "--schema", "/s"]),
    ],
)
def test_old_flags_become_2x_commands(argv, command):
    assert _command(argv) == command


def test_legacy_updates_the_units_then_runs_the_command():
    calls = []
    with (
        patch(
            "gnome_night_shift.services.src.migrate.migrate_units",
            side_effect=lambda: calls.append("migrate"),
        ),
        patch(
            "gnome_night_shift.core.cli.main",
            side_effect=lambda argv: calls.append(argv) or 0,
        ),
    ):
        assert legacy(["-c", "/s"]) == 0

    assert calls == ["migrate", ["check", "--schema", "/s"]]


def test_legacy_still_runs_when_the_update_fails(caplog):
    with (
        patch(
            "gnome_night_shift.services.src.migrate.migrate_units",
            side_effect=PermissionError("read-only"),
        ),
        patch("gnome_night_shift.core.cli.main", return_value=0) as main,
    ):
        assert legacy(["-w"]) == 0

    main.assert_called_once_with(["fetch"])
    assert "could not update the Night Shift timers" in caplog.text


def test_nocturne_shift_can_find_the_handler():
    # The entry point nocturne-shift looks up for the old units' runs
    handlers = entry_points(group="nocturne_shift.legacy")
    assert [h.load() for h in handlers] == [legacy]
