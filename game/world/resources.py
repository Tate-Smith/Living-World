# What each plant gives you when harvested.
# This is a plain data table, so balancing the game means editing numbers here
# and nothing else. To make a new plant harvestable, add one line.

import random
from dataclasses import dataclass

@dataclass(frozen=True)
class Drop:
    item_id: str
    low: int
    high: int
    chance: float = 1.0  # 1.0 = always

@dataclass(frozen=True)
class Harvest:
    hits: int
    drops: tuple[Drop, ...]
    pops: bool = False  # True = items jump onto the ground

# plant name -> how it's harvested
HARVEST: dict[str, Harvest] = {
    "oak":         Harvest(3, (Drop("wood", 3, 5), Drop("fiber", 1, 2, 0.25)), pops=True),
    "pine":        Harvest(3, (Drop("wood", 3, 5),), pops=True),
    "jungle tree": Harvest(4, (Drop("wood", 5, 7), Drop("fiber", 1, 3, 0.3)), pops=True),
    "cactus":      Harvest(2, (Drop("cactus pulp", 2, 3),), pops=True),
    "boulder":     Harvest(4, (Drop("stone", 2, 4), Drop("coal", 1, 1, 0.1)), pops=True),
    "coal ore":    Harvest(4, (Drop("coal", 2, 4), Drop("stone", 1, 1, 0.5)), pops=True),
    "iron ore":    Harvest(5, (Drop("iron", 1, 3), Drop("stone", 1, 1, 0.5)), pops=True),
    "copper ore":  Harvest(5, (Drop("copper", 1, 3), Drop("stone", 1, 1, 0.5)), pops=True),
    "gold ore":    Harvest(6, (Drop("gold", 1, 2), Drop("stone", 1, 1, 0.5)), pops=True),
    "shrub":       Harvest(1, (Drop("berries", 1, 3), Drop("fiber", 1, 1, 0.2))),
    "tuft":        Harvest(1, (Drop("fiber", 1, 2),)),
    "reeds":       Harvest(1, (Drop("reeds", 2, 3),)),
    "flower":      Harvest(1, (Drop("flowers", 1, 1),)),
    "loose rock":  Harvest(1, (Drop("stone", 1, 1),)),
}

def hits_needed(name: str) -> int:
    return HARVEST[name].hits

def roll_drops(name: str) -> list[tuple[str, int]]:
    # What you actually get this time
    return [(d.item_id, random.randint(d.low, d.high))
            for d in HARVEST[name].drops if random.random() < d.chance]

def harvest_item_ids() -> list[str]:
    return [d.item_id for harvest in HARVEST.values() for d in harvest.drops]

# The word shown in the interaction prompt. Anything not listed says "Harvest".
VERBS: dict[str, str] = {
    "oak": "Chop", "pine": "Chop", "jungle tree": "Chop", "cactus": "Chop",
    "boulder": "Mine", "coal ore": "Mine", "iron ore": "Mine",
    "copper ore": "Mine", "gold ore": "Mine",
    "loose rock": "Pick up",
    "shrub": "Pick", "tuft": "Pick", "reeds": "Pick", "flower": "Pick",
}