# Player settings and new-world options. To add one, add a line to a list below.

import json
import os
from dataclasses import dataclass
from game.core import survival_settings as rules

SETTINGS_PATH: str = "saves/settings.json"

@dataclass(frozen=True)
class Option:
    key: str          # used in code and files
    label: str        # shown in the menu
    choices: tuple    # clicking cycles through these
    default: object

    def next_after(self, value: object) -> object:
        return self.choices[(self.choices.index(value) + 1) % len(self.choices)]

@dataclass(frozen=True)
class TextField:
    key: str
    label: str
    hint: str            # shown while the box is empty
    max_length: int = 24

def describe(value: object) -> str:
    if isinstance(value, bool):
        return "On" if value else "Off"
    return str(value)

# Appear in the Settings menu. Read one with settings.get("key").
SETTINGS: tuple[Option, ...] = (
    Option("fullscreen", "Fullscreen", (False, True), False),
    Option("minimap", "Minimap", (True, False), True),
    Option("hud", "HUD", (True, False), True),
    Option("keep_inventory", "Keep inventory on death", (True, False), rules.KEEP_INVENTORY),
)

# Appear on the New World screen, and are saved with that world.
# Text boxes on the New World screen
WORLD_FIELDS: tuple[TextField, ...] = (
    TextField("name", "Name", "New World"),
    TextField("seed", "Seed", "random"),
)
# Example: Option("difficulty", "Difficulty", ("Easy", "Normal", "Hard"), "Normal")
WORLD_OPTIONS: tuple[Option, ...] = ()

class GameSettings:
    def __init__(self, path: str = SETTINGS_PATH) -> None:
        self._path: str = path
        self._options: dict[str, Option] = {o.key: o for o in SETTINGS}
        self._changed: dict[str, object] = {}  # only what differs from the defaults
        self._load()

    def get(self, key: str) -> object:
        return self._changed.get(key, self._options[key].default)

    def cycle(self, key: str) -> None:
        self._changed[key] = self._options[key].next_after(self.get(key))
        self._save()

    def _load(self) -> None:
        try:
            with open(self._path) as file:
                data: dict = json.load(file)
        except (OSError, ValueError):
            return  # no file yet, or unreadable: use the defaults
        for key, value in data.items():
            if key in self._options and value in self._options[key].choices:
                self._changed[key] = value

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        with open(self._path, "w") as file:
            json.dump(self._changed, file)