# Temperature: one warm band and one cold band running east to west.

import numpy as np
from game.world.geology import noise_layer

WARMEST = 30.0       # °C at sea level in the middle of the warm band
COLDEST = -8.0       # °C at sea level in the middle of the cold band
COOLING = 6.5        # °C lost per 1000 m of height
SEASON_SHIFT = 0.07  # how far the bands move, as a fraction of world height

def band_angle(ys: np.ndarray, world_h: int, season: float):
    # Where a tile sits between the bands, as an angle: 0 = middle of the warm
    # band, pi = middle of the cold band. It goes full circle, so it wraps.
    # season runs from 0 to 1: 0 spring, 0.25 summer, 0.5 autumn, 0.75 winter.
    # ("summer" means summer in the upper half of the map)
    shift = SEASON_SHIFT * np.sin(2 * np.pi * season)
    return 2 * np.pi * (ys / world_h - 0.5 + shift)

def temperature(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, elev: np.ndarray, season: float = 0.0):
    # °C at each tile
    middle, swing = (WARMEST + COLDEST) / 2, (WARMEST - COLDEST) / 2
    band = middle + swing * np.cos(band_angle(ys, world_h, season))
    # Noise so the bands have uneven edges
    wiggle = (noise_layer(xs, ys, world_w, world_h, 1024, seed + 900, 4) - 0.5) * 10
    height = np.maximum(elev, 0)  # only height above sea level cools
    return band + wiggle - COOLING * height / 1000