# Puts the layers together: land, then water and ice, then biomes and plants

import numpy as np
from game.world.elevation import elevation, terrain_ids, TERRAINS
from game.world.climate import temperature
from game.world.rainfall import rainfall
from game.world.rivers import river_tiles, lake_levels, inland, lake_rim
from game.world.soil import soil
from game.world.plants import place_plants
from game.world.geology import noise_layer, volcano_distance
from game.content.biomes import classify, BIOMES, BIOME_NAMES
from game.content.terrain import DEEP_WATER, WATER, SAND, GRASS, HIGHLAND, VOLCANIC, LAVA, LAKE, RIVER, ICE
from game.world.minerals import place_minerals
from game.config.world import active
from game.world.water import water_layers
from game.content.floors import FLOOR_TERRAINS
from game.content.caves import CAVE_TERRAINS

# The ground for each biome, in the same order as BIOME_NAMES
BIOME_GROUND = [b.get_ground() for b in BIOMES]
FIRST_BIOME = len(TERRAINS) + 3  # they go after lake, river and ice
# Saves and images use these positions, so add new groups at the end
ALL_TERRAINS = TERRAINS + [LAKE, RIVER, ICE] + BIOME_GROUND + FLOOR_TERRAINS + CAVE_TERRAINS

def ragged_biome(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, temp: np.ndarray, ground: dict):
    # Nudges temperature and moisture with noise, so borders aren't straight
    where = (xs, ys, world_w, world_h)
    warmth = (noise_layer(*where, 256, seed + 1200, 4) - 0.5) * 12
    damp = (noise_layer(*where, 256, seed + 1210, 4) - 0.5) * 0.4
    nudged = dict(ground, moisture=np.clip(ground["moisture"] + damp, 0, 1))
    return classify(temp + warmth, nudged)

def apply_biomes(ids: np.ndarray, elev: np.ndarray, xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # Swaps plain ground for biome ground. Returns (ids, plant ids).
    where = (xs, ys, world_w, world_h, seed)
    temp = temperature(*where, elev)
    ground = soil(*where, elev, temp, rainfall(*where))
    biome = ragged_biome(*where, temp, ground)

    # Only open ground changes. Beaches, rock, water and lava stay as they are.
    open_ground = np.isin(ids, [ALL_TERRAINS.index(GRASS), ALL_TERRAINS.index(HIGHLAND)])
    open_ground |= (elev <= 0) & (ids == ALL_TERRAINS.index(SAND))  # dry inland pits
    ids = np.where(open_ground, FIRST_BIOME + biome, ids)

    plants = place_plants(*where, biome, ground["fertility"], BIOMES)
    return ids, np.where(open_ground, plants, 0)

def generate(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # What the Map needs for each tile: terrain id, ledge level and plant id
    where = (xs, ys, world_w, world_h, seed)
    elev = elevation(*where)
    level, rim = lake_levels(*where), lake_rim(*where)
    # Water must never sit above what's next to it. Where two lake heights meet,
    # the lower one stays land, and any low ground beside a lake is built up.
    cones = (volcano_distance(*where) < 0.5) & (elev > 8)
    lake = (elev < level) & (level >= rim - 0.01) & ~cones
    elev = np.where(~lake & ~cones & (elev < rim), rim, elev)
    ids = terrain_ids(elev, *where)

    # Low ground far from the ocean isn't sea. It's dry unless a lake fills it.
    ids = np.where((elev <= 0) & inland(*where), ALL_TERRAINS.index(SAND), ids)

    volcanic = (ids == ALL_TERRAINS.index(VOLCANIC)) | (ids == ALL_TERRAINS.index(LAVA))
    river = river_tiles(*where) & ((elev > 0) | inland(*where)) & (ids != ALL_TERRAINS.index(LAVA))
    ids = np.where(river, ALL_TERRAINS.index(RIVER), ids)

    lake = lake & ~volcanic
    ids = np.where(lake, ALL_TERRAINS.index(LAKE), ids)
    surface = np.where(lake, level, elev)

    kinds, depths = water_layers(ids, elev, level, ALL_TERRAINS)  # before freezing
    water = np.isin(ids, [ALL_TERRAINS.index(t) for t in (DEEP_WATER, WATER, LAKE, RIVER)])
    cold = temperature(*where, surface) < active().water.freezing
    ids = np.where(water & cold, ALL_TERRAINS.index(ICE), ids)

    ids, plants = apply_biomes(ids, elev, *where)
    plants = place_minerals(*where, ids, plants, ALL_TERRAINS)
    ground = np.maximum(surface, 0)  # meters; the sea's surface counts as 0
    heights = (ground // active().elevation.level_meters).astype(int)
    return ids, heights, plants, kinds, depths, ground

def biome_info(x: int, y: int, world_w: int, world_h: int, seed: int):
    # (biome name, moisture, fertility) for one tile, for the debug overlay
    xs, ys = np.meshgrid(np.arange(x - 1, x + 2), np.arange(y - 1, y + 2))
    where = (xs, ys, world_w, world_h, seed)
    elev = elevation(*where)
    temp = temperature(*where, elev)
    ground = soil(*where, elev, temp, rainfall(*where))
    biome = ragged_biome(*where, temp, ground)
    return BIOME_NAMES[biome[1, 1]], ground["moisture"][1, 1], ground["fertility"][1, 1]