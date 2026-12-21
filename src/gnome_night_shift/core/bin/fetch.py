from .location import Location


# 2.x -w logic
def fetch(store, force=False, verbose=0):
    use_geoclue = store.get("use-geoclue")
    try:
        if use_geoclue:
            lat, lng = Location.locate()
        else:
            if (
                store.get("static-latitude") is None
                or store.get("static-longitude") is None
            ):
                log.exception("no static location set")

            lat = float(store.get("static-latitude"))
            lng = float(store.get("static-longitude"))

        result = nocturne_shift.fetch_times(lat, lng, verbose)

        if result is None:
            return

        # if check_now != False:
        #     try:
        #         times = store.get("times")
        #     except Exception:
        #         log.exception("Times data not found in store")

        #     check(result.times, store, verbose)

        # save results
        times = (result.sunrise, result.sunset)
        store.set("times", times)
        store.set("tzid", tzid)

        store.set("timestamp", datetime.now().format("second"))
        if store.get("services-version") is not None:
            store.set(
                "services-version",
                importlib.metadata.version("gnome-night-shift"),
            )  # gnome-night-shift version

    except Exception:
        log.exception("fetch() failed")
