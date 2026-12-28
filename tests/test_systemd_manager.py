import os
import stat
import pytest

from gnome_night_shift.services.src.systemd_manager import (
    SystemdError,
    SystemdManager,
)

FAKE_SYSTEMCTL = """#!/bin/sh
printf '%s\\n' "$*" >> "$CALLS"
case "$*" in
    *missing.timer*) echo "Unit missing.timer does not exist." >&2;
exit 5 ;;
esac
"""


@pytest.fixture
def calls(tmp_path, monkeypatch):
    """Puts a fake systemctl first on PATH; returns the comman it ran."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "systemctl"
    fake.write_text(FAKE_SYSTEMCTL)
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "calls"
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("CALLS", str(log))
    return lambda: log.read_text().splitlines() if log.exists() else []


@pytest.mark.parametrize(
    "method, args, command",
    [
        ("reload", (), "--user daemon-reload"),
        ("enable", (["a.timer", "b.timer"],), "--user enable a.timer b.timer"),
        (
            "disable",
            (["a.timer", "b.timer"],),
            "--user disable a.timer b.timer",
        ),
        ("start", ("a.timer",), "--user start --no-block a.timer"),
        ("stop", ("a.timer",), "--user stop --no-block a.timer"),
        ("restart", ("a.service",), "--user restart --no-block a.service"),
    ],
)
def test_each_method_runs_its_systemctl_command(calls, method, args, command):
    getattr(SystemdManager(), method)(*args)

    assert calls() == [command]


def test_a_failed_command_raises_with_systemctls_message(calls):
    with pytest.raises(SystemdError) as exc:
        SystemdManager().start("missing.timer")

    assert "start --no-block missing.timer failed" in str(exc.value)
    assert "Unit missing.timer does not exist" in str(exc.value)


def test_no_systemctl_raises_systemd_error(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(SystemdError, match="systemctl not found"):
        SystemdManager().reload()
