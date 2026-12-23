# Builds elevation (meters above sea level) from continentalness and geology,
# then picks terrain and ledge height from that elevation.

import numpy as np
from functools import lru_cache
from game.world.continents import continentalness
from game.world.geology import noise_layer, boundaries, province, add_volcanoes, volcano_distance, make_volcanoes
from game.world.terrain import DEEP_WATER, WATER, SAND, GRASS, HIGHLAND, ROCK,SNOW, VOLCANIC, LAVA
from game.world.climate import temperature

# The first seven go from lowest to highest. The last two are for volcanoes.
TERRAINS = [DEEP_WATER, WATER, SAND, GRASS, HIGHLAND, ROCK, SNOW, VOLCANIC, LAVA]
# Elevation (m) where each terrain from WATER to SNOW begins
LIMITS = [-200, 0, 8, 600, 1400]

# Each continentalness value on top maps to the elevation below it
CONTINENT_POINTS = [0.0, 0.40, 0.46, 0.52, 0.535, 0.60, 1.0]
ELEVATION_POINTS = [-4000, -3000, -200, 0, 8, 150, 500]

LEVEL_METERS = 50  # meters of elevation per ledge level

def ground(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    c = continentalness(xs, ys, world_w, world_h, seed)

    # 1. Base shape: ocean basins, shelf, coastal plains, low interior
    base = np.interp(c, CONTINENT_POINTS, ELEVATION_POINTS)
    # 0 at the coast, 1 further inland, so features don't move the coastline
    inland = np.clip((c - 0.535) / 0.04, 0, 1)

    # 2. Hills: harder bedrock stands up in rougher hills
    detail = noise_layer(xs, ys, world_w, world_h, 128, seed + 100, 4)
    hardness = province(xs, ys, world_w, world_h, seed)
    hills = (detail - 0.5) * 600 * hardness

    # 3. Mountains rise where plates collide. crag adds peaks and side ridges.
    uplift, rift = boundaries(xs, ys, world_w, world_h, seed)
    k = noise_layer(xs, ys, world_w, world_h, 256, seed + 600, 4)
    crag = np.clip(1 - np.abs(k - 0.5) * 5, 0, 1)
    mountains = uplift * (1500 + 2000 * crag)

    # 4. Rift valleys sink where plates pull apart
    valleys = rift * 250

    # 5. Plateaus: flat raised regions with cliffs and some ramps
    p = noise_layer(xs, ys, world_w, world_h, 2048, seed + 400, 3)
    g = noise_layer(xs, ys, world_w, world_h, 128, seed + 500, 2)
    gentle = np.clip((g - 0.45) / 0.15, 0, 1)
    cliff = np.clip((p - 0.60) / 0.006 + 0.5, 0, 1)
    ramp = np.clip((p - 0.60) / 0.16 + 0.5, 0, 1)
    plateaus = (cliff + (ramp - cliff) * gentle) * 600

    elev = base + (hills + mountains - valleys + plateaus) * inland

    # Small mounds, one or two ledge levels high. They only go up, so they
    # don't create new ponds, and they stay away from the coastline.
    mounds = noise_layer(xs, ys, world_w, world_h, 32, seed + 150, 2)
    away_from_coast = np.clip((c - 0.535) / 0.01, 0, 1)
    elev = elev + np.clip(mounds - 0.45, 0, 1) * 300 * away_from_coast

    return elev

@lru_cache
def volcano_peaks(world_w: int, world_h: int, seed: int):
    # One rim height per volcano, worked out once
    peaks = []
    for x, y, _, in_sea in make_volcanoes(world_w, world_h, seed):
        below = ground(np.array([x]), np.array([y]), world_w, world_h, seed)[0]
        peak = 900 if in_sea else below + 1500
        # Land in the middle of a ledge level, so rounding can't cause bumps
        peaks.append(peak // LEVEL_METERS * LEVEL_METERS + LEVEL_METERS / 2)
    return peaks

def elevation(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # 6. Volcanoes go on last, so their shape isn't flattened near coasts
    elev = ground(xs, ys, world_w, world_h, seed)
    peaks = volcano_peaks(world_w, world_h, seed)
    return add_volcanoes(elev, xs, ys, world_w, world_h, seed, peaks)

def terrain_ids(elev: np.ndarray, xs: np.ndarray, ys: np.ndarray, world_w: int,
                world_h: int, seed: int):
    # Position in TERRAINS for each tile
    ids = np.digitize(elev, LIMITS)
    # Snow depends on the average temperature
    cold = temperature(xs, ys, world_w, world_h, seed, elev) < -3
    ids = np.where(cold & (elev > 0), TERRAINS.index(SNOW), ids)

    q = volcano_distance(xs, ys, world_w, world_h, seed)
    ids = np.where((q < 0.5) & (elev > 8), TERRAINS.index(VOLCANIC), ids)  # dark slopes
    return np.where((q < 0.07) & (elev > 8), TERRAINS.index(LAVA), ids)    # crater lava

def generate(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # What the Map needs for each tile: a terrain id and a ledge level
    elev = elevation(xs, ys, world_w, world_h, seed)
    ids = terrain_ids(elev, xs, ys, world_w, world_h, seed)
    heights = (np.maximum(elev, 0) // LEVEL_METERS).astype(int)
    return ids, heights