from ..data_store.main import DataStore, extension_schema_dir
import pprint
from ..logger import logr

schema_path = extension_schema_dir()
store = DataStore(schema_path)


def read(key):
    return store.get(key)


def save(data, verbose: int = 0) -> None:
    try:
        for key, value in data.items():
            store.set(key, value)

        if verbose > 0:
            pprint.pprint(data)

    except Exception:
        logr.exception("saving %s failed", ", ".join(data))
