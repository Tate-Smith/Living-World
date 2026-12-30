# Digging with a shovel. A dug patch is remembered here and refills with time.

import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.core.camera import Camera
from game.world.world import World
from game.entities.animal import offset_to
from game.player.interaction import Target
from game.items.inventory import Inventory
from game.items.dropped import DroppedItems
from game.content.tools import tool_stats
from game.config.game import GAME
from game.content.terrain import DIGGABLE_NAMES as DIGGABLE  # ground names

DIG_HITS = GAME.items.dig_hits
REFILL_SECONDS = GAME.items.refill_seconds

class Digger:
    def __init__(self, inventory: Inventory, world: World, drops: DroppedItems) -> None:
        self._inventory: Inventory = inventory
        self._world: World = world
        self._drops: DroppedItems = drops
        self._dug: dict[tuple[int, int], float] = {}  # tile -> seconds since dug
        self._hits: dict[tuple[int, int], int] = {}   # half-dug tiles, not saved
        self._patch: pygame.Surface = pygame.Surface((BLOCK_SIZE, BLOCK_SIZE), pygame.SRCALPHA)
        pygame.draw.ellipse(self._patch, (90, 65, 35, 170), (3, 6, BLOCK_SIZE - 6, BLOCK_SIZE - 10))

    def _has_shovel(self) -> bool:
        stack = self._inventory.get_selected()
        stats = tool_stats(stack.item_id) if stack else None
        return stats is not None and stats.kind == "shovel"

    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]:
        if not self._has_shovel():
            return []  # no "Dig" prompts unless you're holding a shovel
        here_x, here_y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        span = int(reach // BLOCK_SIZE) + 1
        found: list[Target] = []
        for x in range(here_x - span, here_x + span + 1):
            for y in range(here_y - span, here_y + span + 1):
                center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
                spot = (x % WORLD_WIDTH, y % WORLD_HEIGHT)
                if (position.distance_to(center) > reach or spot in self._dug or self._world.get_tile_name(x, y) not in DIGGABLE
                        or self._world.get_plant_name(x, y) or self._world.get_placed().get(x, y)):
                    continue
                found.append(Target(center, "Dig sand", lambda spot=spot: self._dig(spot), priority=2,  # plants and remains come first
                                    repeat=True, progress=self._hits.get(spot, 0) / DIG_HITS))
        return found

    def _dig(self, spot: tuple[int, int]) -> str:
        hits = self._hits.pop(spot, 0) + 1
        if hits < DIG_HITS:
            self._hits[spot] = hits
            message = "Digging"
        else:
            self._dug[spot] = 0.0
            left = self._inventory.add("sand", 1)
            if left:  # no room, so leave it on the ground
                center = pygame.Vector2(spot[0] + 0.5, spot[1] + 0.5) * BLOCK_SIZE
                self._drops.drop("sand", left, center)
            message = "+1 Sand"
        broke = self._inventory.wear_selected()
        return f"{message}. {broke}" if broke else message

    def update(self, dt: float) -> None:
        for spot in list(self._dug):
            self._dug[spot] += dt
            if self._dug[spot] >= REFILL_SECONDS:
                del self._dug[spot]

    def draw(self, screen: pygame.Surface, camera: Camera) -> None:
        offset = camera.get_offset()
        middle = pygame.Vector2(screen.get_rect().center)
        area = screen.get_rect().inflate(BLOCK_SIZE, BLOCK_SIZE)
        for x, y in self._dug:
            center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
            # offset_to takes the short way around the wrapping world
            place = middle + offset_to(offset + middle, center)
            if area.collidepoint(place):
                screen.blit(self._patch, self._patch.get_rect(center=(int(place.x), int(place.y))))

    def get_state(self) -> list:
        return [[x, y, age] for (x, y), age in self._dug.items()]

    def load_state(self, state: list) -> None:
        self._dug = {(x, y): age for x, y, age in state}
        self._hits.clear()