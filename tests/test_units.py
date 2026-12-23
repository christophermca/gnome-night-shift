"""The plugin's systemd units must call the core CLI with flags it accepts."""

import shlex
from pathlib import Path

from importlib.metadata import distribution
import pytest


import gnome_night_shift.services
from gnome_night_shift.services import Services

UNIT_DIR = (
    Path(gnome_night_shift.services.__file__).parent / "systemd" / "user"
)
SERVICE_UNITS = sorted(UNIT_DIR.glob("*.service"))
TIMES = ("06:52", "18:51")


def _exec_start(unit):
    lines = [
        line.removeprefix("ExecStart=")
        for line in unit.read_text().splitlines()
        if line.startswith("ExecStart=")
    ]
    assert len(lines) == 1, f"{unit.name}: expected exactly one ExecStart line"
    return shlex.split(lines[0])


def test_service_units_are_found():
    # Guards the parametrized tests below: an empty glob would make them
    # collect zero cases and pass without checking anything.
    assert SERVICE_UNITS, f"no *.service files in {UNIT_DIR}"


@pytest.mark.parametrize("unit", SERVICE_UNITS, ids=lambda p: p.name)
def test_unit_execstart_is_a_valid_command(
    unit, argv, mock_fetcher, mock_check, capsys
):
    program, *args = _exec_start(unit)
    scripts = {
        ep.name
        for ep in distribution("gnome-night-shift").entry_points
        if ep.group == "console_scripts"
    }
    argv(*args)

    try:
        gnome_night_shift.core.cli.main()
    except SystemExit as exc:  # argparse exits 2 on an unknown flag
        pytest.fail(
            f"{unit.name}: gnome-night-shift rejected {args}: "
            f"{capsys.readouterr().err.strip()} (exit {exc.code})"
        )

    assert Path(program).name in scripts
    assert (
        "usage:" not in capsys.readouterr().out
    ), f"{unit.name}: {args} only printed help, so the unit does nothing"


@pytest.mark.parametrize("unit", SERVICE_UNITS, ids=lambda p: p.name)
def test_setup_with_schema_keeps_what_each_unit_does(
    unit, tmp_path, argv, mock_fetcher, mock_check
):
    mock_fetcher.return_value.sunrise, mock_fetcher.return_value.sunset = TIMES

    def runs_check(text):
        exec_start = next(
            l for l in text.splitlines() if l.startswith("ExecStart=")
        )
        argv(*shlex.split(exec_start.split("=", 1)[1])[1:])
        mock_check.reset_mock()
        gnome_night_shift.core.cli.main()
        return mock_check.called

    Services(UNIT_DIR, tmp_path)._make_copy_of_unit(
        [unit], "/x/schemas", tmp_path
    )

    assert runs_check((tmp_path / unit.name).read_text()) == runs_check(
        unit.read_text()
    )
