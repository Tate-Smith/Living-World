# The open inventory: clicking slots and showing tooltips

import pygame
from game.items.inventory import Inventory, ItemStack
from game.content.items import ITEMS
from game.content.tools import max_durability
from game.render.slots import SlotPainter, slot_rects, panel_rect, OPEN_SLOT

class InventoryScreen:
    def __init__(self, inventory: Inventory, painter: SlotPainter) -> None:
        self._inventory: Inventory = inventory
        self._painter: SlotPainter = painter
        self._open: bool = False
        self._font: pygame.font.Font = pygame.font.Font(None, 22)

    def is_open(self) -> bool:
        return self._open

    def toggle(self) -> None:
        if self._open:
            self.close()
        else:
            self._open = True

    def close(self) -> None:
        self._inventory.return_held()
        self._open = False

    def draw_tooltip(self, screen: pygame.Surface, stack: ItemStack) -> None:
        # Lets other panels, like chests, show the same tooltip
        self._tooltip(screen, stack, pygame.mouse.get_pos())

    def click(self, position: tuple[int, int], button: int, screen_size: tuple[int, int]) -> bool:
        # Returns False if the click was outside the panel
        for i, rect in slot_rects(screen_size, backpack=True):
            if rect.collidepoint(position):
                if button == 1:
                    self._inventory.left_click(i)
                else:
                    self._inventory.right_click(i)
                return True
        return panel_rect(screen_size).collidepoint(position)

    def draw(self, screen: pygame.Surface) -> None:
        panel = panel_rect(screen.get_size())
        background = pygame.Surface(panel.size, pygame.SRCALPHA)
        background.fill((15, 15, 15, 140))  # last number is opacity
        screen.blit(background, panel)
        mouse = pygame.mouse.get_pos()
        hovered: ItemStack | None = None
        for i, rect in slot_rects(screen.get_size(), backpack=True):
            stack = self._inventory.get_slot(i)
            self._painter.draw_slot(screen, rect, stack, i == self._inventory.get_selected_index())
            if rect.collidepoint(mouse):
                hovered = stack
        held = self._inventory.get_held()
        if held:  # follows the mouse
            rect = pygame.Rect(0, 0, OPEN_SLOT, OPEN_SLOT)
            rect.center = mouse
            self._painter.draw_stack(screen, rect, held)
        elif hovered:
            self._tooltip(screen, hovered, mouse)

    def draw_hotbar_tooltip(self, screen: pygame.Surface) -> None:
        # For when the inventory is closed
        if not pygame.mouse.get_focused():
            return
        mouse = pygame.mouse.get_pos()
        for i, rect in slot_rects(screen.get_size(), backpack=False):
            stack = self._inventory.get_slot(i)
            if stack and rect.collidepoint(mouse):
                self._tooltip(screen, stack, mouse)

    def _tooltip(self, screen: pygame.Surface, stack: ItemStack, mouse: tuple[int, int]) -> None:
        item = ITEMS.get(stack.item_id)
        if item is None:
            return
        texts: list[str] = [item.name, item.category.value, item.description]
        full = max_durability(stack.item_id)
        if full is not None:  # only tools have durability
            texts.append(f"Durability: {stack.durability}/{full}")
        lines = [self._font.render(text, True, "white") for text in texts]
        box = pygame.Rect(mouse[0] + 14, mouse[1] + 14, max(line.get_width() for line in lines) + 12, len(lines) * 18 + 10)
        if box.bottom > screen.get_height():  # near the bottom, so show it above the mouse
            box.bottom = mouse[1] - 8
        box.clamp_ip(screen.get_rect())  # keep it on screen
        pygame.draw.rect(screen, "black", box)
        for row, line in enumerate(lines):
            screen.blit(line, (box.x + 6, box.y + 6 + row * 18))