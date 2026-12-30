# A zoomed-out color picture of the whole world, for the minimap

import numpy as np
from game.world.elevation import elevation, terrain_ids
from game.world.climate import temperature
from game.world.hydrology import GRID, water_map
from game.world.geology import volcano_distance
from game.world.world_generator import apply_biomes, ALL_TERRAINS
from game.content.terrain import SAND, LAKE, ICE
from game.config.world import active

def overview(world_w: int, world_h: int, seed: int, size: int):
    # Returns a (size, size, 3) array of colors, one sample per pixel
    xs, ys = np.meshgrid(np.arange(size) * world_w // size, np.arange(size) * world_h // size)
    where = (xs, ys, world_w, world_h, seed)
    elev = elevation(*where)

    # Look up each pixel's cell in the coarse water map
    water = water_map(world_w, world_h, seed)
    gx, gy = xs * GRID // world_w, ys * GRID // world_h
    ocean = water["ocean"][gy, gx]
    level = water["level"][gy, gx]
    lake = (level > elev) & (volcano_distance(*where) >= 0.5)
    river = water["flow"][gy, gx] >= active().water.river_flow

    ids = terrain_ids(elev, *where)
    ids = np.where((elev <= 0) & ~ocean, ALL_TERRAINS.index(SAND), ids)  # dry pits
    ids, _ = apply_biomes(ids, elev, *where)

    ids = np.where(lake | river, ALL_TERRAINS.index(LAKE), ids)
    surface = np.where(lake, level, elev)
    cold = temperature(*where, surface) < active().water.freezing
    ids = np.where((ocean | lake | river) & cold, ALL_TERRAINS.index(ICE), ids)

    colors = np.array([t.get_color() for t in ALL_TERRAINS])[ids]
    # Hillshading, so mountains stand out
    slope = elev - np.roll(elev, (1, 1), axis=(0, 1))
    shade = np.where(elev > 0, np.clip(1 + slope / 600, 0.6, 1.35), 1.0)
    return np.clip(colors * shade[..., None], 0, 255).astype(np.uint8)