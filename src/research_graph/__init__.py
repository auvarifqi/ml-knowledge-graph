"""Research graph starter kit."""

from pathlib import Path


def resource(source, packaged):
    here = Path(__file__).resolve().parent
    local = here / packaged
    return local if local.is_file() else here.parents[1] / source
