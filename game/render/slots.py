# Where slots are on screen, and how one is drawn

import os
import pygame
from game.items.inventory import Inventory, ItemStack, HOTBAR_SIZE, BACKPACK_COLUMNS, SLOT_COUNT, BACKPACK_ROWS
from game.content.items import display_name
from game.content.tools import max_durability

ICON_FOLDER = os.path.join("assets", "items")
SLOT = 40  # slot size in pixels
GAP = 4
OPEN_SLOT = 56      # slot size when the inventory is open
PADDING = 12        # space between the slots and the panel's edge
HOTBAR_SPACE = 10   # extra gap between the backpack and the hotbar

def panel_rect(screen_size: tuple[int, int]) -> pygame.Rect:
    # The background of the open inventory, centered on the screen
    step = OPEN_SLOT + GAP
    width = BACKPACK_COLUMNS * step - GAP + PADDING * 2
    height = (BACKPACK_ROWS + 1) * step - GAP + HOTBAR_SPACE + PADDING * 2
    panel = pygame.Rect(0, 0, width, height)
    panel.center = (screen_size[0] // 2, screen_size[1] // 2)
    # Leave room on the right for the crafting panel (320 wide plus an 8 gap)
    panel.x = max(0, min(panel.x, screen_size[0] - panel.width - 328))
    return panel

def slot_rects(screen_size: tuple[int, int], backpack: bool) -> list[tuple[int, pygame.Rect]]:
    # (slot number, rect). backpack=True means the inventory is open.
    width, height = screen_size
    if not backpack:  # closed: a small hotbar at the bottom
        step = SLOT + GAP
        left = (width - (HOTBAR_SIZE * step - GAP)) // 2
        return [(i, pygame.Rect(left + i * step, height - SLOT - 8, SLOT, SLOT)) for i in range(HOTBAR_SIZE)]

    step = OPEN_SLOT + GAP
    panel = panel_rect(screen_size)
    rects: list[tuple[int, pygame.Rect]] = []
    for i in range(HOTBAR_SIZE, SLOT_COUNT):  # backpack rows on top
        row, column = divmod(i - HOTBAR_SIZE, BACKPACK_COLUMNS)
        rects.append((i, pygame.Rect(panel.x + PADDING + column * step, panel.y + PADDING + row * step, OPEN_SLOT, OPEN_SLOT)))
    left = panel.centerx - (HOTBAR_SIZE * step - GAP) // 2  # hotbar centered underneath
    top = panel.y + PADDING + BACKPACK_ROWS * step + HOTBAR_SPACE
    rects += [(i, pygame.Rect(left + i * step, top, OPEN_SLOT, OPEN_SLOT)) for i in range(HOTBAR_SIZE)]
    return rects

class SlotPainter:
    def __init__(self) -> None:
        self._font: pygame.font.Font = pygame.font.Font(None, 20)
        self._icons: dict[str, pygame.Surface] = {}
        self._back: pygame.Surface = pygame.Surface((SLOT, SLOT), pygame.SRCALPHA)
        self._back.fill((20, 20, 20, 130))

    def icon(self, item_id: str) -> pygame.Surface:
        # 16 x 16 art, loaded once. A gray square stands in for missing art.
        if item_id not in self._icons:
            path = os.path.join(ICON_FOLDER, item_id.replace(" ", "_") + ".png")
            if os.path.exists(path):
                art = pygame.image.load(path).convert_alpha()
            else:
                art = pygame.Surface((16, 16))
                art.fill((150, 150, 150))
            self._icons[item_id] = art
        return self._icons[item_id]

    def draw_stack(self, screen: pygame.Surface, rect: pygame.Rect, stack: ItemStack) -> None:
        size = 16 * max(1, (rect.width - 4) // 16)  # whole multiples keep pixel art sharp
        big = pygame.transform.scale(self.icon(stack.item_id), (size, size))
        screen.blit(big, big.get_rect(center=rect.center))
        if stack.amount > 1:
            number = self._font.render(str(stack.amount), True, "white", "black")
            screen.blit(number, number.get_rect(bottomright=(rect.right - 2, rect.bottom - 2)))
        self._draw_wear(screen, rect, stack)

    def _draw_wear(self, screen: pygame.Surface, rect: pygame.Rect, stack: ItemStack) -> None:
        # A small bar under a used tool, green fading to red
        full = max_durability(stack.item_id)
        if full is None or stack.durability >= full:
            return  # not a tool, or not used yet
        share = stack.durability / full
        back = pygame.Rect(rect.x + 5, rect.bottom - 8, rect.width - 10, 4)
        color = (int(255 * (1 - share)), int(220 * share), 40)
        screen.fill((20, 20, 20), back)
        screen.fill(color, (back.x, back.y, max(1, int(back.width * share)), back.height))

    def draw_slot(self, screen: pygame.Surface, rect: pygame.Rect, stack: ItemStack | None, selected: bool) -> None:
        screen.blit(pygame.transform.scale(self._back, rect.size), rect)
        color = (255, 220, 110) if selected else (110, 110, 110)
        pygame.draw.rect(screen, color, rect, 2)
        if stack:
            self.draw_stack(screen, rect, stack)

    def draw_hotbar(self, screen: pygame.Surface, inventory: Inventory) -> None:
        rects = slot_rects(screen.get_size(), backpack=False)
        for i, rect in rects:
            self.draw_slot(screen, rect, inventory.get_slot(i), i == inventory.get_selected_index())
        selected = inventory.get_selected()
        if selected:  # name of what you're holding, above the bar
            name = self._font.render(display_name(selected.item_id), True, "white", "black")
            screen.blit(name, name.get_rect(midbottom=(screen.get_width() // 2, rects[0][1].top - 4)))