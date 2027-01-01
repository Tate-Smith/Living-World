# Underground: tunnels and chambers at changing depths, pools of water and lava,
# ore in the walls, and the entrances that join it all to the surface.
# Everything comes from the seed.

import random
from functools import lru_cache
import numpy as np
from game.config.world import active
from game.content.caves import CAVES
from game.content.ores import ORES
from game.content.plants import CAVE_ENTRANCE, CAVE_EXIT, ENTRANCE_SMALL, ENTRANCE_LARGE
from game.content.terrain import WATER_NAMES, WALL_RISE, CAVE_WATER, CAVE_LAVA
from game.world.continents import continentalness
from game.world.geology import noise_layer, rock_types, wrapped
from game.world.noise import _lattice
from game.world.water import LAKE_WATER
from game.world.world_generator import generate, ALL_TERRAINS

SEARCH: int = 12  # tiles searched around a spot for open cave
ENTRANCE_PLANTS: tuple[int, ...] = (ENTRANCE_SMALL, CAVE_ENTRANCE, ENTRANCE_LARGE)  # by size
MOUTH_RADIUS: tuple[int, ...] = (3, 5, 8)  # open space below each entrance size
POOL_FLAT: int = 2    # tiles of level shore around a pool
POOL_FADE: int = 12   # tiles over which the floor returns to its own depth
POOL_WATER, POOL_LAVA = 1, 2

def depth_field(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int) -> np.ndarray:
    # Meters below ground: broad slopes with small bumps
    c = active().caves
    broad = noise_layer(xs, ys, world_w, world_h, c.depth_size, seed + 1550, 2)
    share = np.clip((broad - 0.3) / 0.4, 0, 1)  # noise bunches up in the middle
    bumps = (noise_layer(xs, ys, world_w, world_h, 24, seed + 1560, 1) - 0.5) * 2 * c.bump_meters
    return c.min_depth + share * (c.max_depth - c.min_depth) + bumps

@lru_cache(maxsize=4096)
def pool_in(cell_x: int, cell_y: int, world_w: int, world_h: int,
            seed: int) -> tuple[int, int, int, float, int] | None:
    # Each cell has at most one pool: (x, y, radius, depth of its surface, kind)
    c = active().caves
    rng = random.Random(f"{seed} pool {cell_x} {cell_y}")
    radius = rng.randint(3, 7)
    margin = radius + POOL_FLAT + POOL_FADE  # keeps pools from disturbing each other
    x = cell_x * c.pool_spacing + rng.randint(margin, c.pool_spacing - margin)
    y = cell_y * c.pool_spacing + rng.randint(margin, c.pool_spacing - margin)
    depth = float(depth_field(np.array([x]), np.array([y]), world_w, world_h, seed)[0])
    if depth >= c.lava_depth and rng.random() < c.lava_pool_chance:
        return x, y, radius, depth, POOL_LAVA
    if rng.random() < c.water_pool_chance:
        return x, y, radius, depth, POOL_WATER
    return None

def _touching(xs: np.ndarray, ys: np.ndarray, spacing: int, world_w: int, world_h: int,
              reach: int) -> list[tuple[int, int]]:
    # Cells of size `spacing` that this area touches, plus `reach` tiles around it
    columns = range((int(xs.min()) - reach) // spacing, (int(xs.max()) + reach) // spacing + 1)
    rows = range((int(ys.min()) - reach) // spacing, (int(ys.max()) + reach) // spacing + 1)
    across, down = -(-world_w // spacing), -(-world_h // spacing)
    return [(cx % across, cy % down) for cy in rows for cx in columns]

@lru_cache(maxsize=4096)
def entrance_in(cell_x: int, cell_y: int, world_w: int, world_h: int,
                seed: int) -> tuple[int, int, int] | None:
    # Each cell has at most one entrance: (x, y, size 0-2)
    c = active().caves
    rng = random.Random(f"{seed} cave {cell_x} {cell_y}")
    if rng.random() > c.entrance_chance:
        return None
    size = rng.choices((0, 1, 2), weights=(6, 3, 1))[0]
    x = cell_x * c.entrance_spacing + rng.randrange(SEARCH, c.entrance_spacing - SEARCH)
    y = cell_y * c.entrance_spacing + rng.randrange(SEARCH, c.entrance_spacing - SEARCH)
    if x >= world_w or y >= world_h:
        return None
    # Move to the nearest open cave tile
    xs, ys = np.meshgrid(np.arange(x - SEARCH, x + SEARCH + 1), np.arange(y - SEARCH, y + SEARCH + 1))
    open_tiles = _tunnels(xs, ys, world_w, world_h, seed)[0]
    if not open_tiles.any():
        return None
    distance = np.where(open_tiles, np.hypot(xs - x, ys - y), np.inf)
    row, column = np.unravel_index(np.argmin(distance), distance.shape)
    x, y = int(xs[row, column]) % world_w, int(ys[row, column]) % world_h
    if depth_field(np.array([x]), np.array([y]), world_w, world_h, seed)[0] > c.entrance_max_depth:
        return None  # you start shallow and work your way down
    # It has to come up on dry, open ground
    xs, ys = np.meshgrid(np.arange(x - 1, x + 2), np.arange(y - 1, y + 2))
    ids, _, _, kinds, _, _ = generate(xs, ys, world_w, world_h, seed)
    ground = ALL_TERRAINS[int(ids[1, 1])]
    if kinds.any() or ground.get_solid() or ground.get_name() in WATER_NAMES + ("ice",):
        return None
    return x, y, size

def entrances_near(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int,
                   reach: int = 8) -> list[tuple[int, int, int]]:
    cells = _touching(xs, ys, active().caves.entrance_spacing, world_w, world_h, reach)
    found = [entrance_in(cx, cy, world_w, world_h, seed) for cx, cy in cells]
    return [spot for spot in found if spot]

def _tunnels(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
             seed: int) -> tuple[np.ndarray, np.ndarray]:
    # (open tiles, the middle of the open space)
    c = active().caves
    where = (xs, ys, world_w, world_h)
    # Tunnels follow the lines where noise is near 0.5, so they wind and join up
    first = np.abs(noise_layer(*where, c.tunnel_size, seed + 1500, 2) - 0.5)
    second = np.abs(noise_layer(*where, c.tunnel_size, seed + 1510, 2) - 0.5)
    chamber = noise_layer(*where, c.chamber_size, seed + 1520, 2)
    open_tiles = (first < c.tunnel_width) | (second < c.tunnel_width * 0.6) | (chamber > c.chamber_threshold)
    middle = (first < c.tunnel_width * 0.5) | (second < c.tunnel_width * 0.3) | (chamber > c.chamber_threshold + 0.04)
    return open_tiles, middle

def layout(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
           seed: int) -> tuple[np.ndarray, ...]:
    # (open, next to a wall, depth, pool kind, water depth). The minimap uses this too.
    open_tiles, middle = _tunnels(xs, ys, world_w, world_h, seed)
    depth = depth_field(xs, ys, world_w, world_h, seed)
    liquid = np.zeros(xs.shape, dtype=int)
    water = np.zeros(xs.shape)
    wobble = 0.85 + 0.3 * noise_layer(xs, ys, world_w, world_h, 16, seed + 1570, 1)
    spacing = active().caves.pool_spacing
    for cx, cy in _touching(xs, ys, spacing, world_w, world_h, 24):
        pool = pool_in(cx, cy, world_w, world_h, seed)
        if pool is None:
            continue
        x, y, radius, surface, kind = pool
        distance = np.hypot(wrapped(xs - x, world_w), wrapped(ys - y, world_h)) * wobble
        # Level the floor around the pool, so its surface is never above the shore
        blend = np.clip((radius + POOL_FLAT + POOL_FADE - distance) / POOL_FADE, 0, 1)
        depth = depth + (surface - depth) * blend
        open_tiles = open_tiles | (distance <= radius + POOL_FLAT)
        inside = distance < radius
        liquid = np.where(inside, kind, liquid)
        water = np.where(inside, 0.5 + 6 * (1 - distance / radius), water)

    for x, y, size in entrances_near(xs, ys, world_w, world_h, seed):
        mouth = np.hypot(wrapped(xs - x, world_w), wrapped(ys - y, world_h)) <= MOUTH_RADIUS[size]
        open_tiles = open_tiles | mouth
        liquid = np.where(mouth, 0, liquid)
    return open_tiles, open_tiles & ~middle, depth, liquid, water

def _place_entrances(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int,
                     plants: np.ndarray, exits: bool) -> np.ndarray:
    # Clears the tiles around each entrance and puts its marker on it
    for x, y, size in entrances_near(xs, ys, world_w, world_h, seed):
        dx, dy = wrapped(xs - x, world_w), wrapped(ys - y, world_h)
        # Big mouths cover more tiles above the spot you use
        clear = (np.abs(dx) <= size + 1) & (dy <= 1) & (dy >= -(size * 2 + 1))
        plants = np.where(clear, 0, plants)
        marker = CAVE_EXIT if exits else ENTRANCE_PLANTS[size]
        plants = np.where((dx == 0) & (dy == 0), marker, plants)
    return plants

def generate_surface(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
                     seed: int) -> tuple[np.ndarray, ...]:
    # The normal world, with cave entrances added
    ids, heights, plants, kinds, depths, ground = generate(xs, ys, world_w, world_h, seed)
    plants = _place_entrances(xs, ys, world_w, world_h, seed, plants, exits=False)
    return ids, heights, plants, kinds, depths, ground

def generate_caves(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int,
                   seed: int) -> tuple[np.ndarray, ...]:
    # Returns the same six layers as generate()
    c = active().caves
    open_tiles, edge, depth, liquid, water = layout(xs, ys, world_w, world_h, seed)
    rock = rock_types(xs, ys, world_w, world_h, seed, continentalness(xs, ys, world_w, world_h, seed))
    dry = open_tiles & (liquid == 0)
    roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1530)  # one number per tile

    ids = np.zeros(xs.shape, dtype=int)
    plants = np.zeros(xs.shape, dtype=int)
    unclaimed = np.ones(xs.shape, dtype=bool)
    for cave in CAVES:
        here = unclaimed & np.isin(rock, cave.rocks) & (depth >= cave.min_depth) & (depth < cave.max_depth)
        unclaimed &= ~here
        ids = np.where(here, np.where(open_tiles, ALL_TERRAINS.index(cave.floor), ALL_TERRAINS.index(cave.wall)), ids)
        low = 0.0
        for plant, share in cave.plants:
            plants = np.where(here & dry & (roll >= low) & (roll < low + share), plant, plants)
            low += share
    ids = np.where(liquid == POOL_WATER, ALL_TERRAINS.index(CAVE_WATER), ids)
    ids = np.where(liquid == POOL_LAVA, ALL_TERRAINS.index(CAVE_LAVA), ids)

    # Ore sits along the walls, far more often than on the surface
    ore_roll = _lattice(np.mod(xs, world_w), np.mod(ys, world_h), seed + 1540)
    for number, ore in enumerate(ORES):
        deposit = noise_layer(xs, ys, world_w, world_h, 24, seed + 1600 + number * 10, 2) > c.ore_threshold
        found = edge & dry & deposit & (depth >= ore.cave_depth) & np.isin(rock, ore.hosts)
        plants = np.where(found & (ore_roll < c.ore_share), ore.plant, plants)

    plants = _place_entrances(xs, ys, world_w, world_h, seed, plants, exits=True)
    kinds = np.where(liquid == POOL_WATER, LAKE_WATER, 0)
    level = np.floor(-depth / c.level_meters).astype(int)
    heights = np.where(open_tiles, level, level + WALL_RISE)  # walls cast shadows
    ground = np.where(open_tiles, -depth, np.nan)             # walls get no slope lighting
    return ids, heights, plants, kinds, np.where(liquid == POOL_WATER, np.round(water, 1), 0.0), ground