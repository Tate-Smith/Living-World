# How fast damaged land recovers, based on the climate where the damage is

import numpy as np
from game.world.elevation import elevation
from game.world.climate import temperature
from game.world.rainfall import rainfall
from game.config.simulation import SIM

REGION_TILES = 128     # tiles that share one climate value
SEASON_STEPS = 16      # how often per year the values are recalculated
LOCAL_RANGE = 64       # tiles around you where live wetness is used
WET_RAINFALL = SIM.recovery.wet_rainfall

class RegionalGrowth:
    def __init__(self, world_w: int, world_h: int, seed: int):
        self._width: int = world_w
        self._height: int = world_h
        self._seed: int = seed
        self._climate: dict[tuple[int, int], tuple[float, float]] = {}  # region -> (temp, moisture)
        self._season_step: int = -1

    def _region(self, x: int, y: int):
        return (x % self._width) // REGION_TILES, (y % self._height) // REGION_TILES

    def prepare(self, spots: list[tuple[int, int]], season: float):
        # Works out all missing regions in one go, which is much faster
        step = int(season * SEASON_STEPS) % SEASON_STEPS
        if step != self._season_step:
            self._season_step = step
            self._climate.clear()

        missing = list({self._region(x, y) for x, y in spots} - set(self._climate))
        if not missing:
            return
        half = REGION_TILES // 2  # sample the middle of each region
        xs = np.array([rx * REGION_TILES + half for rx, _ in missing])
        ys = np.array([ry * REGION_TILES + half for _, ry in missing])
        where = (xs, ys, self._width, self._height, self._seed)
        step_season = step / SEASON_STEPS
        temps = temperature(*where, elevation(*where), step_season)
        rains = rainfall(*where, step_season)
        for region, temp, rain in zip(missing, temps, rains):
            self._climate[region] = (float(temp), min(1.0, float(rain) / WET_RAINFALL))

    def rate(self, x: int, y: int, player_x: float, player_y: float, wetness: float):
        # "Growth seconds" per real second. 0 means frozen.
        region = self._region(x, y)
        if region not in self._climate:
            self.prepare([(x, y)], self._season_step / SEASON_STEPS)
        temp, moisture = self._climate[region]
        if temp < 0:
            return 0.0
        # Shortest distance from you on the wrapping world
        dx = (x - player_x + self._width / 2) % self._width - self._width / 2
        dy = (y - player_y + self._height / 2) % self._height - self._height / 2
        if max(abs(dx), abs(dy)) <= LOCAL_RANGE:
            moisture = wetness  # recent rain matters here
        return 0.5 + moisture