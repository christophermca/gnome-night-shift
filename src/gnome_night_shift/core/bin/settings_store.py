from ..data_store.main import DataStore


def read(key):
    return self.store.get(key)


def _save(self, data) -> None:
    if self.store is None:
        log.error("unable to save %s: settings unavailable", ", ".join(data))
        return

    try:
        for key, value in data.items():
            self.store.set(key, value)

        if self.verbose > 0:
            pprint.pprint(data)

    except Exception:
        log.exception("saving %s failed", ", ".join(data))
