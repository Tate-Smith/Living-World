# Examining places you've found, and drinking fresh water

import pygame
from game.content.sites import SITE_TYPES
from game.core.settings import BLOCK_SIZE
from game.player.discovery import Discoveries
from game.player.interaction import Target
from game.player.vitals import Vitals
from game.world.water import LAKE_WATER, RIVER_WATER
from game.world.world import World

class Explorer:
    def __init__(self, world: World, vitals: Vitals, discoveries: Discoveries) -> None:
        self._world: World = world
        self._vitals: Vitals = vitals
        self._discoveries: Discoveries = discoveries

    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]:
        here_x, here_y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        span = int(reach // BLOCK_SIZE) + 1
        found: list[Target] = []
        for site in self._discoveries.near(here_x, here_y, span):
            center = pygame.Vector2(site.x + 0.5, site.y + 0.5) * BLOCK_SIZE
            if position.distance_to(center) <= reach:
                kind = SITE_TYPES[site.kind]
                found.append(Target(center, f"Examine {kind.name.lower()}",
                                    lambda text=kind.description: text, priority=1,
                                    extra_height=BLOCK_SIZE if kind.landmark else 0))
        drink = self._drink(position, here_x, here_y)
        return found + [drink] if drink else found

    def _drink(self, position: pygame.Vector2, here_x: int, here_y: int) -> Target | None:
        if not self._vitals.thirsty():
            return None
        # The closest fresh water next to you
        spots = sorted(((here_x + dx, here_y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)),
                       key=lambda s: abs(s[0] - here_x) + abs(s[1] - here_y))
        for x, y in spots:
            water = self._world.get_water(x, y)
            if water and not water.frozen and water.kind in (LAKE_WATER, RIVER_WATER):
                center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
                return Target(center, "Drink", self._vitals.drink, priority=4)
        return None