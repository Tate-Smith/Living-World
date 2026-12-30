# The recipe list beside the open inventory

import pygame
from game.items.inventory import Inventory
from game.content.recipes import RECIPES, Recipe, recipe_costs
from game.content.items import display_name
from game.render.slots import SlotPainter, panel_rect

WIDTH = 320
ROW = 44
PAD = 8

class CraftingScreen:
    def __init__(self, inventory: Inventory, painter: SlotPainter) -> None:
        self._inventory: Inventory = inventory
        self._painter: SlotPainter = painter
        self._font: pygame.font.Font = pygame.font.Font(None, 18)

    def _layout(self, screen_size: tuple[int, int]) -> tuple[pygame.Rect, list[tuple[Recipe, pygame.Rect]]]:
        beside = panel_rect(screen_size)
        panel = pygame.Rect(beside.right + 8, beside.y, WIDTH, len(RECIPES) * ROW + PAD * 2)
        panel.clamp_ip(pygame.Rect((0, 0), screen_size))  # stay on small windows
        rows = [(recipe, pygame.Rect(panel.x + PAD, panel.y + PAD + i * ROW, WIDTH - PAD * 2, ROW - 4)) for i, recipe in enumerate(RECIPES)]
        return panel, rows

    def click(self, position: tuple[int, int], screen_size: tuple[int, int]) -> str | None:
        # None = the click wasn't on this panel
        panel, rows = self._layout(screen_size)
        if not panel.collidepoint(position):
            return None
        for recipe, rect in rows:
            if rect.collidepoint(position):
                return self._craft(recipe)
        return ""

    def _craft(self, recipe: Recipe) -> str:
        costs = recipe_costs(recipe, self._inventory)
        if costs is None:
            return "Missing ingredients"
        if not self._inventory.craft(costs, recipe.output, recipe.amount):
            return "No room in your inventory"
        return f"Crafted {recipe.amount} {display_name(recipe.output)}"

    def draw(self, screen: pygame.Surface) -> None:
        panel, rows = self._layout(screen.get_size())
        background = pygame.Surface(panel.size, pygame.SRCALPHA)
        background.fill((15, 15, 15, 170))
        screen.blit(background, panel)
        for recipe, rect in rows:
            ready = recipe_costs(recipe, self._inventory) is not None
            hovered = rect.collidepoint(pygame.mouse.get_pos())
            pygame.draw.rect(screen, (255, 220, 110) if ready and hovered else (90, 90, 90), rect, 1)
            icon = pygame.transform.scale(self._painter.icon(recipe.output), (32, 32))
            screen.blit(icon, (rect.x + 4, rect.y + 4))
            color = (255, 255, 255) if ready else (135, 135, 135)  # gray = can't yet
            title = f"{display_name(recipe.output)} x{recipe.amount}"
            needs = ", ".join(" or ".join(f"{n} {display_name(i)}" for i, n in group) for group in recipe.ingredients)
            screen.blit(self._font.render(title, True, color), (rect.x + 42, rect.y + 6))
            screen.blit(self._font.render(needs, True, color), (rect.x + 42, rect.y + 23))