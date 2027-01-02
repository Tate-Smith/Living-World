# The minimap underground: the tunnels, pools, walls and exits around you

import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.world.world import World

SIZE: int = 220    # on screen, the same as the surface minimap
SPAN: int = 110    # tiles shown, so each one is 2 pixels
REDRAW: int = 8    # tiles you move before it's worked out again

class CaveMap:
    def __init__(self) -> None:
        self._image: pygame.Surface | None = None
        self._center: tuple[int, int] = (0, 0)
        self._edits: int = 0

    def draw_sites(self, screen: pygame.Surface, position: pygame.Vector2,
                   sites: list[tuple[int, int, tuple[int, int, int]]]) -> None:
        area = pygame.Rect(screen.get_width() - SIZE - 10, 10, SIZE, SIZE)
        for x, y, color in sites:
            dx = (x - position.x / BLOCK_SIZE + WORLD_WIDTH / 2) % WORLD_WIDTH - WORLD_WIDTH / 2
            dy = (y - position.y / BLOCK_SIZE + WORLD_HEIGHT / 2) % WORLD_HEIGHT - WORLD_HEIGHT / 2
            cx, cy = area.centerx + dx * SIZE / SPAN, area.centery + dy * SIZE / SPAN
            if area.inflate(-8, -8).collidepoint(cx, cy):
                pygame.draw.circle(screen, color, (cx, cy), 4)

    def draw(self, screen: pygame.Surface, world: World, position: pygame.Vector2) -> None:
        x, y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        moved = max(abs(x - self._center[0]), abs(y - self._center[1]))
        edits = world.cave_edit_count()
        if self._image is None or moved >= REDRAW or edits != self._edits:
            self._center, self._edits = (x, y), edits
            colors = world.cave_map(x - SPAN // 2, y - SPAN // 2, SPAN)
            small = pygame.surfarray.make_surface(colors.swapaxes(0, 1))
            self._image = pygame.transform.scale(small, (SIZE, SIZE))
        left, top = screen.get_width() - SIZE - 10, 10
        # Slide the picture by how far you've walked since it was made
        dx = (x - self._center[0] + WORLD_WIDTH // 2) % WORLD_WIDTH - WORLD_WIDTH // 2
        dy = (y - self._center[1] + WORLD_HEIGHT // 2) % WORLD_HEIGHT - WORLD_HEIGHT // 2
        area = pygame.Rect(left, top, SIZE, SIZE)
        screen.fill((0, 0, 0), area)
        screen.set_clip(area)
        screen.blit(self._image, (left - dx * SIZE // SPAN, top - dy * SIZE // SPAN))
        screen.set_clip(None)
        pygame.draw.rect(screen, "black", area, 2)
        pygame.draw.circle(screen, "white", area.center, 5)
        pygame.draw.circle(screen, "red", area.center, 3)