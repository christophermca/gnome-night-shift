"""Location.locate(): Geoclue's answer, or None with a log line saying why."""

import logging
from unittest.mock import patch

import pytest
from jeepney import DBusAddress, new_error, new_method_call
from jeepney.wrappers import DBusErrorResponse

from gnome_night_shift.core.bin.location import Location
from gnome_night_shift.core.bin.geolocate import AccuracyLevel

GEOLOCATE = "gnome_night_shift.core.bin.location.geolocate"


def _dbus_error(name: str, text: str) -> DBusErrorResponse:
    """The error jeepney raises when Geoclue replies with a D-Bus error."""
    geoclue = DBusAddress(
        "/org/freedesktop/GeoClue2/Manager", "org.freedesktop.GeoClue2"
    )
    return DBusErrorResponse(
        new_error(new_method_call(geoclue, "GetClient"), name, "s", (text,))
    )


def test_returns_geoclues_coordinates():
    with patch(GEOLOCATE, return_value=(51.5, -0.12)) as geolocate:
        assert Location().locate() == (51.5, -0.12)

    geolocate.assert_called_once_with(AccuracyLevel.CITY, 30)


def test_no_fix_in_time_is_none(caplog):
    with patch(GEOLOCATE, return_value=None):
        assert Location().locate() is None

    assert "no location within 30 seconds" in caplog.text


@pytest.mark.parametrize(
    "error, logged",
    [
        (
            _dbus_error(
                "org.freedesktop.DBus.Error.AccessDenied",
                "'gnome-night-shift' disallowed",
            ),
            "Geoclue refused: org.freedesktop.DBus.Error.AccessDenied",
        ),
        (
            _dbus_error(
                "org.freedesktop.DBus.Error.ServiceUnknown",
                "The name org.freedesktop.GeoClue2 was not provided",
            ),
            "Geoclue refused: org.freedesktop.DBus.Error.ServiceUnknown",
        ),
        (TimeoutError(), "didn't answer within 30 seconds"),
        (
            FileNotFoundError(2, "No such file or directory"),
            "can't reach the system bus",
        ),
    ],
    ids=["not-allowed", "geoclue-missing", "timeout", "no-system-bus"],
)
def test_failures_are_logged_not_raised(error, logged, caplog):
    caplog.set_level(logging.WARNING)
    with patch(GEOLOCATE, side_effect=error):
        assert Location().locate() is None

    assert logged in caplog.text
