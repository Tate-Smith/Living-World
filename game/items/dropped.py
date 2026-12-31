# Items lying on the ground

import math
import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.core.camera import Camera
from game.entities.animal import offset_to
from game.items.inventory import Inventory
from game.content.items import display_name
from game.content.tools import is_tool
from game.render.slots import SlotPainter
from game.config.game import GAME
from game.world.layers import SURFACE

PICKUP_RADIUS = GAME.items.pickup_radius
PICKUP_DELAY = GAME.items.pickup_delay
DESPAWN_SECONDS = GAME.items.despawn_seconds
BLINK_SECONDS = GAME.items.blink_seconds
MERGE_RADIUS = 16   # same items this close become one pile
HOP_TIME = 0.3      # seconds the drop animation lasts
HOP_HEIGHT = 12     # pixels at the top of the hop
BOB_HEIGHT = 2      # pixels up and down while resting
BOB_SPEED = 3.0
OUTLINE_COLOR = (240, 240, 225)

class DroppedItem:
    def __init__(self, item_id: str, amount: int, position: pygame.Vector2, delay: float, durability: int | None = None) -> None:
        self.item_id: str = item_id
        self.amount: int = amount
        self.position: pygame.Vector2 = position
        self.delay: float = delay
        self.durability: int | None = durability
        self.age: float = 0.0  # drives the animation
        self.origin: pygame.Vector2 = position  # where the hop starts
        self.layer: str = SURFACE

class DroppedItems:
    def __init__(self) -> None:
        self._items: list[DroppedItem] = []
        self._shadow: pygame.Surface | None = None
        self._outlines: dict[str, pygame.Surface] = {}  # item ID -> outline
        self._layer: str = SURFACE

    def set_layer(self, layer: str) -> None:
        self._layer = layer

    def drop(self, item_id: str, amount: int, position: pygame.Vector2,
             origin: pygame.Vector2 | None = None, durability: int | None = None) -> None:
        place = pygame.Vector2(position.x % (WORLD_WIDTH * BLOCK_SIZE), position.y % (WORLD_HEIGHT * BLOCK_SIZE))
        for item in self._items:
            # Tools stay separate, because each has its own durability
            if (not is_tool(item_id) and item.item_id == item_id and item.layer == self._layer
                    and offset_to(item.position, place).length() < MERGE_RADIUS):
                item.amount += amount
                item.delay = PICKUP_DELAY
                item.age, item.origin = 0.0, item.position  # hop again
                return
        item = DroppedItem(item_id, amount, place, PICKUP_DELAY, durability)
        item.layer = self._layer
        if origin is not None:
            item.origin = pygame.Vector2(origin)
        self._items.append(item)

    def _outline(self, item_id: str, icon: pygame.Surface) -> pygame.Surface:
        # The icon's shape in one color, stamped one pixel each way. Made once per item.
        if item_id not in self._outlines:
            shape = pygame.mask.from_surface(icon).to_surface(setcolor=OUTLINE_COLOR, unsetcolor=(0, 0, 0, 0))
            outline = pygame.Surface((icon.get_width() + 2, icon.get_height() + 2), pygame.SRCALPHA)
            for offset in ((0, 1), (2, 1), (1, 0), (1, 2)):
                outline.blit(shape, offset)
            self._outlines[item_id] = outline
        return self._outlines[item_id]

    def update(self, dt: float, player: pygame.Vector2, inventory: Inventory) -> str | None:
        # Collects what you walk over. Returns a message, or None.
        collected: list[str] = []
        for item in list(self._items):
            item.age += dt
            if item.age >= DESPAWN_SECONDS and not is_tool(item.item_id):
                self._items.remove(item)
                continue
            item.delay = max(0.0, item.delay - dt)
            if item.layer != self._layer or item.delay > 0 or offset_to(player, item.position).length() > PICKUP_RADIUS:
                continue
            left = inventory.add(item.item_id, item.amount, item.durability)
            if left < item.amount:
                collected.append(f"+{item.amount - left} {display_name(item.item_id)}")
            item.amount = left  # what didn't fit stays on the ground
            if left == 0:
                self._items.remove(item)
        return ", ".join(collected) or None

    def _get_shadow(self) -> pygame.Surface:
        if self._shadow is None:  # made once, when first needed
            self._shadow = pygame.Surface((12, 5), pygame.SRCALPHA)
            pygame.draw.ellipse(self._shadow, (0, 0, 0, 90), self._shadow.get_rect())
        return self._shadow

    def draw(self, screen: pygame.Surface, camera: Camera, painter: SlotPainter) -> None:
        middle = pygame.Vector2(screen.get_rect().center)
        center = camera.get_offset() + middle
        area = screen.get_rect().inflate(64, 64)
        for item in self._items:
            ground = middle + offset_to(center, item.position)
            if item.layer != self._layer or not area.collidepoint(ground):
                continue
            if item.age < HOP_TIME:  # fly from the origin in an arc
                progress = item.age / HOP_TIME
                ground += offset_to(item.position, item.origin) * (1 - progress)
                lift = math.sin(progress * math.pi) * HOP_HEIGHT
            else:  # bob, starting from the ground so there's no jump
                wave = math.sin((item.age - HOP_TIME) * BOB_SPEED - math.pi / 2)
                lift = (wave + 1) * BOB_HEIGHT
            shadow = self._get_shadow()
            screen.blit(shadow, shadow.get_rect(center=(round(ground.x), round(ground.y) + 8)))
            if (not is_tool(item.item_id) and DESPAWN_SECONDS - item.age < BLINK_SECONDS and int(item.age * 4) % 2):
                continue  # blinking: hidden every other quarter second
            icon = painter.icon(item.item_id)
            spot = (round(ground.x), round(ground.y - lift))
            outline = self._outline(item.item_id, icon)
            screen.blit(outline, outline.get_rect(center=spot))
            screen.blit(icon, icon.get_rect(center=spot))

    def get_state(self) -> list:
        return [[i.item_id, i.amount, i.position.x, i.position.y, i.age, i.durability, i.layer] for i in self._items]

    def load_state(self, state: list) -> None:
        self._items = []
        for item_id, amount, x, y, *extra in state:  # older saves have fewer values
            durability = extra[1] if len(extra) > 1 else None
            item = DroppedItem(item_id, amount, pygame.Vector2(x, y), 0.0, durability)
            item.age = max(HOP_TIME, extra[0]) if extra else HOP_TIME
            item.layer = extra[2] if len(extra) > 2 else SURFACE
            self._items.append(item)