# What the water on a tile is like. Currents, tides and temperature can build on this.

from dataclasses import dataclass
import numpy as np
from game.config.game import GAME
from game.config.world import active
from game.content.terrain import Terrain, WATER, DEEP_WATER, LAKE, RIVER

NO_WATER, OCEAN, LAKE_WATER, RIVER_WATER = range(4)
KIND_NAMES: tuple[str, ...] = ("none", "ocean", "lake", "river")

@dataclass(frozen=True)
class WaterInfo:
    kind: int
    depth: float   # meters
    frozen: bool

    def name(self) -> str:
        return KIND_NAMES[self.kind]

    def is_deep(self) -> bool:
        return self.depth >= GAME.water.shallow_depth

def water_layers(ids: np.ndarray, elev: np.ndarray, level: np.ndarray,
                 terrains: list[Terrain]) -> tuple[np.ndarray, np.ndarray]:
    # (kind, depth) for each tile. Call BEFORE water is turned into ice,
    # so frozen tiles still remember what's underneath.
    masks = [np.isin(ids, [terrains.index(WATER), terrains.index(DEEP_WATER)]),
             ids == terrains.index(LAKE),
             ids == terrains.index(RIVER)]
    kinds = np.select(masks, [OCEAN, LAKE_WATER, RIVER_WATER], NO_WATER)
    # Ocean depth is below sea level, lake depth is below its surface,
    # and rivers have one set depth for now
    depths = np.select(masks, [-elev, level - elev, np.full(elev.shape, active().water.river_depth)], 0.0)
    depths = np.where(kinds != NO_WATER, np.maximum(depths, 0.1), 0.0)
    return kinds, np.round(depths, 1)