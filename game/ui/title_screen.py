# The menus shown when no world is loaded

import pygame
from game.core.display import apply_fullscreen
from game.core.game_settings import GameSettings
from game.core.settings import FPS
from game.systems.world_library import WorldInfo, list_worlds, create_world, delete_world
from game.ui.menus import Menus

BACKGROUND: tuple[int, int, int] = (60, 110, 75)

def run_title(settings: GameSettings, notice: str = "") -> WorldInfo | None:
    # Returns the world to play, or None to quit
    menus = Menus(settings, "main")
    menus.open("main")
    menus.notify(notice)
    menus.set_worlds(list_worlds())
    clock = pygame.time.Clock()
    screen = apply_fullscreen(settings.get("fullscreen"))

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                settings.cycle("fullscreen")
                screen = apply_fullscreen(settings.get("fullscreen"))
                continue
            action = menus.handle_event(event, screen.get_size())
            if action == "quit":
                return None
            if action == "play":
                return menus.get_chosen_world()
            if action == "create":
                return create_world(menus.get_text("name"), menus.get_text("seed"), menus.get_world_options())
            if action == "delete":
                delete_world(menus.get_chosen_world())
                menus.set_worlds(list_worlds())
                menus.open("worlds")
            elif action == "settings_changed":
                screen = apply_fullscreen(settings.get("fullscreen"))
        screen.fill(BACKGROUND)
        menus.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)

def draw_loading(name: str) -> None:
    # Building a world takes a few seconds, so say what's happening
    screen = pygame.display.get_surface()
    screen.fill((20, 25, 30))
    text = pygame.font.Font(None, 40).render(f"Loading {name}...", True, "white")
    screen.blit(text, text.get_rect(center=screen.get_rect().center))
    pygame.display.flip()