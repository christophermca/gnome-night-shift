from datetime import datetime
from nocturne_shift import day_or_night


def check(store, verbose=0):
    times = store.get("times")
    now = datetime.now().astimezone().time()
    if times is None:
        log.exception("run gnome-night-shift fetch")
        return

    try:
        value = day_or_night(times, verbose, now)
        store.set("day-or-night", value)
        print(value)

    except AttributeError:
        log.exception("check() failed")
