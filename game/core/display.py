# The window. It's opened once and shared by the title screen and every world.

import pygame
from game.core.settings import DISPLAY_WIDTH, DISPLAY_HEIGHT, GAME_TITLE

_fullscreen: bool = False

def open_window() -> pygame.Surface:
    pygame.init()
    pygame.display.set_caption(GAME_TITLE)
    return pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT), pygame.RESIZABLE)

def apply_fullscreen(wanted: bool) -> pygame.Surface:
    # Only toggles when the setting and the window disagree
    global _fullscreen
    if wanted != _fullscreen:
        pygame.display.toggle_fullscreen()
        _fullscreen = wanted
    return pygame.display.get_surface()