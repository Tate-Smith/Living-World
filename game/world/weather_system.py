# Simulates the weather. It draws nothing; weather_view.py does that.

import math
import random
import numpy as np
from game.world.geology import noise_layer
from game.world.elevation import elevation, LIMITS
from game.world.climate import temperature, band_angle
from game.world.rainfall import rainfall
from game.world.hydrology import GRID, water_map
from game.world.world_generator import biome_info
from game.world.storms import Storm, STORM_TABLES

# Forced rain levels for testing: off, then weakest to strongest
FORCED = [None, 0.15, 0.4, 0.65, 0.85, 1.0]

RARITY = 3             # each level is 3x rarer than the one below
LAND_WEAKEN = 20       # seconds over land for a hurricane to lose a level
STORM_EVERY = (90 * 60, 150 * 60)  # seconds between storms that come your way
FIRST_STORM = (15 * 60, 60 * 60)   # wait before the first one
KINDS = ("tornado", "hurricane", "blizzard", "sandstorm")
BIOMES_FOR = {         # where each storm can form
    "tornado": ("grassland", "savanna"),
    "blizzard": ("tundra", "taiga"),
    "sandstorm": ("desert",),
}

def shortest(delta: float, size: int):
    # Shortest way between two positions on a wrapping axis
    return delta - size * round(delta / size)

class WeatherSystem:
    def __init__(self, world_w: int, world_h: int, seed: int):
        self._width, self._height, self._seed = world_w, world_h, seed
        self._rng = random.Random()  # weather differs every time you play
        self._time = 0.0
        self._timer = 0.0        # counts down to the next climate check
        self._temperature = 15.0
        self._target = 0.0       # precipitation the sky is heading toward
        self._intensity = 0.0    # precipitation now, 0 to 1
        self._wind = (0.0, 0.0)  # tiles per second
        self._haze = 0.0         # blizzard or sandstorm thickness, 0 to 1
        self._haze_kind = ""
        self._storms: list = []
        self._strikes: list = []  # [x, y, age] of lightning
        self._forced = 0          # testing: position in FORCED
        self._snow = False        # testing: make it snow anywhere
        self._level = 3           # testing: level of spawned storms
        self._next_storm = self._rng.uniform(*FIRST_STORM)
        self._tries = 0        # searches left for a place to form a storm
        self._next_level = 1
        self._search_timer = 0.0
        self._ground_timer = 0.0

    def get_temperature(self):
        return self._temperature

    def is_snow_forced(self):
        return self._snow

    def get_intensity(self):
        return self._intensity

    def get_wind(self):
        return self._wind

    def get_haze(self):
        return self._haze_kind, self._haze

    def get_storms(self):
        return self._storms

    def get_strikes(self):
        return self._strikes

    def get_speed_factor(self):
        # Blizzards and sandstorms slow you down
        return 1 - 0.5 * self._haze

    def get_kind(self):
        if self._intensity < 0.05:
            return "clear"
        blizzard = self._haze_kind == "blizzard" and self._haze > 0.05
        return "snow" if blizzard or self._snow or self._temperature < 1 else "rain"

    def get_strength_name(self):
        kind = self.get_kind()
        if kind == "clear":
            return "clear"
        if kind == "snow":
            names = ["flurries", "light snow", "snow", "heavy snow", "blizzard"]
        else:
            names = ["drizzle", "light rain", "rain", "heavy rain", "downpour"]
        limits = [0.25, 0.5, 0.75, 0.92]
        return names[sum(self._intensity >= limit for limit in limits)]

    def get_darkness(self):
        # Never above 0.45, so you can always see
        darkness = 0.3 * self._intensity
        for storm in self._storms:
            if storm.get_kind() == "hurricane":
                darkness += storm.get_stat("dark") * self._intensity
        return min(0.45, darkness)

    def get_test_level(self):
        return self._level

    def change_test_level(self, step: int):
        self._level = max(1, min(5, self._level + step))

    def describe(self):
        speed = math.hypot(*self._wind)
        text = f"Weather: {self.get_strength_name()}, wind {speed:.0f}, test level {self._level}"
        for storm in self._storms:
            text += f", {storm.get_kind()} {storm.get_level()}"
        return text

    def toggle_forced(self):
        self._forced = (self._forced + 1) % len(FORCED)

    def toggle_snow(self):
        self._snow = not self._snow

    def trigger_cycle(self):
        # Testing: send a natural storm now
        self._next_storm = 0.0

    def get_wave_strength(self):
        return min(1.0, math.hypot(*self._wind) / 45)  # 0 = calm, 1 = huge

    def spawn(self, kind: str, x: float, y: float, level: int = 0):
        # Testing: starts a storm just west of (x, y), heading east
        level = level or self._random_level()
        distance = {"tornado": 25, "hurricane": 150}.get(kind, 60)
        speed = 12 if kind == "hurricane" else 0  # 0 = the table's speed
        self._storms.append(Storm(kind, (x - distance) % self._width, y, 0.0, level, speed))

    def update(self, dt: float, x: float, y: float, season: float):
        # (x, y) is the player's tile. Local weather is worked out there.
        self._time += dt
        self._timer -= dt
        if self._timer <= 0:  # climate lookups are slow, so only twice a second
            self._timer = 0.5
            self._check_sky(x, y, season)

        for storm in self._storms:
            storm.update(dt, self._width, self._height)
        self._check_ground(dt)
        self._storms = [s for s in self._storms if not s.is_over()]
        haze_kind, haze = self._apply_storms(x, y)

        ease = min(1, dt * 0.5)  # weather starts and stops gradually
        self._intensity += (self._target - self._intensity) * ease
        self._haze += (haze - self._haze) * ease
        if haze_kind:
            self._haze_kind = haze_kind
        self._update_lightning(dt, x, y)
        self._run_cycle(dt, x, y, season)

    def _check_sky(self, x: float, y: float, season: float):
        xs, ys = np.array([x]), np.array([y])
        where = (xs, ys, self._width, self._height, self._seed)
        self._temperature = temperature(*where, elevation(*where), season)[0]
        yearly = rainfall(*where, season)[0]

        angle = band_angle(ys, self._height, season)[0]
        share = min(1.0, max(0.0, 0.5 + 1.5 * math.cos(2 * angle)))

        def clouds(direction: int):  # noise that slides along with the wind
            return noise_layer(xs - direction * self._time * 8, ys, self._width, self._height, 512, self._seed + 1300, 3)[0]

        cover = clouds(1) * share + clouds(-1) * (1 - share)
        threshold = 0.68 - 0.2 * min(1.0, yearly / 2000)  # wet places rain more
        self._target = min(1.0, max(0.0, (cover - threshold) / 0.2))
        if FORCED[self._forced] is not None:
            self._target = FORCED[self._forced]
        gust = math.sin(self._time * 0.3) + math.sin(self._time * 0.11)
        self._wind = ((2 * share - 1) * (5 + gust), gust * 0.5)

    def _inside(self, storm: Storm, x: float, y: float):
        # (dx, dy from the storm's center, distance as a fraction of its radius)
        sx, sy = storm.get_position()
        dx, dy = shortest(x - sx, self._width), shortest(y - sy, self._height)
        return dx, dy, math.hypot(dx, dy) / storm.get_radius()

    def _apply_storms(self, x: float, y: float):
        # What the storms around you do to the sky. Returns (haze kind, amount).
        haze_kind, haze = "", 0.0
        for storm in self._storms:
            dx, dy, d = self._inside(storm, x, y)
            kind = storm.get_kind()
            if d >= 1 or kind == "tornado":
                continue
            if kind == "hurricane":
                calm = d < 0.08
                self._target = 0.0 if calm else storm.get_stat("rain") * (1 - 0.5 * d)
                force = 0 if calm else storm.get_stat("wind") * (1 - d) / max(math.hypot(dx, dy), 1)
                self._wind = (-dy * force, dx * force)
                continue
            # Blizzards and sandstorms thicken quickly past their edge
            amount = storm.get_stat("haze") * min(1.0, (1 - d) * 2.5)
            if amount > haze:
                haze_kind, haze = kind, amount
                vx, vy = storm.get_velocity()
                scale = storm.get_stat("wind") / max(math.hypot(vx, vy), 0.1)
                self._wind = (vx * scale, vy * scale)
                self._target = amount if kind == "blizzard" else 0.0
        return haze_kind, haze

    def get_pull(self, x: float, y: float):
        # How hard storms drag you, in pixels per second
        px, py = 0.0, 0.0
        for storm in self._storms:
            dx, dy, d = self._inside(storm, x, y)
            distance = math.hypot(dx, dy)
            if d >= 1 or distance < 0.5:
                continue
            kind = storm.get_kind()
            if kind == "tornado":
                force = storm.get_stat("pull") * min(1, (1 - d) * 2) / distance
                px += (-dx + dy * 0.7) * force  # inward and around
                py += (-dy - dx * 0.7) * force
            elif kind == "hurricane":
                if d > 0.08:  # the eye is calm
                    force = storm.get_stat("push") * (1 - d) / distance
                    px += -dy * force
                    py += dx * force
            else:  # pushed the way the storm is moving
                vx, vy = storm.get_velocity()
                force = storm.get_stat("push") * (1 - d) / max(math.hypot(vx, vy), 0.1)
                px += vx * force
                py += vy * force
        return px, py

    def get_damage(self, x: float, y: float):
        # Places being wrecked right now: (x, y, radius in tiles, strength)
        hits = []
        for storm in self._storms:
            kind, level = storm.get_kind(), storm.get_level()
            if kind == "tornado":
                sx, sy = storm.get_position()
                hits.append((sx, sy, storm.get_stat("damage"), level))
                continue
            d = self._inside(storm, x, y)[2]
            if kind == "hurricane" and 0.08 < d < 0.7:
                count, strength = storm.get_stat("hits"), max(1, level - 1)
            elif kind == "sandstorm" and level >= 4 and d < 0.7:
                count, strength = 1, 1  # strips a few small plants
            else:
                continue
            for _ in range(count):
                hits.append((x + self._rng.uniform(-30, 30), y + self._rng.uniform(-18, 18), 1, strength))
        return hits

    def _update_lightning(self, dt: float, x: float, y: float):
        for strike in self._strikes:
            strike[2] += dt
        self._strikes = [s for s in self._strikes if s[2] < 0.25]
        thunder = self.get_kind() == "rain" and self._intensity > 0.7 and self._temperature > 8
        if thunder and self._rng.random() < dt * (self._intensity - 0.6):
            self._strikes.append([x + self._rng.uniform(-18, 18), y + self._rng.uniform(-10, 10), 0.0])

    def _check_ground(self, dt: float):
        # Tornadoes die on deep water. Hurricanes weaken on land.
        self._ground_timer -= dt
        if self._ground_timer > 0:
            return
        self._ground_timer = 0.25
        for storm in list(self._storms):
            if storm.get_kind() not in ("tornado", "hurricane"):
                continue
            sx, sy = storm.get_position()
            ground = elevation(np.array([sx]), np.array([sy]), self._width, self._height, self._seed)[0]
            if storm.get_kind() == "hurricane" and ground > 0:
                storm.over_land(0.25, LAND_WEAKEN)
            elif storm.get_kind() == "tornado" and ground < LIMITS[0]:
                self._storms.remove(storm)

    def _random_level(self):
        weights = [RARITY ** (5 - level) for level in range(1, 6)]  # 81, 27, 9, 3, 1
        return self._rng.choices([1, 2, 3, 4, 5], weights=weights)[0]

    def _run_cycle(self, dt: float, x: float, y: float, season: float):
        self._next_storm -= dt
        if self._next_storm <= 0:
            self._next_storm = self._rng.uniform(*STORM_EVERY)
            self._next_level = self._random_level()
            self._tries = 60

        # Checking a spot is slow, so only try one every few frames
        self._search_timer -= dt
        if self._tries <= 0 or self._search_timer > 0:
            return
        self._search_timer = 0.15
        self._tries -= 1
        storm = self._try_storm(self._rng.choice(KINDS), x, y, season)
        if storm:
            self._storms.append(storm)
            self._tries = 0
        elif self._tries == 0:
            self._next_storm = 300  # nothing could form here, so try later

    def _try_storm(self, kind: str, x: float, y: float, season: float):
        # A storm that starts a short way off and heads for (x, y), or None
        level = self._next_level
        radius = STORM_TABLES[kind][level]["radius"]
        distance = {"tornado": 50, "hurricane": radius * 1.1}.get(kind, radius * 1.2)
        direction = self._rng.uniform(0, 2 * math.pi)
        sx = (x + math.cos(direction) * distance) % self._width
        sy = (y + math.sin(direction) * distance) % self._height
        xs, ys = np.array([sx]), np.array([sy])
        where = (xs, ys, self._width, self._height, self._seed)
        elev = elevation(*where)
        warmth = temperature(*where, elev, season)[0]

        if kind == "hurricane":  # warm open ocean, in season
            ocean = water_map(self._width, self._height, self._seed)["ocean"]
            at_sea = ocean[int(sy * GRID / self._height), int(sx * GRID / self._width)]
            if not (at_sea and warmth > 22 and 0.2 < season < 0.7):
                return None
        else:
            if elev[0] <= 8:  # not on water or beaches
                return None
            too_cool = kind == "tornado" and (warmth < 12 or elev[0] > 600)
            too_warm = kind == "blizzard" and warmth > 2
            if too_cool or too_warm:
                return None
            biome = biome_info(int(sx), int(sy), self._width, self._height, self._seed)[0]
            if biome not in BIOMES_FOR[kind]:
                return None

        aim = direction + math.pi + self._rng.uniform(-0.15, 0.15)  # back toward you
        return Storm(kind, sx, sy, aim, level)