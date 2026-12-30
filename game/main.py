import pygame
from game.core.game import Game

def main() -> None:
    game = Game()
    while game.run() == "new_world":
        # Build everything again, so nothing carries over from the old world
        game = Game(start_playing=True, world_options=game.get_new_world_options())
    pygame.quit()

if __name__ == "__main__":
    main()