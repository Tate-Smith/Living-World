# Water: watersheds, rivers and lakes. Water travels across the whole world, so
# it's worked out once on a coarse map, and chunks then read from that map.

import heapq
from functools import lru_cache
import numpy as np
from game.world.elevation import elevation
from game.world.climate import temperature
from game.world.rainfall import rainfall

GRID = 1024         # the water map is GRID x GRID cells
RIVER_FLOW = 30000  # flow needed to form a river. Lower = more rivers.

def neighbors(i: int):
    # The 8 cells around cell i, wrapping at the edges. Cells are numbered
    # row by row, so cell = row * GRID + column.
    y, x = divmod(i, GRID)
    up, down = (y - 1) % GRID * GRID, (y + 1) % GRID * GRID
    left, right, row = (x - 1) % GRID, (x + 1) % GRID, y * GRID
    return (row + left, row + right, up + x, down + x,
            up + left, up + right, down + left, down + right)

def find_ocean(height: list):
    # Big connected areas below sea level are ocean. Small ones are inland pits.
    ocean = [False] * len(height)
    seen = [False] * len(height)
    for start in range(len(height)):
        if seen[start] or height[start] > 0:
            continue
        seen[start] = True
        region = [start]
        for i in region:  # the list grows while we walk through it
            for n in neighbors(i):
                if not seen[n] and height[n] <= 0:
                    seen[n] = True
                    region.append(n)
        if len(region) > 2000:
            for i in region:
                ocean[i] = True
    return ocean

def flood(height: list, ocean: list):
    # "Priority flood": starting at the ocean, work uphill, always taking the
    # lowest cell next. Pits get filled up to the point where they'd overflow.
    filled = height[:]
    seen = ocean[:]
    basin = [-1] * len(height)  # which pit a cell belongs to, -1 = none
    basins = []                 # list of cells in each pit
    order = []                  # land cells from lowest to highest water level
    queue = [(0.0, i) for i in range(len(height)) if ocean[i]]
    heapq.heapify(queue)
    while queue:
        level, i = heapq.heappop(queue)
        if not ocean[i]:
            order.append(i)
        for n in neighbors(i):
            if seen[n]:
                continue
            seen[n] = True
            if height[n] <= level:         # lower than the way out: it's in a pit
                filled[n] = level + 0.001  # tiny slope so water still drains
                if basin[i] == -1:
                    basin[n] = len(basins)
                    basins.append([n])
                else:
                    basin[n] = basin[i]
                    basins[basin[i]].append(n)
            heapq.heappush(queue, (filled[n], n))
    return filled, basin, basins, order

@lru_cache
def water_map(world_w: int, world_h: int, seed: int):
    print("Calculating rivers and lakes...")
    xs, ys = np.meshgrid(np.arange(GRID) * world_w // GRID,
                         np.arange(GRID) * world_h // GRID)
    elev = elevation(xs, ys, world_w, world_h, seed)
    rain = rainfall(xs, ys, world_w, world_h, seed)
    temp = temperature(xs, ys, world_w, world_h, seed, elev)

    # Warm places lose more water. What's left over runs off.
    evaporation = 150 + 20 * np.maximum(temp, 0)
    runoff = np.maximum(rain - evaporation, 0.1 * rain).ravel().tolist()
    lake_loss = np.maximum(1.5 * evaporation - rain, 50).ravel().tolist()

    height = elev.ravel().tolist()
    ocean = find_ocean(height)
    filled, basin, basins, order = flood(height, ocean)

    flow = runoff[:]                  # water passing through each cell
    receiver = [-1] * len(height)     # the cell each one drains into
    level = [-1e9] * len(height)      # lake surface height, -1e9 = no lake
    exits = {}                        # pit number -> its overflow cell
    for i in order:
        if basin[i] != -1:
            exits.setdefault(basin[i], i)

    # Go from high to low, passing each cell's water downhill
    for i in reversed(order):
        out = flow[i]
        b = basin[i]
        if b != -1 and exits[b] == i:
            # The pit's water has all arrived. Does it fill up?
            cells = basins[b]
            demand = sum(lake_loss[c] for c in cells)  # evaporation if full
            full = min(1.0, flow[i] / demand)
            count = int(full * len(cells))
            if count >= 8:             # skip tiny puddles
                cells = sorted(cells, key=height.__getitem__)[:count]
                surface = filled[i] if full == 1.0 else height[cells[-1]]
                for c in cells:
                    level[c] = surface
            out = max(flow[i] - demand, 0)  # only the extra overflows
        # Drain into whichever neighbor is steepest downhill
        drops = [((filled[i] - filled[n]) / (1.0 if k < 4 else 1.414), n)
                 for k, n in enumerate(neighbors(i))]
        steepest, n = max(drops)
        if steepest > 0:
            receiver[i] = n
            if not ocean[n]:
                flow[n] += out

    shape = (GRID, GRID)
    return {
        "flow": np.where(ocean, 0, flow).reshape(shape),
        "receiver": np.array(receiver).reshape(shape),
        "level": np.array(level).reshape(shape),
        "ocean": np.array(ocean).reshape(shape),
    }

def sample(grid: np.ndarray, gx: np.ndarray, gy: np.ndarray):
    # Smoothly blends the four coarse cells around each position
    x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
    tx, ty = gx - x0, gy - y0
    x0, y0, x1, y1 = x0 % GRID, y0 % GRID, (x0 + 1) % GRID, (y0 + 1) % GRID
    top = grid[y0, x0] * (1 - tx) + grid[y0, x1] * tx
    bottom = grid[y1, x0] * (1 - tx) + grid[y1, x1] * tx
    return top * (1 - ty) + bottom * ty