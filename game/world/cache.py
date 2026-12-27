# Remembers recent results, so the same area isn't calculated twice

import numpy as np

def remember(function):
    saved: dict = {}
    def wrapper(*args):
        # Arrays can't be dictionary keys, so use their raw bytes and shape
        key = tuple(a.tobytes() + str(a.shape).encode() if isinstance(a, np.ndarray) else a for a in args)
        if key not in saved:
            if len(saved) >= 8:
                saved.pop(next(iter(saved)))  # drop the oldest
            saved[key] = function(*args)
        return saved[key]
    return wrapper