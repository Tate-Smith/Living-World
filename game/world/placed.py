# Things the player has put down. World uses this for collision.

import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.items.inventory import ItemStack
from game.world.layers import SURFACE

CHEST_SLOTS = 20
PLACEABLE = ("campfire", "chest", "torch")  # item IDs
SOLID = ("chest",)                 # these block movement

class PlacedObject:
    def __init__(self, kind: str, x: int, y: int, layer: str = SURFACE) -> None:
        self.kind: str = kind
        self.x: int = x  # tile
        self.y: int = y
        self.slots: list[ItemStack | None] = [None] * CHEST_SLOTS  # used by chests
        self.layer: str = layer

    def center(self) -> pygame.Vector2:
        return pygame.Vector2(self.x + 0.5, self.y + 0.5) * BLOCK_SIZE

    def is_empty(self) -> bool:
        return not any(self.slots)

class PlacedObjects:
    def __init__(self) -> None:
        self._objects: dict[tuple[str, int, int], PlacedObject] = {}  # (layer, x, y)
        self._layer: str = SURFACE  # everything below acts on this layer only

    def set_layer(self, layer: str) -> None:
        self._layer = layer

    def get(self, x: int, y: int) -> PlacedObject | None:
        return self._objects.get((self._layer, x % WORLD_WIDTH, y % WORLD_HEIGHT))

    def add(self, kind: str, x: int, y: int) -> None:
        x, y = x % WORLD_WIDTH, y % WORLD_HEIGHT
        self._objects[self._layer, x, y] = PlacedObject(kind, x, y, self._layer)

    def remove(self, item: PlacedObject) -> None:
        self._objects.pop((item.layer, item.x, item.y), None)

    def all(self) -> list[PlacedObject]:
        return [item for item in self._objects.values() if item.layer == self._layer]

    def blocks(self, xs: range, ys: range) -> bool:
        for y in ys:
            for x in xs:
                item = self.get(x, y)
                if item and item.kind in SOLID:
                    return True
        return False

    def get_state(self) -> list:
        return [[o.x, o.y, o.kind, [s.to_list() if s else None for s in o.slots], o.layer]
                for o in self._objects.values()]

    def load_state(self, state: list) -> None:
        self._objects = {}
        for x, y, kind, slots, *rest in state:  # older saves have no layer
            item = PlacedObject(kind, x, y, rest[0] if rest else SURFACE)
            item.slots = [ItemStack(*s) if s else None for s in slots]
            self._objects[item.layer, x, y] = item