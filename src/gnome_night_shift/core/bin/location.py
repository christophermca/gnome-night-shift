from importlib.metadata import PackageNotFoundError, version


from jeepney.wrappers import DBusErrorResponse
from gnome_night_shift.core.bin.geolocate import AccuracyLevel, geolocate

from ..logger import logr

NOAA = "https://api.sunrise-sunset.org/v2"
TIME_THRESHOLD = 3
GEOCLUE_TIMEOUT = 30
TIMEOUT = 15
MAX_BYTES = 64 * 1024  # the response is ~1KB. Refuse anything larger


def _installed_version() -> str:
    """This package's version, like "0.7.6"; "" when it isn't installed."""
    try:
        return version(__name__)
    except PackageNotFoundError:
        return ""


def notice_error(data: str):
    logr.error("fetching sunrise/sunset times failed: %s", data)


class Location:
    def locate(
        self,
        accuracy: AccuracyLevel = AccuracyLevel.CITY,
        timeout: int = GEOCLUE_TIMEOUT,
    ) -> tuple[float, float] | None:
        """(latitude, longitude) from Geoclue, or None if it gave none."""
        try:
            coords = geolocate(accuracy, timeout)
        except TimeoutError:
            # before OSError: TimeoutError is a kind of OSError
            logr.warning("Geoclue didn't answer within %s seconds", timeout)
            return None
        except OSError as e:
            logr.error("can't reach the system bus: %s", e)
            return None
        except DBusErrorResponse as e:
            # Geoclue said no: not installed, location off, or not allowed
            logr.error(
                "Geoclue refused: %s %s", e.name, " ".join(map(str, e.data))
            )
            return None

        if coords is None:
            logr.warning("Geoclue gave no location within %s seconds", timeout)
        return coords
