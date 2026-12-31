# Underground: winding tunnels and chambers, ore in the walls, and the entrances
# that join them to the surface. Everything comes from the seed.

import random
from functools import lru_cache
import numpy as np
from game.config.world import active
from game.content.caves import CAVES
from game.content.plants import CAVE_ENTRANCE, CAVE_EXIT, COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE
from game.content.terrain import WATER_NAMES
from game.world.continents import continentalness
from game.world.geology import noise_layer, rock_types, ORE_HOSTS
from game.world.noise import _lattice
from game.world.world_generator import generate, ALL_TERRAINS

WALL_HEIGHT: int = 10000  # taller than any floor, so walls cast shadows
ORE_PLANTS: tuple[int, ...] = (COAL_ORE, IRON_ORE, COPPER_ORE, GOLD_ORE)  # same order as ORE_HOSTS
SEARCH: int = 12          # tiles searched around a spot for open cave

def shape(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    # (open tiles, open tiles next to the walls)
    c = active().caves
    where = (xs, ys, world_w, world_h)
    # Tunnels follow the lines where noise is near 0.5, so they wind and join up
    first = np.abs(noise_layer(*where, c.tunnel_size, seed + 1500, 2) - 0.5)
    second = np.abs(noise_layer(*where, c.tunnel_size, seed + 1510, 2) - 0.5)
    chamber = noise_layer(*where, c.chamber_size, seed + 1520, 2)
    open_tiles = (first < c.tunnel_width) | (second < c.tunnel_width * 0.6) | (chamber > c.chamber_threshold)
    middle = (first < c.tunnel_width * 0.5) | (second < c.tunnel_width * 0.3) | (chamber > c.chamber_threshold + 0.04)
    return open_tiles, open_tiles & ~middle

@lru_cache(maxsize=4096)
def entrance_in(cell_x: int, cell_y: int, world_w: int, world_h: int, seed: int) -> tuple[int, int] | None:
    # Each square cell of the world has at most one entrance
    c = active().caves
    rng = random.Random(f"{seed} cave {cell_x} {cell_y}")
    if rng.random() > c.entrance_chance:
        return None
    x = cell_x * c.entrance_spacing + rng.randrange(SEARCH, c.entrance_spacing - SEARCH)
    y = cell_y * c.entrance_spacing + rng.randrange(SEARCH, c.entrance_spacing - SEARCH)
    if x >= world_w or y >= world_h:
        return None
    # Move to the nearest open cave tile
    xs, ys = np.meshgrid(np.arange(x - SEARCH, x + SEARCH + 1), np.arange(y - SEARCH, y + SEARCH + 1))
    open_tiles, _ = shape(xs, ys, world_w, world_h, seed)
    if not open_tiles.any():
        return None
    distance = np.where(open_tiles, np.hypot(xs - x, ys - y), np.inf)
    row, column = np.unravel_index(np.argmin(distance), distance.shape)
    x, y = int(xs[row, column]) % world_w, int(ys[row, column]) % world_h
    # It has to come up on dry, open ground
    xs, ys = np.meshgrid(np.arange(x - 1, x + 2), np.arange(y - 1, y + 2))
    ids, _, _, kinds, _, _ = generate(xs, ys, world_w, world_h, seed)
    ground = ALL_TERRAINS[int(ids[1, 1])]
    if kinds.any() or ground.get_solid() or ground.get_name() in WATER_NAMES + ("ice",):
        return None
    return x, y

def entrances_near(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int,
                   reach: int = 1) -> list[tuple[int, int]]:
    # Entrances in every cell this area touches, plus `reach` tiles around it
    spacing = active().caves.entrance_spacing
    columns = range((int(xs.min()) - reach) // spacing, (int(xs.max()) + reach) // spacing + 1)
    rows = range((int(ys.min()) - reach) // spacing, (int(ys.max()) + reach) // spacing + 1)
    across, down = -(-world_w // spacing), -(-world_h // spacing)  # cells in the world
    found = [entrance_in(cx % across, cy % down, world_w, world_h, seed) for cy in rows for cx in columns]
    return [spot for spot in found if spot]

def _place_entrances(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int,
                     plants: np.ndarray, marker: int) -> np.ndarray:
    # Clears the tiles around each entrance and puts the marker on it
    for x, y in entrances_near(xs, ys, world_w, world_h, seed):
        dx = (xs - x + world_w // 2) % world_w - world_w // 2  # works across the world's edge
        dy = (ys - y + world_h // 2) % world_h - world_h // 2
        plants = np.where((np.abs(dx) <= 1) & (np.abs(dy) <= 1), 0, plants)
        plants = np.where((dx == 0) & (dy == 0), marker, plants)
    return plants

def generate_surface(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
                     seed: int) -> tuple[np.ndarray, ...]:
    # The normal world, with cave entrances added
    ids, heights, plants, kinds, depths, ground = generate(xs, ys, world_w, world_h, seed)
    plants = _place_entrances(xs, ys, world_w, world_h, seed, plants, CAVE_ENTRANCE)
    return ids, heights, plants, kinds, depths, ground

def generate_caves(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
                   seed: int) -> tuple[np.ndarray, ...]:
    # Returns the same six layers as generate()
    c = active().caves
    open_tiles, edge = shape(xs, ys, world_w, world_h, seed)
    rock = rock_types(xs, ys, world_w, world_h, seed, continentalness(xs, ys, world_w, world_h, seed))
    roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1530)  # one number per tile

    ids = np.zeros(xs.shape, dtype=int)
    plants = np.zeros(xs.shape, dtype=int)
    for cave in CAVES:
        here = np.isin(rock, cave.rocks)
        ids = np.where(here, np.where(open_tiles, ALL_TERRAINS.index(cave.floor), ALL_TERRAINS.index(cave.wall)), ids)
        low = 0.0
        for plant, share in cave.plants:
            plants = np.where(here & open_tiles & (roll >= low) & (roll < low + share), plant, plants)
            low += share

    # Ore sits along the walls, far more often than on the surface
    ore_roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1540)
    for number, ((ore, hosts), plant) in enumerate(zip(ORE_HOSTS.items(), ORE_PLANTS)):
        deposit = noise_layer(xs, ys, world_w, world_h, 24, seed + 1600 + number * 10, 2) > c.ore_threshold
        plants = np.where(edge & deposit & np.isin(rock, hosts) & (ore_roll < c.ore_share), plant, plants)

    plants = _place_entrances(xs, ys, world_w, world_h, seed, plants, CAVE_EXIT)
    none = np.zeros(xs.shape, dtype=int)
    heights = np.where(open_tiles, 0, WALL_HEIGHT)
    # Cave floors are flat, and walls have no height for slope lighting
    ground = np.where(open_tiles, 0.0, np.nan)
    return ids, heights, plants, none, none.astype(float), ground