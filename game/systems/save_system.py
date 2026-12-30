# Reads and writes the save file. It only handles the file: each system
# decides for itself what it needs to remember.

import json
import os
import time

VERSION = 1  # raise this if the save layout changes

class SaveSystem:
    def __init__(self, path: str, seed: int):
        self._path = path
        self._seed = seed

    def exists(self) -> bool:
        return os.path.exists(self._path)

    def archive(self) -> None:
        # Renames the save, so a new world starts fresh and the old one is kept
        if self.exists():
            os.replace(self._path, f"{self._path}.{time.strftime('%Y%m%d-%H%M%S')}.bak")

    def save(self, data: dict):
        folder = os.path.dirname(self._path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        data = dict(data, version=VERSION, seed=self._seed)
        # Write a temporary file first, then swap it in. A crash halfway
        # through leaves your old save untouched.
        temporary = self._path + ".tmp"
        with open(temporary, "w") as file:
            # .item() turns NumPy numbers into normal ones
            json.dump(data, file, default=lambda value: value.item())
        os.replace(temporary, self._path)

    def load(self):
        # The saved data, or None if there's nothing usable
        if not os.path.exists(self._path):
            return None
        try:
            with open(self._path) as file:
                data = json.load(file)
            if data["version"] == VERSION and data["seed"] == self._seed:
                return data
            reason = "it's from a different version or seed"
        except (OSError, ValueError, KeyError) as error:
            reason = str(error)
        # Keep the bad file, so the next save doesn't destroy it
        os.replace(self._path, self._path + ".bak")
        print(f"Save not loaded ({reason}). Moved to {self._path}.bak")
        return None