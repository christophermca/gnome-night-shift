from ..logger import logr
from nocturne_shift import day_or_night


def check(store, verbose=0):
    """Save whether it's day or night now, from the saved sunrise/sunset."""
    times = store.get("times")

    value = day_or_night(times, verbose) if times else None
    if value is None:
        # Nothing fetched yet (times still holds the schema's defaults), or
        # the saved times can't be read: leave day-or-night as it is.
        logr.warning(
            "no sunrise/sunset times saved yet: run gnome-night-shift fetch"
        )
        return

    store.set("day-or-night", value)
    if verbose > 0:
        print(value)
