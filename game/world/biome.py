import random
from game.world.terrain import GRASS, TREE, WATER, STONE, SAND, SNOW
from game.world.map import Map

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

def generate_biomes(map : Map, width : int, height : int, num_seeds : int =8, seed : int =42):
    # Generates biomes on the map using a Voronoi-like approach
    rng : random = random.Random(seed)
    # Generate random seed points for each biome
    seeds : list = [(rng.randint(0, width - 1), rng.randint(0, height - 1), BIOMES[i % len(BIOMES)]) for i in range(num_seeds)]

    # Assign each tile in the map to the nearest seed point's biome
    biome_grid = []
    for y in range(height):
        row = []
        for x in range(width):
            # Find the nearest seed point to (x, y) and assign its biome to this tile
            biome : int = min(seeds, key=lambda s: (s[0] - x) ** 2 + (s[1] - y) ** 2)[2]
            map.set(x, y, biome.random_terrain(rng))
            row.append(biome)
        biome_grid.append(row)
    return biome_grid