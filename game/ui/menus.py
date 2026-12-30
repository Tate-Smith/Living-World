# Main menu, pause menu, settings and the new world screen.
# Menus only draws and reports clicks. Game decides what the actions do.

from enum import Enum, auto
import pygame
from game.core.game_settings import GameSettings, SETTINGS, WORLD_OPTIONS, describe

BUTTON_WIDTH = 380
BUTTON_HEIGHT = 44
TITLES: dict[str, str] = {"main": "Living World", "pause": "Paused", "settings": "Settings", "new_world": "New World"}

class GameState(Enum):
    MAIN_MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    DEAD = auto()

class Menus:
    def __init__(self, settings: GameSettings, has_save: bool) -> None:
        self._settings: GameSettings = settings
        self._has_save: bool = has_save
        self._page: str = "main"
        self._previous: str = "main"  # where Back goes
        self._notice: str = ""
        self._world_options: dict[str, object] = {o.key: o.default for o in WORLD_OPTIONS}
        self._title: pygame.font.Font = pygame.font.Font(None, 80)
        self._text: pygame.font.Font = pygame.font.Font(None, 30)

    def open(self, page: str) -> None:
        self._page = page
        self._notice = ""

    def notify(self, text: str) -> None:
        self._notice = text

    def get_world_options(self) -> dict[str, object]:
        return dict(self._world_options)

    def _buttons(self) -> list[tuple[str, str]]:
        # (label, action) for the current page
        if self._page == "main":
            start = "Continue" if self._has_save else "Start"
            return [(start, "continue"), ("New World", "new_world"), ("Settings", "settings"), ("Quit", "quit")]
        if self._page == "pause":
            return [("Resume", "resume"), ("Save Game", "save"), ("Settings", "settings"), ("Main Menu", "main"), ("Quit Game", "quit")]
        if self._page == "settings":
            rows = [(f"{o.label}: {describe(self._settings.get(o.key))}", f"set:{o.key}") for o in SETTINGS]
            return rows + [("Back", "back")]
        rows = [(f"{o.label}: {describe(self._world_options[o.key])}", f"world:{o.key}") for o in WORLD_OPTIONS]
        return rows + [("Create World", "create"), ("Back", "back")]

    def _layout(self, screen_size: tuple[int, int]) -> list[tuple[str, str, pygame.Rect]]:
        buttons = self._buttons()
        # Rows squeeze together if the list outgrows the window
        step = min(56, (screen_size[1] - 170) // len(buttons))
        top = max(150, screen_size[1] // 2 - len(buttons) * step // 2 + 30)
        left = (screen_size[0] - BUTTON_WIDTH) // 2
        height = min(BUTTON_HEIGHT, step - 4)
        return [(label, action, pygame.Rect(left, top + i * step, BUTTON_WIDTH, height)) for i, (label, action) in enumerate(buttons)]

    def back(self) -> str | None:
        # The Esc key
        if self._page in ("settings", "new_world"):
            self.open(self._previous)
            return None
        return "resume" if self._page == "pause" else None

    def click(self, position: tuple[int, int], screen_size: tuple[int, int]) -> str | None:
        # Returns an action for Game, or None if the menu handled it
        for _, action, rect in self._layout(screen_size):
            if not rect.collidepoint(position):
                continue
            if action in ("settings", "new_world"):
                self._previous = self._page
                self.open(action)
            elif action == "back":
                self.back()
            elif action.startswith("set:"):
                self._settings.cycle(action[4:])
                return "settings_changed"
            elif action.startswith("world:"):
                key = action[6:]
                option = next(o for o in WORLD_OPTIONS if o.key == key)
                self._world_options[key] = option.next_after(self._world_options[key])
            else:
                return action
            return None
        return None

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill((90, 90, 90), special_flags=pygame.BLEND_RGB_MULT)  # dim the world
        layout = self._layout(screen.get_size())
        middle = screen.get_width() // 2
        title = self._title.render(TITLES[self._page], True, "white")
        screen.blit(title, title.get_rect(center=(middle, layout[0][2].top - 80)))
        note = self._notice
        if self._page == "new_world":
            note = "Your current save will be backed up first."
        if note:
            text = self._text.render(note, True, (255, 220, 110))
            screen.blit(text, text.get_rect(center=(middle, layout[0][2].top - 28)))
        mouse = pygame.mouse.get_pos()
        for label, _, rect in layout:
            pygame.draw.rect(screen, (85, 85, 95) if rect.collidepoint(mouse) else (40, 40, 48), rect)
            pygame.draw.rect(screen, "white", rect, 2)
            text = self._text.render(label, True, "white")
            screen.blit(text, text.get_rect(center=rect.center))