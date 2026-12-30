# Shown over the frozen game after you die

import pygame

class DeathScreen:
    def __init__(self) -> None:
        self._title: pygame.font.Font = pygame.font.Font(None, 90)
        self._text: pygame.font.Font = pygame.font.Font(None, 32)

    def button(self, screen_size: tuple[int, int]) -> pygame.Rect:
        rect = pygame.Rect(0, 0, 220, 48)
        rect.center = (screen_size[0] // 2, screen_size[1] // 2 + 70)
        return rect

    def draw(self, screen: pygame.Surface, cause: str) -> None:
        screen.fill((120, 45, 45), special_flags=pygame.BLEND_RGB_MULT)  # dim and redden
        x, y = screen.get_rect().center
        title = self._title.render("You died", True, "white")
        screen.blit(title, title.get_rect(center=(x, y - 60)))
        reason = self._text.render(f"Cause: {cause}", True, (230, 210, 210))
        screen.blit(reason, reason.get_rect(center=(x, y)))
        button = self.button(screen.get_size())
        hovered = button.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(screen, (110, 40, 40) if hovered else (60, 25, 25), button)
        pygame.draw.rect(screen, "white", button, 2)
        label = self._text.render("Respawn (Enter)", True, "white")
        screen.blit(label, label.get_rect(center=button.center))