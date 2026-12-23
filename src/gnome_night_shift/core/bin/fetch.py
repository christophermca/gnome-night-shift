import importlib.metadata

from .location import Location
from ..logger import logr
from datetime import datetime
from nocturne_shift import fetch_times


def _coordinates(store):
    """(lat, lng) from geoclue or the static location, or None if unknown."""
    if store.get("use-geoclue"):
        coords = Location().locate()
        if coords is None:
            logr.warning("geoclue found no location: set a static location")
        return coords

    lat = store.get("static-latitude")
    lng = store.get("static-longitude")
    if not lat or not lng:  # "" is the schema's default
        logr.warning(
            "no location: turn on automatic location detection, or set a "
            "static latitude and longitude in the extension's preferences"
        )
        return None
    try:
        return float(lat), float(lng)
    except ValueError:
        logr.warning("static location isn't a number: %r, %r", lat, lng)
        return None


# 2.x -w logic
def fetch(store, force=False, verbose=0):
    coords = _coordinates(store)
    if coords is None:
        return
    lat, lng = coords

    try:
        result = fetch_times(lat, lng, verbose)

        if result is None:
            return

        # save results
        times = (result.sunrise, result.sunset)
        store.set("times", times)
        store.set("tzid", result.tzid)

        ns_version = importlib.metadata.version("nocturne_shift")
        store.set("backend-version", ns_version)
        store.set("timestamp", datetime.now().isoformat(timespec="seconds"))
        if store.get("services-version") is not None:
            store.set(
                "services-version",
                importlib.metadata.version("gnome-night-shift"),
            )  # gnome-night-shift version

        if verbose > 0:
            print(result)

    except Exception:
        logr.exception("fetch() failed")
