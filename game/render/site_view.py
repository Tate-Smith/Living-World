# The journal of places you've found, opened with J

import pygame
from game.content.sites import SITE_TYPES
from game.core.settings import WORLD_HEIGHT
from game.world.sites import Site

ROW: int = 24
ROWS: int = 20  # newest discoveries shown

class Journal:
    def __init__(self) -> None:
        self._font: pygame.font.Font = pygame.font.Font(None, 26)
        self.open: bool = False

    def draw(self, screen: pygame.Surface, sites: list[Site]) -> None:
        if not self.open:
            return
        shown = sites[-ROWS:][::-1]
        panel = pygame.Rect(0, 0, 460, 80 + ROW * max(1, len(shown)))
        panel.center = screen.get_rect().center
        screen.fill((20, 20, 24), panel)
        pygame.draw.rect(screen, "white", panel, 2)
        title = self._font.render(f"Discoveries: {len(sites)}   (J to close)", True, "white")
        screen.blit(title, (panel.x + 16, panel.y + 16))
        if not shown:
            screen.blit(self._font.render("Nothing yet. Go exploring.", True, "gray"), (panel.x + 16, panel.y + 52))
        for i, site in enumerate(shown):
            kind = SITE_TYPES[site.kind]
            y = panel.y + 52 + i * ROW
            pygame.draw.circle(screen, kind.color, (panel.x + 24, y + 8), 6)
            text = f"{kind.name}   X {site.x}, Y {WORLD_HEIGHT - 1 - site.y}   ({kind.layer})"
            screen.blit(self._font.render(text, True, "white"), (panel.x + 40, y))