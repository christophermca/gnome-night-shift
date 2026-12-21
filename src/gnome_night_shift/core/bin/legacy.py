from .fetch import fetch as _fetch
from .check import check as _check


def fetch(schema_path):
    # In {version} < 3.0; this method was the watch command
    _fetch()
    # nocturne_shift.run_once()
    pass


def check(schema_path):
    # In {version} < 3.0; nocturne_shift.check(schema_path)

    _check()
    # nocturne_shift.check()
    pass
