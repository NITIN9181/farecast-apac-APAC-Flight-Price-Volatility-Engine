import time
from typing import Any

from api.constants import CACHE_TTL_SECONDS

_store: dict[str, tuple[Any, float]] = {}


def get(key: str) -> Any | None:
    entry = _store.get(key)
    if entry is None:
        return None
    value, ts = entry
    if time.monotonic() - ts > CACHE_TTL_SECONDS:
        del _store[key]
        return None
    return value


def set(key: str, value: Any) -> None:
    _store[key] = (value, time.monotonic())


def invalidate(key: str) -> None:
    _store.pop(key, None)


def clear_all() -> None:
    _store.clear()
