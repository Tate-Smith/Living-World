# Every storm type and level, and the Storm that travels the world

import math
import random

# radius = reach in tiles, push = force on you (you move at 300 pixels/second)
# Higher levels of tornado, blizzard and sandstorm move more slowly
STORM_TABLES = {
    "tornado": {  # size: funnel size on screen, damage: tiles torn up
        1: {"radius": 14, "speed": 3.5, "pull": 80,  "damage": 2,  "size": 0.6},
        2: {"radius": 20, "speed": 3.0, "pull": 140, "damage": 3,  "size": 1.0},
        3: {"radius": 28, "speed": 2.5, "pull": 210, "damage": 5,  "size": 1.6},
        4: {"radius": 38, "speed": 2.0, "pull": 290, "damage": 7,  "size": 2.3},
        5: {"radius": 50, "speed": 1.5, "pull": 390, "damage": 10, "size": 3.2},
    },
    "hurricane": {  # rain: 0 to 1, dark: extra darkness, hits: knock-downs
        1: {"radius": 350, "speed": 7, "rain": 0.45, "wind": 12, "push": 30,  "dark": 0.00, "hits": 1},
        2: {"radius": 450, "speed": 7, "rain": 0.60, "wind": 20, "push": 65,  "dark": 0.03, "hits": 2},
        3: {"radius": 550, "speed": 8, "rain": 0.75, "wind": 30, "push": 110, "dark": 0.07, "hits": 4},
        4: {"radius": 700, "speed": 8, "rain": 0.90, "wind": 42, "push": 170, "dark": 0.11, "hits": 6},
        5: {"radius": 850, "speed": 9, "rain": 1.00, "wind": 56, "push": 240, "dark": 0.15, "hits": 9},
    },
    "blizzard": {  # haze: how hard it is to see and walk, 0 to 1
        level: {"radius": 60 + 30 * level, "speed": 4.5 - 0.5 * level,
                "wind": 10 + 8 * level, "push": 20 * level, "haze": 0.2 * level}
        for level in range(1, 6)
    },
    "sandstorm": {
        level: {"radius": 50 + 30 * level, "speed": 5.5 - 0.6 * level,
                "wind": 14 + 8 * level, "push": 25 * level, "haze": 0.2 * level}
        for level in range(1, 6)
    },
}
# Seconds each storm lasts, for levels 1 to 5
LIFETIMES = {
    "tornado":   [45, 65, 85, 105, 125],
    "hurricane": [240, 330, 420, 510, 600],
    "blizzard":  [180, 240, 300, 360, 420],
    "sandstorm": [180, 240, 300, 360, 420],
}

class Storm:
    def __init__(self, kind: str, x: float, y: float, angle: float, level: int):
        speed = STORM_TABLES[kind][level]["speed"]
        self._kind, self._level = kind, level
        self._x, self._y = x, y  # tiles
        self._vx, self._vy = math.cos(angle) * speed, math.sin(angle) * speed
        self._life = LIFETIMES[kind][level - 1]  # seconds left
        self._land_time = 0.0  # how long a hurricane has been over land

    def get_kind(self):
        return self._kind

    def get_level(self):
        return self._level

    def get_position(self):
        return self._x, self._y

    def get_velocity(self):
        return self._vx, self._vy

    def get_stat(self, name: str):
        return STORM_TABLES[self._kind][self._level][name]

    def get_radius(self):
        return self.get_stat("radius")

    def is_over(self):
        return self._life <= 0 or self._level < 1

    def over_land(self, seconds: float, limit: float):
        # A hurricane drops one level for every `limit` seconds spent on land
        self._land_time += seconds
        if self._land_time >= limit:
            self._land_time = 0.0
            self._level -= 1

    def update(self, dt: float, world_w: int, world_h: int):
        if self._kind == "tornado":  # tornadoes weave
            turn = random.uniform(-1.5, 1.5) * dt
            cos, sin = math.cos(turn), math.sin(turn)
            self._vx, self._vy = (self._vx * cos - self._vy * sin, self._vx * sin + self._vy * cos)
        self._x = (self._x + self._vx * dt) % world_w
        self._y = (self._y + self._vy * dt) % world_h
        self._life -= dt

    def get_state(self) -> list:
        return [self._kind, self._level, self._x, self._y, self._vx, self._vy, self._life, self._land_time]

    @classmethod
    def from_state(cls, state: list) -> "Storm":
        kind, level, x, y, vx, vy, life, land_time = state
        storm = cls(kind, x, y, 0.0, level)
        storm._vx, storm._vy, storm._life, storm._land_time = vx, vy, life, land_time
        return storm