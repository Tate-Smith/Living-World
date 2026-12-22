# Puts the layers together: land from elevation.py, then water on top.

import numpy as np
from game.world.elevation import elevation, terrain_ids, TERRAINS, LEVEL_METERS
from game.world.rivers import river_tiles, lake_levels, inland
from game.world.terrain import DEEP_WATER, WATER, SAND, VOLCANIC, LAVA, LAKE, RIVER, ICE
from game.world.climate import temperature

# The elevation terrains, plus the two kinds of fresh water
ALL_TERRAINS = TERRAINS + [LAKE, RIVER, ICE]
FREEZING = -4  # C

def generate(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # What the Map needs for each tile: a terrain id and a ledge level
    where = (xs, ys, world_w, world_h, seed)
    elev = elevation(*where)
    ids = terrain_ids(elev, *where)

    # Low ground far from the ocean isn't sea. It's dry unless a lake fills it.
    ids = np.where((elev <= 0) & inland(*where), ALL_TERRAINS.index(SAND), ids)

    volcanic = (ids == ALL_TERRAINS.index(VOLCANIC)) | (ids == ALL_TERRAINS.index(LAVA))
    river = river_tiles(*where) & ((elev > 0) | inland(*where)) & (ids != ALL_TERRAINS.index(LAVA))
    ids = np.where(river, ALL_TERRAINS.index(RIVER), ids)

    level = lake_levels(*where)
    lake = (elev < level) & ~volcanic
    ids = np.where(lake, ALL_TERRAINS.index(LAKE), ids)

    # elev is still the ground (the lake bed). The surface is what you walk on.
    surface = np.where(lake, level, elev)
    water = np.isin(ids, [ALL_TERRAINS.index(t) for t in (DEEP_WATER, WATER, LAKE, RIVER)])
    cold = temperature(*where, surface) < FREEZING
    ids = np.where(water & cold, ALL_TERRAINS.index(ICE), ids)
    heights = (np.maximum(surface, 0) // LEVEL_METERS).astype(int)
    return ids, heights