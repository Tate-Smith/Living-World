# The open chest, shown above your inventory

import pygame
from game.items.inventory import Inventory, ItemStack
from game.render.slots import SlotPainter, panel_rect, OPEN_SLOT, GAP, PADDING
from game.world.placed import PlacedObject, CHEST_SLOTS

COLUMNS = 10
ROWS = CHEST_SLOTS // COLUMNS

class ChestScreen:
    def __init__(self, inventory: Inventory, painter: SlotPainter) -> None:
        self._inventory: Inventory = inventory
        self._painter: SlotPainter = painter
        self._chest: PlacedObject | None = None

    def open(self, chest: PlacedObject) -> None:
        self._chest = chest

    def close(self) -> None:
        self._chest = None

    def get_chest(self) -> PlacedObject | None:
        return self._chest

    def _layout(self, screen_size: tuple[int, int]) -> tuple[pygame.Rect, list[pygame.Rect]]:
        below = panel_rect(screen_size)
        step = OPEN_SLOT + GAP
        height = ROWS * step - GAP + PADDING * 2
        panel = pygame.Rect(below.x, max(0, below.y - height - 8), below.width, height)
        rects = [pygame.Rect(panel.x + PADDING + (i % COLUMNS) * step, panel.y + PADDING + (i // COLUMNS) * step, OPEN_SLOT, OPEN_SLOT)
                 for i in range(CHEST_SLOTS)]
        return panel, rects

    def click(self, position: tuple[int, int], button: int, screen_size: tuple[int, int]) -> bool:
        # Returns True if the click was on the chest
        if self._chest is None:
            return False
        panel, rects = self._layout(screen_size)
        for i, rect in enumerate(rects):
            if rect.collidepoint(position):
                if button == 1:
                    self._inventory.left_click(i, self._chest.slots)
                else:
                    self._inventory.right_click(i, self._chest.slots)
        return panel.collidepoint(position)

    def hovered(self, screen_size: tuple[int, int]) -> ItemStack | None:
        if self._chest is None:
            return None
        mouse = pygame.mouse.get_pos()
        for i, rect in enumerate(self._layout(screen_size)[1]):
            if rect.collidepoint(mouse):
                return self._chest.slots[i]
        return None

    def draw(self, screen: pygame.Surface) -> None:
        if self._chest is None:
            return
        panel, rects = self._layout(screen.get_size())
        background = pygame.Surface(panel.size, pygame.SRCALPHA)
        background.fill((45, 30, 15, 170))
        screen.blit(background, panel)
        for i, rect in enumerate(rects):
            self._painter.draw_slot(screen, rect, self._chest.slots[i], False)