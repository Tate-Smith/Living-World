# Soil: how deep, wet and fertile the ground is. Each value is 0 to 1.

import numpy as np
from game.world.continents import continentalness
from game.world.geology import rock_types
from game.world.hydrology import GRID, RIVER_FLOW, water_map, sample

# Fertility of each rock: sandstone, limestone, granite, metamorphic, basalt
ROCK_FERTILITY = np.array([0.45, 0.70, 0.40, 0.45, 0.85])

def near_water(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # 1 beside a river or lake, fading to 0 about one coarse cell away
    water = water_map(world_w, world_h, seed)
    wet = ((water["flow"] >= RIVER_FLOW) | (water["level"] > -1e8)).astype(float)
    return sample(wet, np.mod(xs, world_w) * GRID / world_w,
                  np.mod(ys, world_h) * GRID / world_h)

def soil(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int, elev: np.ndarray, temp: np.ndarray, rain: np.ndarray):
    # xs must be a grid at least 2 x 2, so slope can be measured
    spacing = abs(xs[0, 1] - xs[0, 0])
    down, across = np.gradient(elev, spacing)
    slope = np.hypot(down, across)  # meters of height per tile

    water = near_water(xs, ys, world_w, world_h, seed)
    rock = rock_types(xs, ys, world_w, world_h, seed,
                      continentalness(xs, ys, world_w, world_h, seed))

    depth = np.clip(1 - slope / 25, 0, 1)  # steep slopes lose their soil
    # Heat dries the ground, so hot places need more rain to stay moist
    moisture = rain / (300 + 40 * np.maximum(temp, 0)) / 1.5
    moisture = np.clip(moisture + 0.35 * water, 0, 1)
    # Good rock and deep soil help. Very heavy rain washes nutrients out.
    fertility = ROCK_FERTILITY[rock] * (0.4 + 0.6 * depth) + 0.2 * water
    fertility = np.clip(fertility - np.clip((rain - 1800) / 3000, 0, 0.3), 0, 1)

    return {"depth": depth, "moisture": moisture, "fertility": fertility, "water": water}