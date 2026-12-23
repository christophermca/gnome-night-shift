from datetime import datetime
from ..logger import logr
from nocturne_shift import day_or_night


def check(store, verbose=0):
    times = store.get("times")

    if times is None:
        logr.exception("run gnome-night-shift fetch")
        return

    try:
        value = day_or_night(times, verbose)
        store.set("day-or-night", value)
        if verbose > 0:
            print(value)

    except AttributeError:
        logr.exception("check() failed")
