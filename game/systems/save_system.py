# Reads and writes one world's save file. It only handles the file: each system
# decides for itself what it needs to remember.

import json
import os

VERSION = 1  # raise this if the save layout changes

class SaveError(Exception):
    pass

def read_save(path: str) -> dict:
    # Never changes the file, so a damaged save can still be repaired
    try:
        with open(path) as file:
            data = json.load(file)
        if data["version"] != VERSION:
            raise SaveError("it's from a different version of the game")
        int(data["seed"])
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SaveError(f"the file is damaged ({type(error).__name__})") from error
    return data

def write_save(path: str, data: dict) -> None:
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    # Write a temporary file first, then swap it in. A crash halfway
    # through leaves your old save untouched.
    temporary = path + ".tmp"
    with open(temporary, "w") as file:
        # .item() turns NumPy numbers into normal ones
        json.dump(dict(data, version=VERSION), file, default=lambda value: value.item())
    os.replace(temporary, path)

class SaveSystem:
    def __init__(self, path: str, name: str, seed: int) -> None:
        self._path: str = path
        self._name: str = name
        self._seed: int = seed

    def save(self, data: dict) -> None:
        write_save(self._path, dict(data, name=self._name, seed=self._seed))

    def load(self) -> dict:
        return read_save(self._path)