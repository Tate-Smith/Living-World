# Placing, opening, picking up and breaking campfires and chests

import random
from typing import Callable
import pygame
from game.core.settings import BLOCK_SIZE
from game.world.world import World
from game.world.map import WATER_NAMES
from game.world.placed import PlacedObject, PLACEABLE, SOLID
from game.entities.animal import offset_to
from game.player.interaction import Target, REACH
from game.items.inventory import Inventory
from game.content.items import display_name
from game.items.dropped import DroppedItems
from game.content.tools import tool_stats
from game.config.game import GAME

BREAK_HITS = GAME.items.chest_break_hits

class Furniture:
    def __init__(self, inventory: Inventory, world: World, drops: DroppedItems) -> None:
        self._inventory: Inventory = inventory
        self._world: World = world
        self._drops: DroppedItems = drops
        self._hits: dict[tuple[int, int], int] = {}  # half-broken chests, not saved
        self.on_open: Callable[[PlacedObject], None] | None = None

    def place(self, position: pygame.Vector2, cursor: pygame.Vector2) -> str | None:
        # None = you aren't holding something placeable
        stack = self._inventory.get_selected()
        if stack is None or stack.item_id not in PLACEABLE:
            return None
        x, y = int(cursor.x // BLOCK_SIZE), int(cursor.y // BLOCK_SIZE)
        center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
        offset = offset_to(position, center)
        if offset.length() > REACH:
            return "Too far away"
        placed = self._world.get_placed()
        # A solid object can't go where you're standing
        on_you = max(abs(offset.x), abs(offset.y)) < BLOCK_SIZE / 2 + 8
        if (placed.get(x, y) or self._world.get_plant_name(x, y) or self._world.get_tile_name(x, y) in WATER_NAMES + ("lava",)
                or self._world.collides(center, BLOCK_SIZE // 2 - 1) or (stack.item_id in SOLID and on_you)):
            return "Can't place it there"
        placed.add(stack.item_id, x, y)
        self._inventory.take_for_drop(False)  # uses up one
        return f"Placed {display_name(stack.item_id)}"

    def targets(self, position: pygame.Vector2, reach: float) -> list[Target]:
        stack = self._inventory.get_selected()
        stats = tool_stats(stack.item_id) if stack else None
        has_axe = stats is not None and stats.kind == "axe"
        found: list[Target] = []
        for item in self._world.get_placed().all():
            if offset_to(position, item.center()).length() > reach:
                continue
            if item.kind == "torch":  # picked up by hand
                found.append(Target(item.center(), "Pick up Torch", lambda item=item: self._pick_up(item), priority=3))
            elif has_axe and item.is_empty():
                found.append(Target(item.center(), f"Pick up {display_name(item.kind)}",
                                    lambda item=item: self._pick_up(item), priority=3))
            elif has_axe:  # only chests can hold items
                hits = self._hits.get((item.x, item.y), 0)
                found.append(Target(item.center(), f"Break chest ({hits}/{BREAK_HITS})", lambda item=item: self._break(item), priority=3,
                                    progress=hits / BREAK_HITS))
            elif item.kind == "chest" and self.on_open:
                found.append(Target(item.center(), "Open chest", lambda item=item: self._open(item), priority=1))
        return found

    def _pick_up(self, item: PlacedObject) -> str:
        self._hits.pop((item.x, item.y), None)
        self._world.get_placed().remove(item)
        if self._inventory.add(item.kind, 1):  # no room
            self._drops.drop(item.kind, 1, item.center())
        return f"+1 {display_name(item.kind)}"

    def _break(self, item: PlacedObject) -> str:
        spot = (item.x, item.y)
        hits = self._hits.get(spot, 0) + 1
        broke = self._inventory.wear_selected()
        if hits < BREAK_HITS:
            self._hits[spot] = hits
            message = f"Breaking chest {hits}/{BREAK_HITS}"
        else:
            self._spill(item)
            self._pick_up(item)
            message = "Chest broken, items dropped"
        return f"{message}. {broke}" if broke else message

    def _spill(self, item: PlacedObject) -> None:
        # Scatters the contents around the chest, keeping each tool's wear
        center = item.center()
        for i, stack in enumerate(item.slots):
            if stack is None:
                continue
            scatter = pygame.Vector2(random.uniform(-14, 14), random.uniform(-14, 14))
            self._drops.drop(stack.item_id, stack.amount, center + scatter, center, stack.durability)
            item.slots[i] = None

    def _open(self, item: PlacedObject) -> str:
        if self.on_open:
            self.on_open(item)
        return ""

    def update(self) -> None:
        # Stops plants growing up through your furniture
        for item in self._world.get_placed().all():
            if self._world.is_loaded(item.x, item.y) and self._world.get_plant_name(item.x, item.y):
                self._world.harvest(item.x, item.y)