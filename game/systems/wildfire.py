# Fire that spreads from tile to tile, pushed by the wind and stopped by rain

import math
import random
from game.world.world import World
from game.systems.weather_system import WeatherSystem, shortest
from game.core.settings import WORLD_WIDTH, WORLD_HEIGHT
from game.config.simulation import SIM

# level -> (chance to spread each step, farthest it can travel in tiles)
FIRE_LEVELS = {1: (0.10, 8), 2: (0.14, 14), 3: (0.19, 22), 4: (0.25, 32), 5: (0.33, 45)}
BURN_SECONDS = SIM.fire.burn_seconds
MAX_BURNING = SIM.fire.max_burning
FIRE_EVERY = SIM.fire.natural_every
FIRE_BIOMES = ("savanna", "forest", "grassland", "taiga")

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
        self._timer = random.uniform(*FIRE_EVERY)  # until the first natural fire

    def get_fires(self):
        return self._fires

    def get_state(self) -> dict:
        return {"timer": self._timer, "fires": [[*fire.get_position(), fire.get_level(),
                           [[x, y, left] for (x, y), left in fire.get_burning().items()]] for fire in self._fires]}

    def load_state(self, state: dict) -> None:
        self._timer = state["timer"]
        self._fires = []
        for x, y, level, burning in state["fires"]:
            fire = Fire(x, y, level)
            fire.get_burning().clear()  # a new Fire starts with one tile alight
            fire.get_burning().update({(tx, ty): left for tx, ty, left in burning})
            self._fires.append(fire)

    def _snowed_on(self, x: int, y: int, weather: WeatherSystem):
        # True if this tile is inside a blizzard
        for storm in weather.get_storms():
            if storm.get_kind() != "blizzard":
                continue
            sx, sy = storm.get_position()
            if math.hypot(shortest(x - sx, WORLD_WIDTH),
                          shortest(y - sy, WORLD_HEIGHT)) < storm.get_radius():
                return True
        return False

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
            self._timer = random.uniform(*FIRE_EVERY)
            warm = weather.get_temperature() > 18
            if (not wet and warm and not self._fires and world.get_biome(int(x), int(y)) in FIRE_BIOMES):
                level = random.choices([1, 2, 3, 4, 5], weights=[81, 27, 9, 3, 1])[0]
                self.start(x + random.uniform(-40, 40), y + random.uniform(-25, 25), level, world)

        self._step -= dt
        if self._step > 0:
            return
        wx, wy = weather.get_wind()
        speed = max(math.hypot(wx, wy), 0.1)
        strength = min(1.0, speed / 30)        # 0 = still air, 1 = gale
        self._step = 0.4 / (1 + 1.5 * strength)  # wind makes fire race
        total = sum(len(f.get_burning()) for f in self._fires)

        for fire in self._fires:
            chance, reach = FIRE_LEVELS[fire.get_level()]
            ox, oy = fire.get_position()
            burning = fire.get_burning()
            for (tx, ty), left in list(burning.items()):
                out = wet or self._snowed_on(tx, ty, weather)  # rain or blizzard
                burning[tx, ty] = left - (1.5 if out else 0.4)
                if burning[tx, ty] <= 0:
                    del burning[tx, ty]
                if out or total >= MAX_BURNING:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = tx + dx, ty + dy
                    # +1 = straight downwind, -1 = straight into the wind
                    align = (dx * wx + dy * wy) / speed
                    ahead = ((nx - ox) * wx + (ny - oy) * wy) / speed > 0
                    limit = reach * (1 + 1.5 * strength) if ahead else reach
                    if (nx, ny) in burning or math.hypot(nx - ox, ny - oy) > limit:
                        continue
                    downwind = max(0.05, 1 + align * (0.5 + 1.5 * strength))
                    if random.random() < chance * downwind * world.get_fuel(nx, ny):
                        world.burn(nx, ny)
                        burning[nx, ny] = BURN_SECONDS
                        total += 1
        self._fires = [f for f in self._fires if f.get_burning()]