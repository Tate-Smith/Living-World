# Things in the world that hurt you: fire, lightning, tornadoes and predators

import math
import pygame
from game.core import survival_settings as rules
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.entities.animal import offset_to
from game.entities.animal_manager import AnimalManager
from game.systems.weather_system import WeatherSystem, shortest
from game.systems.wildfire import WildfireSystem
from game.player.vitals import Vitals

class Hazards:
    def __init__(self) -> None:
        self._seen_strikes: set[int] = set()     # so one bolt only hurts once
        self._bite_wait: dict[int, float] = {}   # animal ID -> seconds left

    def _tiles_to(self, x: float, y: float, to_x: float, to_y: float) -> float:
        # Distance in tiles on the wrapping world
        return math.hypot(shortest(to_x - x, WORLD_WIDTH), shortest(to_y - y, WORLD_HEIGHT))

    def update(self, dt: float, position: pygame.Vector2, vitals: Vitals, weather: WeatherSystem, fires: WildfireSystem, animals: AnimalManager) -> None:
        x, y = position.x / BLOCK_SIZE, position.y / BLOCK_SIZE
        here = (int(x), int(y))

        if any((fx % WORLD_WIDTH, fy % WORLD_HEIGHT) == here
               for fire in fires.get_fires() for fx, fy in fire.get_burning()):
            vitals.damage(rules.FIRE_DAMAGE_PER_SECOND * dt, "fire")

        for storm in weather.get_storms():
            if (storm.get_kind() == "tornado" and self._tiles_to(x, y, *storm.get_position()) < storm.get_stat("damage")):
                vitals.damage(rules.TORNADO_DAMAGE_PER_LEVEL * storm.get_level() * dt, "a tornado")

        strikes = weather.get_strikes()
        for strike in strikes:
            if (id(strike) not in self._seen_strikes and self._tiles_to(x, y, strike[0], strike[1]) < rules.LIGHTNING_RADIUS_TILES):
                vitals.damage(rules.LIGHTNING_DAMAGE, "lightning")
        self._seen_strikes = {id(strike) for strike in strikes}

        self.bites(dt, position, vitals, animals)

    def bites(self, dt: float, position: pygame.Vector2, vitals: Vitals, animals: AnimalManager) -> None:
        # Predators only, which is all that can hurt you underground
        self._bite_wait = {key: left - dt for key, left in self._bite_wait.items() if left > dt}
        for animal in animals.get_all():
            name = animal.get_species().name
            if (name not in rules.PREDATOR_DAMAGE or animal.get_id() in self._bite_wait or animal.is_young() or animal.is_resting()):
                continue
            if offset_to(position, animal.get_position()).length() <= rules.BITE_DISTANCE:
                vitals.damage(rules.PREDATOR_DAMAGE[name], f"a {name.lower()} attack")
                self._bite_wait[animal.get_id()] = rules.BITE_COOLDOWN