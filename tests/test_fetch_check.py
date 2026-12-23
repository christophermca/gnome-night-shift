"""`gnome-night-shift fetch` and `check` against a real settings store.

The store starts with the schema's defaults, as on a new install: `times` is
("sunrise", "sunset") and the static location is "". Neither command may
crash on those; each logs one line saying what to do and saves nothing.
"""

import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import gnome_night_shift.core
from gnome_night_shift.core.bin.check import check
from gnome_night_shift.core.bin.fetch import fetch
from gnome_night_shift.core.data_store.main import DataStore

SCHEMA_XML = next(
    (Path(gnome_night_shift.core.__file__).parent / "schemas").glob(
        "*.gschema.xml"
    )
)
SUNRISE = "2026-12-23T07:17:00-05:00"
SUNSET = "2026-12-23T16:32:00-05:00"
API_RESULT = SimpleNamespace(
    sunrise=SUNRISE, sunset=SUNSET, tzid="America/New_York"
)


@pytest.fixture
def store(tmp_path):
    """A DataStore on the package's schema, still holding its defaults."""
    if shutil.which("glib-compile-schemas") is None:
        pytest.skip("glib-compile-schemas is not installed")
    schemas = tmp_path / "schemas"
    schemas.mkdir()
    shutil.copy(SCHEMA_XML, schemas)
    subprocess.run(["glib-compile-schemas", str(schemas)], check=True)
    store = DataStore(str(schemas))
    assert store.available
    return store


@pytest.fixture
def fetch_times():
    """nocturne-shift's API call, as fetch() calls it: no network."""
    with patch(
        "gnome_night_shift.core.bin.fetch.fetch_times",
        return_value=API_RESULT,
    ) as fetch_times:
        yield fetch_times


@pytest.fixture
def geoclue():
    """Location, as fetch() uses it: no geoclue processes."""
    with patch("gnome_night_shift.core.bin.fetch.Location") as location:
        yield location.return_value


def _today_at(hour, minute):
    """An ISO time today, in this computer's time zone."""
    now = datetime.now().astimezone()
    return now.replace(hour=hour, minute=minute, second=0).isoformat()


# --- check ------------------------------------------------------------------


def test_check_before_any_fetch_saves_nothing_and_says_why(store, caplog):
    # times still holds the schema default ("sunrise", "sunset")
    check(store)

    assert store.get("day-or-night") == "day"  # the schema default, untouched
    assert "run gnome-night-shift fetch" in caplog.text
    assert all(r.exc_info is None for r in caplog.records)


def test_check_with_saved_times_saves_day_or_night(store):
    # sunrise just after midnight, sunset just before: it's day now
    store.set("times", (_today_at(0, 1), _today_at(23, 59)))
    store.set("day-or-night", "night")

    check(store)

    assert store.get("day-or-night") == "day"


# --- fetch ------------------------------------------------------------------


def test_fetch_without_a_static_location_says_what_to_set(
    store, fetch_times, caplog
):
    store.set("use-geoclue", False)  # static location: still "" and ""

    fetch(store)

    fetch_times.assert_not_called()
    assert store.get("timestamp") == ""  # nothing saved
    assert "set a static latitude and longitude" in caplog.text
    assert all(r.exc_info is None for r in caplog.records)


def test_fetch_with_a_static_location_that_isnt_a_number(
    store, fetch_times, caplog
):
    store.set("use-geoclue", False)
    store.set("static-latitude", "abc")
    store.set("static-longitude", "-74.0")

    fetch(store)

    fetch_times.assert_not_called()
    assert "static location isn't a number" in caplog.text
    assert all(r.exc_info is None for r in caplog.records)


def test_fetch_when_geoclue_finds_no_location(
    store, fetch_times, geoclue, caplog
):
    store.set("use-geoclue", True)
    geoclue.locate.return_value = None

    fetch(store)

    fetch_times.assert_not_called()
    assert "geoclue found no location" in caplog.text
    assert all(r.exc_info is None for r in caplog.records)


def test_fetch_with_a_static_location_saves_the_times(store, fetch_times):
    store.set("use-geoclue", False)
    store.set("static-latitude", "40.7")
    store.set("static-longitude", "-74.0")

    fetch(store)

    fetch_times.assert_called_once_with(40.7, -74.0, 0)
    assert store.get("times") == (SUNRISE, SUNSET)
    assert store.get("tzid") == "America/New_York"
    assert store.get("backend-version") != ""  # nocturne-shift's version
    assert store.get("timestamp") != ""


def test_fetch_with_geoclue_uses_its_location(store, fetch_times, geoclue):
    store.set("use-geoclue", True)
    geoclue.locate.return_value = (51.5, -0.12)

    fetch(store)

    fetch_times.assert_called_once_with(51.5, -0.12, 0)
    assert store.get("times") == (SUNRISE, SUNSET)
