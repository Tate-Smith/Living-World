# The list of saved worlds: finding, creating and deleting them

import os
import random
import zlib
from dataclasses import dataclass
from game.systems.save_system import SaveError, read_save, write_save

WORLDS_FOLDER = os.path.join("saves", "worlds")
OLD_SAVE = os.path.join("saves", "world.json")  # from before worlds had names
OLD_SEED = 42
SEED_LIMIT = 2**31

@dataclass
class WorldInfo:
    name: str
    path: str
    seed: int = 0
    modified: float = 0.0
    error: str = ""  # why it can't be loaded, if it can't

def seed_from_text(text: str) -> int:
    # Blank = random. Words always give the same number.
    text = text.strip()
    if not text:
        return random.randrange(SEED_LIMIT)
    if text.isascii() and text.isdigit():
        return int(text) % SEED_LIMIT
    return zlib.crc32(text.encode()) % SEED_LIMIT  # hash() changes every run

def _free_path(name: str) -> tuple[str, str]:
    # A name and file that no other world is using
    safe = "".join(c for c in name if c.isalnum() or c in " -_").strip() or "World"
    taken = {w.name.lower() for w in list_worlds()}
    number = 1
    while True:
        suffix = "" if number == 1 else f" {number}"
        path = os.path.join(WORLDS_FOLDER, f"{safe}{suffix}.json")
        if not os.path.exists(path) and (name + suffix).lower() not in taken:
            return name + suffix, path
        number += 1

def list_worlds() -> list[WorldInfo]:
    # Newest first. Damaged files are listed too, so they don't just vanish.
    if not os.path.isdir(WORLDS_FOLDER):
        return []
    worlds: list[WorldInfo] = []
    for filename in os.listdir(WORLDS_FOLDER):
        if not filename.endswith(".json"):
            continue
        path = os.path.join(WORLDS_FOLDER, filename)
        info = WorldInfo(filename[:-5], path, modified=os.path.getmtime(path))
        try:
            data = read_save(path)
            info.name = str(data.get("name", info.name))
            info.seed = int(data["seed"])
        except SaveError as error:
            info.error = str(error)
        worlds.append(info)
    return sorted(worlds, key=lambda w: w.modified, reverse=True)

def create_world(name: str, seed_text: str, options: dict) -> WorldInfo:
    name, path = _free_path(name.strip() or "New World")
    seed = seed_from_text(seed_text)
    write_save(path, {"name": name, "seed": seed, "world_options": options})
    return WorldInfo(name, path, seed)

def delete_world(info: WorldInfo) -> None:
    if os.path.exists(info.path):
        os.remove(info.path)

def move_old_save() -> None:
    # Turns the single old save into a named world. Runs once.
    if not os.path.exists(OLD_SAVE):
        return
    name, path = _free_path("My World")
    os.makedirs(WORLDS_FOLDER, exist_ok=True)
    try:
        data = read_save(OLD_SAVE)
    except SaveError:
        os.replace(OLD_SAVE, path)  # listed as damaged, and left as it was
        return
    write_save(path, dict(data, name=name, seed=data.get("seed", OLD_SEED)))
    os.replace(OLD_SAVE, OLD_SAVE + ".bak")  # kept, just in case