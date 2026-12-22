import random
from game.world.terrain import GRASS, TREE, WATER, STONE, SAND, SNOW

class Biome:
    def __init__(self, name: str, terrains: list, weights: list):
        self._name = name
        self._terrain = terrains
        # Weights are used to determine the likelihood of each terrain type appearing in this biome
        self._weights = weights

    def random_terrain(self, rng : int):
        # Returns a random terrain type from this biome, based on the weights
        return rng.choices(self._terrain, weights=self._weights)[0]

FOREST = Biome("forest", [GRASS, TREE, STONE], [78, 20, 2])
DESERT = Biome("desert", [SAND, STONE], [99, 1])
TUNDRA = Biome("tundra", [SNOW, STONE, WATER], [95, 2, 3])
BIOMES = [FOREST, DESERT, TUNDRA]

def make_biome_seeds(width : int, height : int, num_seeds : int = 8, seed : int = 42):
    # Scatters the biome center points once. More seeds = smaller biomes
    rng : random = random.Random(seed)
    return [(rng.randint(0, width - 1), rng.randint(0, height - 1), BIOMES[i % len(BIOMES)]) for i in range(num_seeds)]

def biome_at(x : int, y : int, seeds : list):
    # A tile belongs to the biome of the closest center point
    return min(seeds, key=lambda s: (s[0] - x) ** 2 + (s[1] - y) ** 2)[2]