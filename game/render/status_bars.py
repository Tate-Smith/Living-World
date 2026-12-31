# Health, hunger and stamina bars, plus the red edge when hurt

import math
import pygame
from game.core import survival_settings as rules
from game.player.vitals import Vitals
from game.config.game import GAME

WIDTH = 200
HEIGHT = 16

class StatusBars:
    def __init__(self) -> None:
        self._font: pygame.font.Font = pygame.font.Font(None, 18)

    def draw(self, screen: pygame.Surface, vitals: Vitals) -> None:
        bars = (("Health", vitals.health, rules.MAX_HEALTH, (200, 55, 55)), ("Hunger", vitals.hunger, rules.MAX_HUNGER, (200, 140, 50)),
            ("Stamina", vitals.stamina, rules.MAX_STAMINA, (70, 165, 90)),
        )
        # On narrow windows the hotbar reaches the left side, so sit higher
        top = screen.get_height() - (122 if screen.get_width() >= 820 else 180)

        full_breath = GAME.underwater.breath_seconds
        if vitals.breath < full_breath:  # only shown while it matters
            bars = (("Breath", vitals.breath, full_breath, (70, 150, 220)),) + bars
            top -= 20

        for i, (name, value, full, color) in enumerate(bars):
            box = pygame.Rect(10, top + i * 20, WIDTH, HEIGHT)
            screen.fill((25, 25, 25), box)
            screen.fill(color, (box.x, box.y, int(WIDTH * value / full), HEIGHT))
            text = self._font.render(f"{name} {math.ceil(value)}/{int(full)}", True, "white")
            screen.blit(text, text.get_rect(midleft=(box.x + 6, box.centery)))
        if vitals.hurt_left > 0:
            pygame.draw.rect(screen, (200, 30, 30), screen.get_rect(), 6)