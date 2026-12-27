import numpy as np
from game.world.noise import periodic_noise, fractal_noise, IntArray
from game.world.cache import remember

@remember
def continentalness(xs: IntArray, ys: IntArray, world_w: int, world_h: int, seed: int):
    # Low = ocean basin, high = continent. Bigger worlds get more octaves.
    octaves: int = max(1, int(np.log2(world_w / 128)) + 1)
    return fractal_noise(xs, ys, world_w, world_h, 8, seed, octaves)