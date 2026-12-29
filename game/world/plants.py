# Plants are a layer on top of the terrain, so removing one leaves the ground

import numpy as np
from game.world.noise import _lattice

class Plant:
    def __init__(self, name: str, solid: bool = False, mineral: bool = False):
        self._name = name        # also the image file name
        self._solid = solid      # True = you can't walk through it
        self._mineral = mineral  # rock: never burns, storm-breaks or regrows

    def is_mineral(self):
        return self._mineral

    def get_name(self):
        return self._name

    def is_solid(self):
        return self._solid

# Position in this list is the plant id. 0 means nothing.
PLANTS = [None,
          Plant("oak", True),
          Plant("pine", True),
          Plant("jungle tree", True),
          Plant("cactus", True),
          Plant("shrub"),
          Plant("tuft"),
          Plant("reeds"),
          Plant("flower"),
          Plant("boulder", True, True),
          Plant("coal ore", True, True),
          Plant("iron ore", True, True),
          Plant("copper ore", True, True),
          Plant("gold ore", True, True),
          Plant("loose rock", False, True)]
LOOSE_ROCK = 14
OAK, PINE, JUNGLE, CACTUS, SHRUB, TUFT, REEDS, FLOWER = range(1, 9)
BOULDER, COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE = range(9, 14)

def place_plants(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, biome: np.ndarray, fertility: np.ndarray, biomes: list):
    # One repeatable random number per tile decides what grows there
    roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1100)
    richness = 0.5 + 0.5 * fertility  # poor soil grows less
    result = np.zeros(xs.shape, dtype=int)
    for kind, info in enumerate(biomes):
        low = 0.0
        for plant, share in info.get_plants():
            high = low + share * richness
            result = np.where((biome == kind) & (roll >= low) & (roll < high), plant, result)
            low = high
    return result