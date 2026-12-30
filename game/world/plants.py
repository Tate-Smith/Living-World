# Decides what grows where. The plants themselves are in game/content/plants.py.

import numpy as np
from game.content.plants import (Plant, PLANTS, OAK, PINE, JUNGLE, CACTUS, SHRUB, TUFT, REEDS, FLOWER,
                                 BOULDER, COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE, LOOSE_ROCK)
from game.world.noise import _lattice

def place_plants(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int,
                 biome: np.ndarray, fertility: np.ndarray, biomes: list) -> np.ndarray:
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