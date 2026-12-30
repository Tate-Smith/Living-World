# Prints a fingerprint of generated terrain, to prove a change didn't alter worlds
import hashlib
import random

import numpy as np

from game.core.settings import CHUNK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.world.geology import make_volcanoes
from game.world.overview import overview
from game.world.world_generator import generate

SEEDS: tuple[int, ...] = (42, 7)
RANDOM_CHUNKS: int = 40

def chunk_list(seed: int) -> list[tuple[int, int]]:
    across, down = WORLD_WIDTH // CHUNK_SIZE, WORLD_HEIGHT // CHUNK_SIZE
    rng = random.Random(1)  # always picks the same chunks
    chunks = [(0, 0), (across - 1, down - 1)]  # both sides of the world seam
    chunks += [(rng.randrange(across), rng.randrange(down)) for _ in range(RANDOM_CHUNKS)]
    # Volcanoes use their own settings, so make sure they're sampled
    chunks += [(int(x) // CHUNK_SIZE, int(y) // CHUNK_SIZE) for x, y, _, _ in make_volcanoes(WORLD_WIDTH, WORLD_HEIGHT, seed)]
    return chunks

def fingerprint(seed: int) -> str:
    digest = hashlib.sha256()
    for cx, cy in chunk_list(seed):
        x0, y0 = cx * CHUNK_SIZE, cy * CHUNK_SIZE
        xs, ys = np.meshgrid(np.arange(x0 - 1, x0 + CHUNK_SIZE + 1),
                             np.arange(y0 - 1, y0 + CHUNK_SIZE + 1))
        for layer in generate(xs, ys, WORLD_WIDTH, WORLD_HEIGHT, seed):
            digest.update(np.asarray(layer, dtype=np.int64).tobytes())
    digest.update(overview(WORLD_WIDTH, WORLD_HEIGHT, seed, 128).tobytes())
    return digest.hexdigest()[:16]

if __name__ == "__main__":
    for world_seed in SEEDS:
        print(world_seed, fingerprint(world_seed))