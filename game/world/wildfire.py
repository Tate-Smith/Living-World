# Fire that spreads from tile to tile, pushed by the wind and stopped by rain

import math
import random
from game.world.world import World
from game.world.weather_system import WeatherSystem

# level -> (chance to spread each step, farthest it can travel in tiles)
FIRE_LEVELS = {1: (0.10, 8), 2: (0.14, 14), 3: (0.19, 22), 4: (0.25, 32), 5: (0.33, 45)}
BURN_SECONDS = 3.0
MAX_BURNING = 350  # keeps the game fast

class Fire:
    def __init__(self, x: int, y: int, level: int):
        self._x, self._y, self._level = x, y, level
        self._burning = {(x, y): BURN_SECONDS}  # tile -> seconds left

    def get_kind(self):
        return "wildfire"

    def get_level(self):
        return self._level

    def get_position(self):
        return self._x, self._y

    def get_radius(self):
        return FIRE_LEVELS[self._level][1]

    def get_burning(self):
        return self._burning

class WildfireSystem:
    def __init__(self):
        self._fires: list = []
        self._step = 0.0
        self._timer = random.uniform(180, 360)  # until a natural fire

    def get_fires(self):
        return self._fires

    def start(self, x: float, y: float, level: int, world: World):
        # Lights the first plant found near (x, y)
        for _ in range(200):
            tx = int(x) + random.randint(-6, 6)
            ty = int(y) + random.randint(-6, 6)
            if world.get_fuel(tx, ty) == 1.0:
                world.burn(tx, ty)
                self._fires.append(Fire(tx, ty, level))
                return

    def update(self, dt: float, x: float, y: float, weather: WeatherSystem, world: World):
        wet = weather.get_kind() != "clear" and weather.get_intensity() > 0.2

        # Natural fires start near you in warm, dry weather
        self._timer -= dt
        if self._timer <= 0:
            self._timer = random.uniform(180, 360)
            if not wet and weather.get_temperature() > 18 and not self._fires:
                level = random.choices([1, 2, 3, 4, 5], weights=[81, 27, 9, 3, 1])[0]
                self.start(x + random.uniform(-40, 40), y + random.uniform(-25, 25), level, world)

        self._step -= dt
        if self._step > 0:
            return
        self._step = 0.4
        wx, wy = weather.get_wind()
        speed = max(math.hypot(wx, wy), 1)
        total = sum(len(f.get_burning()) for f in self._fires)

        for fire in self._fires:
            chance, reach = FIRE_LEVELS[fire.get_level()]
            ox, oy = fire.get_position()
            burning = fire.get_burning()
            for (tx, ty), left in list(burning.items()):
                burning[tx, ty] = left - (1.5 if wet else 0.4)  # rain puts it out
                if burning[tx, ty] <= 0:
                    del burning[tx, ty]
                if wet or total >= MAX_BURNING:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = tx + dx, ty + dy
                    if (nx, ny) in burning or math.hypot(nx - ox, ny - oy) > reach:
                        continue
                    downwind = 1 + 0.7 * (dx * wx + dy * wy) / speed
                    if random.random() < chance * downwind * world.get_fuel(nx, ny):
                        world.burn(nx, ny)
                        burning[nx, ny] = BURN_SECONDS
                        total += 1
        self._fires = [f for f in self._fires if f.get_burning()]