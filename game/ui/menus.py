import pygame

class Menus:
    def __init__(self, game):
        self._current_menu: str = "main" # Current menu being displayed

    def handle_input(self, event : pygame.event.Event):
        # Handle input events for the current menu
        pass

    def update(self, dt : float):
        # Update the current menu state
        pass

    def draw(self, screen : pygame.Surface):
        # Draw the current menu to the screen
        pass