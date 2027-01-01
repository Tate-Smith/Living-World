# Digging through cave walls with a pickaxe

import random
import pygame
from game.content.resources import WALL, roll_wall_drops
from game.content.items import display_name
from game.content.tools import tool_stats
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.items.dropped import DroppedItems
from game.items.inventory import Inventory
from game.player.interaction import Target
from game.render.effects import HarvestEffects
from game.world.world import World

SIDES: tuple[tuple[int, int], ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))

class Miner:
    def __init__(self, inventory: Inventory, world: World, drops: DroppedItems, effects: HarvestEffects) -> None:
        self._inventory: Inventory = inventory
        self._world: World = world
        self._drops: DroppedItems = drops
        self._effects: HarvestEffects = effects

    def _power(self) -> int:
        # 0 unless the right tool is in your hand
        stack = self._inventory.get_selected()
        stats = tool_stats(stack.item_id) if stack else None
        return stats.power if stats and stats.kind == WALL.tool else 0

    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]:
        if not self._power():
            return []
        here_x, here_y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        span = int(reach // BLOCK_SIZE) + 1
        found: list[Target] = []
        for x in range(here_x - span, here_x + span + 1):
            for y in range(here_y - span, here_y + span + 1):
                center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
                if position.distance_to(center) > reach or not self._world.is_wall(x, y):
                    continue
                # Only walls with open space beside them can be reached
                if all(self._world.is_solid_tile(x + dx, y + dy) for dx, dy in SIDES):
                    continue
                spot = (x % WORLD_WIDTH, y % WORLD_HEIGHT)
                found.append(Target(center, "Mine wall", lambda spot=spot: self._mine(spot), priority=2,
                                    repeat=True, progress=self._world.get_hits(*spot) / WALL.hits))
        return found

    def _mine(self, spot: tuple[int, int]) -> str:
        hits = 0
        for _ in range(self._power()):
            hits = self._world.hit_plant(*spot)  # the same damage counter plants use
            if hits >= WALL.hits:
                break
        self._effects.hit(spot, "loose rock")  # stone chips
        message = f"Mining {hits}/{WALL.hits}"
        if hits >= WALL.hits:
            self._world.mine_wall(*spot)
            center = pygame.Vector2(spot[0] + 0.5, spot[1] + 0.5) * BLOCK_SIZE
            gained: list[str] = []
            for item_id, amount in roll_wall_drops():
                scatter = pygame.Vector2(random.uniform(-10, 10), random.uniform(-10, 10))
                self._drops.drop(item_id, amount, center + scatter, center)
                gained.append(f"{amount} {display_name(item_id)} dropped")
            message = ", ".join(gained) or "Wall mined"
        broke = self._inventory.wear_selected()
        return f"{message}. {broke}" if broke else message