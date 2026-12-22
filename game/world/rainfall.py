# Rain: winds carry moisture from the sea over the land.
# This depends on far-away places, so it's calculated once on a coarse map.

from functools import lru_cache
import numpy as np
from game.world.elevation import elevation
from game.world.climate import band_angle

GRID = 512  # the coarse map is GRID x GRID cells

def blow(elev: np.ndarray):
    # Moves air from left to right across every row at once.
    # Returns (moisture in the air, rain forced out by rising ground).
    air = np.full(GRID, 0.5)   # moisture carried by each row's air, 0 to 1
    moisture = np.zeros(elev.shape)
    lifted = np.zeros(elev.shape)
    previous = np.maximum(elev[:, -1], 0)

    # Two laps: the first gets the air going, so there's no seam
    for step in range(2 * GRID):
        col = step % GRID
        ground = np.maximum(elev[:, col], 0)
        sea = elev[:, col] <= 0
        rise = np.maximum(ground - previous, 0)

        forced = air * np.clip(rise * 0.0006, 0, 0.5)  # climbing air drops water
        forced[sea] = 0
        air = np.where(sea, air + (1 - air) * 0.08,    # sea adds moisture
                       air * 0.988 - forced)           # land slowly removes it
        moisture[:, col] = air
        lifted[:, col] = forced
        previous = ground
    return moisture, lifted

@lru_cache
def moisture_map(world_w: int, world_h: int, seed: int):
    # Water available for rain in each coarse cell, before the band effect
    xs, ys = np.meshgrid(np.arange(GRID) * world_w // GRID,
                         np.arange(GRID) * world_h // GRID)
    elev = elevation(xs, ys, world_w, world_h, seed)

    # Wind direction alternates between bands, so work out both directions
    east, east_lift = blow(elev)
    west, west_lift = [a[:, ::-1] for a in blow(elev[:, ::-1])]

    # 1 = wind blows east, 0 = wind blows west, with a smooth change between
    angle = band_angle(ys, world_h, 0.0)
    share = np.clip(0.5 + 1.5 * np.cos(2 * angle), 0, 1)
    moisture = east * share + west * (1 - share)
    lifted = east_lift * share + west_lift * (1 - share)

    supply = 150 + 1400 * moisture + 3000 * lifted  # mm per year
    # Blur up and down, because each row was calculated on its own
    for shift in (1, 2, 4, 8):
        supply = (supply + np.roll(supply, shift, 0) + np.roll(supply, -shift, 0)) / 3
    return supply

def rainfall(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, season: float = 0.0):
    # Rainfall in mm per year, as it would be if this season lasted all year
    grid = moisture_map(world_w, world_h, seed)

    # Blend the four nearest coarse cells, wrapping at the edges
    gx, gy = np.mod(xs, world_w) * GRID / world_w, np.mod(ys, world_h) * GRID / world_h
    x0, y0 = gx.astype(int) % GRID, gy.astype(int) % GRID
    x1, y1 = (x0 + 1) % GRID, (y0 + 1) % GRID
    tx, ty = gx % 1, gy % 1
    top = grid[y0, x0] * (1 - tx) + grid[y0, x1] * tx
    bottom = grid[y1, x0] * (1 - tx) + grid[y1, x1] * tx
    supply = top * (1 - ty) + bottom * ty

    # Wet warm band, dry belts beside it, wetter again, then dry cold band
    band = 0.8 + 0.5 * np.cos(3 * band_angle(ys, world_h, season))
    return supply * band