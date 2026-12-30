# Every biome is defined here. To add one, add a single entry to BIOMES.

import numpy as np
from game.world.plants import OAK, PINE, JUNGLE, CACTUS, SHRUB, TUFT, REEDS, FLOWER
from game.content.terrain import Terrain, GRASS, TUNDRA_GROUND, TAIGA_GROUND, FOREST_FLOOR, DESERT, SAVANNA, RAINFOREST_FLOOR, WETLAND

class Biome:
    def __init__(self, name: str, ground: Terrain, plants: list, condition=None):
        self._name = name
        self._ground = ground        # what the floor looks like
        self._plants = plants        # (plant, share of tiles)
        self._condition = condition  # takes (temp, soil), says where it grows

    def get_name(self):
        return self._name

    def get_ground(self):
        return self._ground

    def get_plants(self):
        return self._plants

    def matches(self, temp: np.ndarray, soil: dict):
        # True for each tile where this biome can grow
        return self._condition(temp, soil)

# Order matters: the first biome whose condition matches wins
BIOMES = [
    Biome("tundra", TUNDRA_GROUND, [(SHRUB, 0.07), (TUFT, 0.10)], lambda t, s: t < 2),
    Biome("wetland", WETLAND, [(REEDS, 0.45), (TUFT, 0.15), (SHRUB, 0.08)], lambda t, s: (s["water"] > 0.5) & (s["moisture"] > 0.8)),
    Biome("desert", DESERT, [(CACTUS, 0.025), (SHRUB, 0.03)], lambda t, s: s["moisture"] < 0.18),
    Biome("taiga", TAIGA_GROUND, [(PINE, 0.24), (SHRUB, 0.10), (TUFT, 0.12)], lambda t, s: (t < 8) & (s["moisture"] > 0.35)),
    Biome("rainforest", RAINFOREST_FLOOR, [(JUNGLE, 0.30), (SHRUB, 0.30), (TUFT, 0.20), (FLOWER, 0.05)], lambda t, s: (t > 20) & (s["moisture"] > 0.55) & (s["fertility"] > 0.25)),
    Biome("savanna", SAVANNA, [(TUFT, 0.35), (SHRUB, 0.08), (OAK, 0.02)], lambda t, s: t > 21),
    Biome("forest", FOREST_FLOOR, [(OAK, 0.26), (SHRUB, 0.18), (TUFT, 0.18), (FLOWER, 0.05)], lambda t, s: (s["moisture"] > 0.4) & (s["fertility"] > 0.25)),
    # Keep this one last. It's used when nothing else matches.
    Biome("grassland", GRASS, [(TUFT, 0.35), (FLOWER, 0.08), (SHRUB, 0.04), (OAK, 0.01)]),
]
BIOME_NAMES = [b.get_name() for b in BIOMES]

def classify(temp: np.ndarray, soil: dict):
    # Returns each tile's position in BIOMES
    rules = [b.matches(temp, soil) for b in BIOMES[:-1]]
    return np.select(rules, list(range(len(rules))), default=len(BIOMES) - 1)