# Every storm type and level, and the Storm that travels the world

import math
import random
from game.content.storms import STORM_TABLES, LIFETIMES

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