import re
import pprint
import json
import urllib.error
import urllib.parse
import urllib.request
import subprocess
from .settings_store import _save, read
import threading
import logging

from zoneinfo import ZoneInfo
from collections import namedtuple
from datetime import datetime
from enum import IntEnum
from importlib.metadata import PackageNotFoundError, version

NOAA = "https://api.sunrise-sunset.org/v2"
TIME_THRESHOLD = 3
GEOCLUE_TIMEOUT = 30
TIMEOUT = 15
MAX_BYTES = 64 * 1024  # the response is ~1KB. Refuse anything larger

log = logging.getLogger(__name__)


class AccuracyLevel(IntEnum):
    """Geoclue's accuracy levels (GClueAccuracyLevel), for where-am-i."""

    COUNTRY = 1
    CITY = 4
    NEIGHBORHOOD = 5
    STREET = 6
    EXACT = 8


def _installed_version() -> str:
    """This package's version, like "0.7.6"; "" when it isn't installed."""
    try:
        return version("nocturne-shift")
    except PackageNotFoundError:
        return ""


def notice_error(data: str):
    log.error("fetching sunrise/sunset times failed: %s", data)


class Location:
    use_geoclue: bool

    def locate(
        accuracy: AccuracyLevel = AccuracyLevel.CITY,
        timeout: int = GEOCLUE_TIMEOUT,
    ):
        try:
            # Get location data from Geoclue
            if self.agent is None:
                self.agent = subprocess.Popen(
                    ["/usr/lib/geoclue-2.0/demos/agent"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )

            geoclue_data = subprocess.Popen(
                [
                    "/usr/lib/geoclue-2.0/demos/where-am-i",
                    # Popen takes strings only: an int raises TypeError
                    f"--accuracy-level={accuracy}",
                    f"--time-threshold={timeout}",
                ],  # `run /usr/lib/geoclue-2.0/demo/where-am-i -h` for more information about options
                text=True,
                stdout=subprocess.PIPE,
            )

            lat_regex = r"^(Lat.*:).*([\.\-\d+]+)"
            lng_regex = r"^(Long.*:).*([\.\-\d+]+)"

            # READS response for LAT and LNG
            coordinates = namedtuple("Coordinates", ["latitude", "longitude"])
            found_coords: dict[str, float | None] = {
                "lat": None,
                "lng": None,
            }

            # Kill where-am-i if it hasn't reported in time: that closes its
            # stdout, so the readline() loop below ends instead of waiting.
            timed_out = threading.Event()

            def give_up():
                timed_out.set()
                geoclue_data.kill()

            timer = threading.Timer(GEOCLUE_TIMEOUT, give_up)
            timer.start()
            try:
                for line in iter(geoclue_data.stdout.readline, ""):
                    found_lat = re.match(lat_regex, line)
                    found_lng = re.match(lng_regex, line)

                    if found_lat:
                        matched_string = found_lat.group().split()[1]
                        found_coords["lat"] = float(matched_string)

                    if found_lng:
                        matched_string = found_lng.group().split()[1]
                        found_coords["lng"] = float(matched_string)

                    # attempt to exit early
                    if (
                        found_coords["lat"] is not None
                        and found_coords["lng"] is not None
                    ):
                        break

            finally:
                timer.cancel()
                geoclue_data.kill()
                geoclue_data.wait()

            if timed_out.is_set() and None in found_coords.values():
                raise subprocess.TimeoutExpired(
                    geoclue_data.args, GEOCLUE_TIMEOUT
                )

            # raise exception if unable to determine coords
            if found_coords["lat"] is None or found_coords["lng"] is None:
                raise TypeError(
                    "Could not determine location. Please check your geoclue configuration"
                )

            return coordinates(found_coords["lat"], found_coords["lng"])

            return coords

        except subprocess.TimeoutExpired as e:
            log.warning(
                "geoclue gave no location within %s seconds", e.timeout
            )
            return None

        except subprocess.CalledProcessError as e:
            log.error(
                "where-am-i failed (exit %s): %s", e.returncode, e.stderr
            )
            return None

        finally:
            try:
                if self.agent is not None:
                    self.agent.kill()  # Gracefully exits
                    self.agent.wait()  # Prevents zombie processes
                    self.agent = None

            except Exception:
                log.exception("stopping geoclue agent failed")

    def _get_static_location_from_settings(self) -> tuple[float, float]:

        if self.settings is None:
            log.error(
                "no static location: settings unavailable",
            )
            return None

        lat = read("static-latitude")
        lng = read("static-longitude")

        if lat and lng:
            static_location = (float(lat), float(lng))

            last_known_coordinates = static_location
            _save({"last-known-coordinates": last_known_coordinates})

            return static_location

        else:
            log.warning(
                "no static location set: latitude or longitude is empty",
            )
