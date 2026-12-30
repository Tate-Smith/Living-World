# Remembers recent results, so the same area isn't calculated twice

from typing import Callable
import numpy as np

_stores: list[dict] = []  # every function's saved results, so they can all be cleared

def remember(function: Callable) -> Callable:
    saved: dict = {}
    _stores.append(saved)

    def wrapper(*args: object) -> object:
        # Arrays can't be dictionary keys, so use their raw bytes and shape
        key = tuple(a.tobytes() + str(a.shape).encode() if isinstance(a, np.ndarray) else a for a in args)
        if key not in saved:
            if len(saved) >= 8:
                saved.pop(next(iter(saved)))  # drop the oldest
            saved[key] = function(*args)
        return saved[key]
    return wrapper

def clear_remembered() -> None:
    for saved in _stores:
        saved.clear()