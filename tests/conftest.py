from unittest.mock import patch

import pytest


@pytest.fixture
def argv(monkeypatch):
    def set_args(*args):
        monkeypatch.setattr("sys.argv", ["nocturne-shift", *args])

    return set_args


@pytest.fixture(autouse=True)
def _isolated_settings(monkeypatch, tmp_path):
    """Keep every test away from your real settings.

    DataStore runs `gsettings` with data_store.GSETTINGS_ENV. The keyfile
    backend saves to $XDG_CONFIG_HOME/glib-2.0/settings/keyfile, here in
    tmp_path, instead of dconf; and each `gsettings` call, a new process,
    sees what the last one saved (the memory backend wouldn't).
    """
    from gnome_night_shift.core.data_store import main as data_store

    env = data_store.GSETTINGS_ENV
    monkeypatch.setitem(env, "GSETTINGS_BACKEND", "keyfile")
    monkeypatch.setitem(env, "XDG_CONFIG_HOME", str(tmp_path / "config"))


@pytest.fixture
def mock_fetcher():
    # The units still run nocturne-shift 2.x (`-w`, `-c`): mock what its
    # CLI calls. Switch these when the units run `gnome-night-shift fetch`.
    with patch(
        "nocturne_shift.cli.GetTimeOfSunriseSunset", autospec=True
    ) as fetcher:
        yield fetcher


@pytest.fixture
def mock_check():
    with patch("nocturne_shift.cli.check") as check:
        yield check


@pytest.fixture(autouse=True)
def _no_real_settings():
    """The core CLI builds Settings/DataStore; fake them so nothing touches GSettings."""
    with (
        patch("nocturne_shift.cli.Settings"),
        patch("nocturne_shift.cli.DataStore"),
    ):
        yield


@pytest.fixture(autouse=True)
def _units_in_tmp(tmp_path, monkeypatch):
    """setup/destroy write to $XDG_DATA_HOME/gnome-night-shift/units; keep
    that inside the test's temp folder, never the real ~/.local/share."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))

    """teardown clears the extension's settings under $HOME: never the real ones"""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
