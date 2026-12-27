# `Services` creates symlinks in ~/.local/share/systemd/user and asks this
# user's systemd (over the session bus) to enable and start the timers.
# Running that for real in a test would change your actual machine, so we
# split it two ways:
#   - filesystem: use a REAL temp directory, since symlinks are cheap and
#                 checking real files is more convincing than mocking `os`
#   - systemd:    MOCK SystemdManager, since it has side effects we can't
#                 undo or run in CI (tests/test_systemd_manager.py checks the
#                 D-Bus calls themselves against a fake systemd)
# Picking "real where it's cheap and safe, fake where it isn't" is the core
# judgment call in unit testing.
import os
from pathlib import Path
import pytest

from unittest.mock import patch, call
from gnome_night_shift.services import Services, NightShiftServices
from gnome_night_shift.services.systemd_manager import SystemdError

UNITS = ["a.timer", "a.service", "b.timer"]


# tmp_path` is a built-in fixture that gives each test its own
# fresh temp directory as a `pathlib.Path`. pytest creates it and cleans up
# old ones for you.
#
# `tmp_path / "systemd" / "user"` is `path.join(tmp, "systemd", "user")`.
@pytest.fixture
def dirs(tmp_path):
    source = tmp_path / "services" / "systemd" / "user"
    source.mkdir(parents=True)  # like `mkdir -p`
    for name in UNITS:
        (source / name).write_text(f"[Unit]\nDescription={name}\n")

    target = tmp_path / "target"
    return source, target


@pytest.fixture(autouse=True)
def mock_systemd():
    """Every Services in these tests gets a fake SystemdManager: nothing
    here may talk to the real session bus."""
    with patch("gnome_night_shift.services.main.SystemdManager") as manager:
        yield manager.return_value


def test_init_collects_units_and_timers(dirs):
    source, target = dirs
    services = Services(source, target)

    assert sorted(u.name for u in services.all_units) == sorted(UNITS)
    assert sorted(u.name for u in services.timers) == ["a.timer", "b.timer"]


def test_init_refuses_non_linux(dirs, monkeypatch):
    # mock using macOS
    import sys

    monkeypatch.setattr(sys, "platform", "darwin")

    with pytest.raises(SystemExit):
        Services()


def test_symlink_links_every_unit(dirs):
    source, target = dirs

    Services(source, target)._symlink()

    for name in UNITS:
        link = target / name
        assert link.is_symlink()
        assert os.readlink(link) == str(source / name)


def test_symlink_replaces_stale_symlink(dirs, tmp_path):
    source, target = dirs
    target.mkdir()
    (target / "a.timer").symlink_to(tmp_path / "old")

    Services(source, target)._symlink()

    assert os.readlink(target / "a.timer") == str(source / "a.timer")


def test_symlink_skips_regular_file(dirs, capsys):
    _, target = dirs
    target.mkdir()
    (target / "a.timer").write_text("user's own unit")

    Services(_, target)._symlink()

    assert not (target / "a.timer").is_symlink()
    assert (target / "a.timer").read_text() == "user's own unit"
    assert "skipping a.timer :: file exists" in capsys.readouterr().out


def test_setup_links_then_reloads_daemon(dirs, mock_systemd):
    _, target = dirs

    Services(_, target).setup()

    assert (target / "a.timer").is_symlink()
    # the new unit files must be loaded before anything is enabled
    assert mock_systemd.method_calls[0] == call.reload()


def test_start_services_enables_and_starts_every_timer(dirs, mock_systemd):
    source, target = dirs
    Services(source, target)._start_services()

    (timers,), _ = mock_systemd.enable.call_args
    print(timers, mock_systemd.enable.return_vaue)
    assert sorted(timers) == ["a.timer", "b.timer"]
    assert sorted(c.args[0] for c in mock_systemd.start.call_args_list) == [
        "a.timer",
        "b.timer",
    ]
    # `enable --now`: enabled (and reloaded) before started
    names = [c[0] for c in mock_systemd.method_calls]
    assert names.index("enable") < names.index("start")


def test_stop_services_disables_and_stops_every_timer(dirs, mock_systemd):
    source, target = dirs
    Services(source, target)._stop_services()

    (timers,), _ = mock_systemd.disable.call_args
    assert sorted(timers) == ["a.timer", "b.timer"]
    assert sorted(c.args[0] for c in mock_systemd.stop.call_args_list) == [
        "a.timer",
        "b.timer",
    ]


def test_stop_services_reloads_daemon(dirs, mock_systemd):
    source, target = dirs
    Services(source, target)._stop_services()

    mock_systemd.reload.assert_called()


def test_services_never_start_systemctl(dirs, mock_systemd):
    """Everything goes over D-Bus: no `systemctl` process."""
    source, target = dirs
    with patch("subprocess.run") as run, patch("subprocess.Popen") as popen:
        services = Services(source, target)
        services.setup("/x/schemas")
        services.run_once()
        services.destroy()

    run.assert_not_called()
    popen.assert_not_called()


def test_start_services_catches_systemd_failure(dirs, mock_systemd, capsys):
    source, target = dirs
    mock_systemd.enable.side_effect = SystemdError(
        "EnableUnitFiles failed: Unit file a.timer does not exist."
    )

    Services(source, target)._start_services()

    assert "Error: EnableUnitFiles failed" in capsys.readouterr().out
    mock_systemd.start.assert_not_called()


def test_run_once_runs_each_service_fetch_first(tmp_path, mock_systemd):
    source = tmp_path / "units"
    source.mkdir()
    for name in [
        "night-shift.service",
        "night-shift.timer",
        "get-sunrise-sunset.service",
        "get-sunrise-sunset.timer",
    ]:
        (source / name).write_text("[Unit]\n")

    Services(source, tmp_path / "target").run_once()

    # only the services, never the timers; the fetch is queued first
    assert mock_systemd.restart.call_args_list == [
        call("get-sunrise-sunset.service"),
        call("night-shift.service"),
    ]


def test_run_once_catches_systemd_failure(dirs, mock_systemd, capsys):
    source, target = dirs
    mock_systemd.restart.side_effect = SystemdError("RestartUnit failed: nope")

    Services(source, target).run_once()

    assert "Error: RestartUnit failed: nope" in capsys.readouterr().out


# Test method: destroy()
def test_destroy_removes_symlinks(dirs, mock_systemd):
    _, target = dirs
    services = Services(_, target)
    services._symlink()

    services.destroy()

    assert list(target.iterdir()) == []


def test_destroy_keeps_custom_user_unit_files(dirs, mock_systemd):
    source, target = dirs
    target.mkdir()
    (target / "a.timer").write_text("new custom user unit")

    Services(source, target).destroy()

    assert (target / "a.timer").read_text() == "new custom user unit"


def test_destroy_removes_dangling_symlinks(dirs, mock_systemd, tmp_path):
    source, target = dirs
    target.mkdir()
    (target / "a.timer").symlink_to(tmp_path / "gone")  # points at nothing

    Services(source, target).destroy()

    assert not (target / "a.timer").is_symlink()


def test_destroy_disables_timers(dirs, mock_systemd):
    source, target = dirs
    Services(source, target).destroy()

    (timers,), _ = mock_systemd.disable.call_args
    assert sorted(timers) == ["a.timer", "b.timer"]


def test_night_shift_services_setup_passes_schema_and_build_only(dirs):

    source, target = dirs
    services = NightShiftServices(source, target)

    with (
        patch.object(Services, "_create_units") as create_units,
        patch.object(Services, "start") as start,
    ):
        services.setup("/path/to/schemas", True)  # what cli.py passes

    create_units.assert_called_once_with("/path/to/schemas")
    start.assert_not_called()  # --build-only


def test_make_copy_appends_schema_to_exec_start(dirs, tmp_path):
    UNIT = (
        "[Service]\n"
        "Type=oneshot\n"
        "ExecStart=/bin/gnome-night-shift fetch\n"
        "Restart=no\n"
    )
    source, target = dirs
    (source / "x.service").write_text(UNIT)
    out = tmp_path / "out"
    out.mkdir()

    Services(source, target)._make_copy_of_unit(
        [source / "x.service"], "/x/schemas", out
    )

    assert (out / "x.service").read_text() == (
        "[Service]\n"
        "Type=oneshot\n"
        "ExecStart=/bin/gnome-night-shift fetch --schema /x/schemas\n"
        "Restart=no\n"
    )


@pytest.mark.parametrize("command", ["fetch", "check"])
def test_make_copy_passes_the_schema_to_each_command(dirs, tmp_path, command):
    # fetch and check both read their settings from --schema
    unit = f"[Service]\nExecStart=/bin/gnome-night-shift {command}\n"
    source, target = dirs
    (source / "x.service").write_text(unit)
    out = tmp_path / "out"
    out.mkdir()

    Services(source, target)._make_copy_of_unit(
        [source / "x.service"], "/x/schemas", out
    )

    assert (out / "x.service").read_text() == (
        f"[Service]\nExecStart=/bin/gnome-night-shift {command}"
        " --schema /x/schemas\n"
    )


def test_make_copy_swaps_in_the_real_command_path(dirs, tmp_path):
    source, target = dirs
    (source / "x.service").write_text(
        "[Service]\nExecStart=%h/.local/bin/gnome-night-shift check\n"
    )
    out = tmp_path / "out"
    out.mkdir()

    Services(source, target)._make_copy_of_unit(
        [source / "x.service"],
        "/x/schemas",
        out,
        "/opt/pipx/bin/gnome-night-shift",
    )

    assert (out / "x.service").read_text() == (
        "[Service]\nExecStart=/opt/pipx/bin/gnome-night-shift check"
        " --schema /x/schemas\n"
    )


def test_make_copy_quotes_a_path_with_spaces(dirs, tmp_path):
    source, target = dirs
    (source / "x.service").write_text(
        "[Service]\nExecStart=/bin/gnome-night-shift fetch\n"
    )
    out = tmp_path / "out"
    out.mkdir()

    Services(source, target)._make_copy_of_unit(
        [source / "x.service"],
        "/my schemas",
        out,
        "/home/a b/bin/gnome-night-shift",
    )

    assert (out / "x.service").read_text() == (
        "[Service]\nExecStart='/home/a b/bin/gnome-night-shift' fetch"
        " --schema '/my schemas'\n"
    )


def test_setup_without_schema_still_uses_the_real_path(
    dirs, mock_systemd, tmp_path
):
    source, target = dirs
    (source / "x.service").write_text(
        "[Service]\nExecStart=%h/.local/bin/gnome-night-shift check\n"
    )

    with patch(
        "gnome_night_shift.services.main.find_command",
        return_value="/real/gnome-night-shift",
    ):
        Services(source, target)._create_units(tmp_dir=tmp_path / "gen")

    assert (target / "x.service").read_text() == (
        "[Service]\nExecStart=/real/gnome-night-shift check\n"
    )


def test_find_command_prefers_the_one_next_to_python(tmp_path, monkeypatch):
    from gnome_night_shift.services.main import find_command

    script = tmp_path / "gnome-night-shift"
    script.write_text("#!/bin/sh\n")
    script.chmod(0o755)
    monkeypatch.setattr("sys.executable", str(tmp_path / "python"))
    monkeypatch.setenv("PATH", "/nowhere")

    assert find_command() == str(script)


def test_find_command_falls_back_to_path(tmp_path, monkeypatch):
    from gnome_night_shift.services.main import find_command

    bindir = tmp_path / "bin"
    bindir.mkdir()
    script = bindir / "gnome-night-shift"
    script.write_text("#!/bin/sh\n")
    script.chmod(0o755)
    monkeypatch.setattr("sys.executable", str(tmp_path / "venv" / "python"))
    monkeypatch.setenv("PATH", str(bindir))

    assert find_command() == str(script)


def test_units_dir_follows_xdg_data_home(tmp_path, monkeypatch):
    from gnome_night_shift.services.main import units_dir

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))

    assert units_dir() == tmp_path / "data" / "gnome-night-shift" / "units"


def test_units_dir_defaults_to_local_share(tmp_path, monkeypatch):
    from gnome_night_shift.services.main import units_dir

    monkeypatch.delenv("XDG_DATA_HOME")
    monkeypatch.setenv("HOME", str(tmp_path))

    assert (
        units_dir()
        == tmp_path / ".local" / "share" / "gnome-night-shift" / "units"
    )


def test_setup_writes_units_outside_the_package(dirs, mock_systemd, tmp_path):
    import gnome_night_shift.services

    source, target = dirs
    Services(source, target).setup("/x/schemas", build_only=True)

    units = tmp_path / "xdg" / "gnome-night-shift" / "units"
    assert sorted(p.name for p in units.iterdir()) == sorted(UNITS)
    assert all(
        os.readlink(target / name) == str(units / name) for name in UNITS
    )
    assert not (
        Path(gnome_night_shift.services.__file__).parent / "tmp"
    ).exists()


def test_destroy_removes_the_generated_units(dirs, mock_systemd, tmp_path):
    source, target = dirs
    services = Services(source, target)
    services.setup("/x/schemas", build_only=True)

    services.destroy()

    assert not (tmp_path / "xdg" / "gnome-night-shift" / "units").exists()


def test_destroy_keeps_other_files_in_the_units_dir(
    dirs, mock_systemd, tmp_path
):
    source, target = dirs
    services = Services(source, target)
    services.setup("/x/schemas", build_only=True)
    units = tmp_path / "xdg" / "gnome-night-shift" / "units"
    (units / "mine.txt").write_text("keep me")

    services.destroy()

    assert sorted(p.name for p in units.iterdir()) == ["mine.txt"]


# ExecStart= escaping: systemd expands %specifiers and $VARS, even in quotes
LINE_C = "ExecStart=%h/.local/bin/gnome-night-shift check\n"
UNIT_C = "[Service]\n" + LINE_C


def test_exec_start_doubles_percent_and_dollar():
    from gnome_night_shift.services.main import _exec_start

    line = _exec_start(
        LINE_C, "/opt/100%h/bin/gnome-night-shift", "/home/a/$HOME/schemas"
    )

    assert line == (
        "ExecStart=/opt/100%%h/bin/gnome-night-shift check"
        " --schema '/home/a/$$HOME/schemas'\n"
    )


def test_exec_start_keeps_the_units_own_specifier():
    from gnome_night_shift.services.main import _exec_start

    # no program found: keep %h/.local/bin/gnome-night-shift for systemd
    assert _exec_start(LINE_C, None, "/x/schemas") == (
        "ExecStart=%h/.local/bin/gnome-night-shift check --schema /x/schemas\n"
    )


@pytest.mark.parametrize(
    "bad", ["/x\nExecStartPre=/bin/sh -c id", "/x\r/y", "/x\t/y", "/x\0"]
)
def test_exec_start_refuses_control_characters(bad):
    from gnome_night_shift.services.main import _exec_start

    with pytest.raises(ValueError, match="control character"):
        _exec_start(LINE_C, "/bin/gnome-night-shift", bad)


def test_setup_with_a_bad_path_writes_nothing(dirs, mock_systemd, tmp_path):
    source, target = dirs
    (source / "x.service").write_text(UNIT_C)

    with pytest.raises(ValueError):
        Services(source, target).setup(
            "/x\nExecStartPre=/bin/sh", build_only=True
        )

    assert not (tmp_path / "xdg" / "gnome-night-shift" / "units").exists()
    assert not target.exists() or not any(target.iterdir())
    assert mock_systemd.method_calls == []
