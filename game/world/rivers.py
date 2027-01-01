# Turns the coarse water map into tile-sized rivers and lake shores.

import numpy as np
from game.world.geology import noise_layer, wrapped
from game.world.hydrology import GRID, water_map, sample
from game.config.world import active

def river_tiles(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    w = active().water
    # True where a tile is in a river. Meant for small areas such as one chunk.
    water = water_map(world_w, world_h, seed)
    cell_w, cell_h = world_w / GRID, world_h / GRID
    result = np.zeros(xs.shape, dtype=bool)

    # Bend the coordinates with noise so rivers meander
    px = xs + (noise_layer(xs, ys, world_w, world_h, 48, seed + 950, 2) - 0.5) * 16
    py = ys + (noise_layer(xs, ys, world_w, world_h, 48, seed + 960, 2) - 0.5) * 16

    # Only look at coarse cells near these tiles
    columns = np.arange(int((xs.min() - 24) // cell_w), int((xs.max() + 24) // cell_w) + 1) % GRID
    rows = np.arange(int((ys.min() - 24) // cell_h), int((ys.max() + 24) // cell_h) + 1) % GRID
    for row in rows:
        for col in columns:
            flow, target = water["flow"][row, col], water["receiver"][row, col]
            if flow < w.river_flow or target < 0:
                continue
            # A river piece is a line from this cell to the one it drains into
            ax, ay = col * cell_w, row * cell_h
            ty, tx = divmod(int(target), GRID)
            dx = wrapped(tx * cell_w - ax, world_w)
            dy = wrapped(ty * cell_h - ay, world_h)
            rx, ry = wrapped(px - ax, world_w), wrapped(py - ay, world_h)
            along = np.clip((rx * dx + ry * dy) / (dx * dx + dy * dy), 0, 1)
            distance = np.hypot(rx - along * dx, ry - along * dy)
            half_width = min(w.river_max_half_width, 1.2 * np.sqrt(flow / w.river_flow))  # more water = wider
            result |= distance <= half_width
    return result

def lake_levels(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # Lake surface height near each tile (-1e9 where there's no lake)
    water = water_map(world_w, world_h, seed)
    gx, gy = np.mod(xs, world_w) * GRID / world_w, np.mod(ys, world_h) * GRID / world_h
    x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
    level = np.full(xs.shape, -1e9)
    for dx in (0, 1):
        for dy in (0, 1):
            level = np.maximum(level, water["level"][(y0 + dy) % GRID, (x0 + dx) % GRID])
    return level

def lake_rim(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int) -> np.ndarray:
    # The highest lake surface one coarse cell further out than lake_levels looks
    water = water_map(world_w, world_h, seed)
    gx, gy = np.mod(xs, world_w) * GRID / world_w, np.mod(ys, world_h) * GRID / world_h
    x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
    rim = np.full(xs.shape, -1e9)
    for dx in range(-1, 3):
        for dy in range(-1, 3):
            rim = np.maximum(rim, water["level"][(y0 + dy) % GRID, (x0 + dx) % GRID])
    return rim

def inland(xs: np.ndarray, ys: np.ndarray, world_w: int, world_h: int, seed: int):
    # True where there's no ocean nearby
    water = water_map(world_w, world_h, seed)
    gx, gy = np.mod(xs, world_w) * GRID / world_w, np.mod(ys, world_h) * GRID / world_h
    return sample(water["ocean"].astype(float), gx, gy) == 0