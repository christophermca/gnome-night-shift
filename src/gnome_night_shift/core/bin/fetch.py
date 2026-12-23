import importlib.metadata

from .location import Location
from ..logger import logr
from datetime import datetime
from nocturne_shift import fetch_times


# 2.x -w logic
def fetch(store, force=False, verbose=0):
    use_geoclue = store.get("use-geoclue")
    try:
        if use_geoclue:
            location = Location()
            lat, lng = location.locate()
        else:
            if (
                store.get("static-latitude") is None
                or store.get("static-longitude") is None
            ):
                logr.exception("no static location set")

            lat = float(store.get("static-latitude"))
            lng = float(store.get("static-longitude"))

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
