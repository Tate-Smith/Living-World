import traceback
import pygame
from game.core.display import open_window
from game.core.game import Game
from game.core.game_settings import GameSettings
from game.systems.world_library import move_old_save
from game.ui.title_screen import run_title, draw_loading
from game.content.check import check_content

def main() -> None:
    check_content()
    open_window()
    move_old_save()
    settings = GameSettings()
    notice = ""
    while info := run_title(settings, notice):
        notice = ""
        draw_loading(info.name)
        try:
            game = Game(pygame.display.get_surface(), settings, info)
        except Exception as error:  # show it in the menu; the file isn't touched
            traceback.print_exc()
            notice = f"Couldn't load {info.name}: {type(error).__name__}"
            continue
        if game.run() == "quit":
            break
    pygame.quit()

if __name__ == "__main__":
    main()