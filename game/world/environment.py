# How weather changes the land over time: snow cover, floods and recovery

import math
from game.world.weather_system import WeatherSystem, shortest
from game.world.world import World

MELT_SECONDS = 12000  # higher = slower melting
MAX_PATCHES = 40

class SnowPatch:
    # A round area where snow has settled
    def __init__(self, x: float, y: float, radius: float):
        self._x, self._y, self._radius = x, y, radius
        self._depth = 0.0  # 0 to 1

    def get_area(self):
        return self._x, self._y, self._radius, self._depth

    def get_depth(self):
        return self._depth

    def add(self, amount: float, limit: float = 1.0):
        if amount > 0:  # snow piles up only as deep as this storm can manage
            self._depth = max(self._depth, min(limit, self._depth + amount))
        else:           # melting
            self._depth = max(0.0, self._depth + amount)

class Environment:
    def __init__(self, world_w: int, world_h: int):
        self._width, self._height = world_w, world_h
        self._patches: list = []
        self._here = 0.0     # snow depth where you stand
        self._wetness = 0.3  # 0 to 1, how soaked the ground is
        self._timer = 0.0
        self._speed = 1      # testing: fast-forward

    def toggle_fast(self):
        self._speed = 1 if self._speed > 1 else 15

    def describe(self):
        fast = " (fast)" if self._speed > 1 else ""
        return f"Ground: wetness {self._wetness:.0%}, snow here {self._here:.0%}{fast}"

    def _distance(self, ax: float, ay: float, bx: float, by: float):
        return math.hypot(shortest(ax - bx, self._width), shortest(ay - by, self._height))

    def _snow_on(self, x: float, y: float, radius: float, amount: float, limit: float = 1.0):
        # Adds snow around (x, y). A moving storm leaves a trail of patches.
        gaps = [(self._distance(x, y, *p.get_area()[:2]), p) for p in self._patches]
        if not any(gap <= radius * 0.35 for gap, _ in gaps):
            gaps.append((0, SnowPatch(x, y, radius)))
            self._patches.append(gaps[-1][1])
        for gap, patch in gaps:  # every patch still under the snowfall fills up
            if gap <= radius:
                patch.add(amount, limit)

    def _depth_at(self, x: float, y: float):
        best = 0.0
        for patch in self._patches:
            px, py, radius, depth = patch.get_area()
            edge = 1 - self._distance(x, y, px, py) / radius
            best = max(best, depth * min(1.0, edge * 4))  # thins at the edge
        return best

    def get_state(self):
        return {"snow": [patch.get_area() for patch in self._patches], "wetness": self._wetness}

    def load_state(self, state: dict):
        self._patches = []
        for x, y, radius, depth in state["snow"]:
            patch = SnowPatch(x, y, radius)
            patch.add(depth)
            self._patches.append(patch)
        self._wetness = state["wetness"]

    def update(self, dt: float, x: float, y: float, weather: WeatherSystem, world: World):
        # (x, y) is the player's tile
        time = dt * self._speed
        temp = weather.get_temperature()
        kind, amount = weather.get_kind(), weather.get_intensity()
        haze_kind, haze = weather.get_haze()

        # Blizzards snow on their whole area. Higher levels pile up deeper.
        for storm in weather.get_storms():
            if storm.get_kind() == "blizzard":
                strength = storm.get_stat("haze")  # 0.2 (level 1) to 1.0
                self._snow_on(*storm.get_position(), storm.get_radius(), time / (27 - 15 * strength))

        # Ordinary snowfall only covers the area around you
        in_blizzard = haze_kind == "blizzard" and haze > 0.05
        if kind == "snow" and not in_blizzard:
            self._snow_on(x, y, 60, time * (0.3 + amount) / 150)

        # Melting is slow, and stops while snow falls on you
        falling = kind == "snow" or weather.is_snow_forced()
        warmth = 0 if falling else max(temp, 0)
        for patch in self._patches:
            patch.add(-time * warmth / MELT_SECONDS)
        self._patches = [p for p in self._patches if p.get_depth() > 0][-MAX_PATCHES:]

        before, self._here = self._here, self._depth_at(x, y)
        if warmth > 0:
            self._wetness += max(0.0, before - self._here) * 0.3  # meltwater
        if kind == "rain":
            self._wetness += time * amount / 90
        self._wetness -= time * (0.5 + max(temp, 0) / 30) / 300   # drying
        self._wetness = max(0.0, min(1.0, self._wetness))

        self._timer += dt
        if self._timer >= 1:  # once a second is plenty
            self._timer = 0.0
            flood = 0 if self._wetness < 0.65 else 1 + int((self._wetness - 0.65) / 0.12)
            world.set_look([p.get_area() for p in self._patches], min(3, flood))
            # Plants grow back faster in damp, warm conditions
            growth = 0.0 if temp < 0 else 0.5 + self._wetness
            world.heal(self._speed * growth)