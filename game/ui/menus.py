# Title screen, world list, new world, settings and pause menus.
# Menus only draws and reports what was chosen. Others decide what that does.

from enum import Enum, auto
import pygame
from game.core.game_settings import GameSettings, SETTINGS, WORLD_FIELDS, WORLD_OPTIONS, describe
from game.systems.world_library import WorldInfo

BUTTON_WIDTH = 420
BUTTON_HEIGHT = 44
WORLDS_PER_PAGE = 5
TITLES: dict[str, str] = {"main": "Living World", "pause": "Paused", "settings": "Settings",
                          "worlds": "Your Worlds", "new_world": "New World", "delete": "Delete World?"}
BACK_TO: dict[str, str] = {"worlds": "main", "new_world": "worlds", "delete": "worlds"}

class GameState(Enum):
    PLAYING = auto()
    PAUSED = auto()
    DEAD = auto()

class Menus:
    def __init__(self, settings: GameSettings, page: str = "pause") -> None:
        self._settings: GameSettings = settings
        self._page: str = page
        self._previous: str = page  # where Back goes from Settings
        self._notice: str = ""
        self._worlds: list[WorldInfo] = []
        self._chosen: WorldInfo | None = None
        self._deleting: bool = False  # True = clicking a world deletes it
        self._first: int = 0          # first world shown
        self._text_values: dict[str, str] = {}
        self._world_options: dict[str, object] = {}
        self._focus: str = WORLD_FIELDS[0].key
        self._title: pygame.font.Font = pygame.font.Font(None, 80)
        self._text: pygame.font.Font = pygame.font.Font(None, 30)

    # ---------- Talking to the caller ----------

    def open(self, page: str) -> None:
        self._page = page
        self._notice = ""
        if page == "new_world":  # start with empty boxes every time
            self._text_values = {field.key: "" for field in WORLD_FIELDS}
            self._world_options = {o.key: o.default for o in WORLD_OPTIONS}
            self._focus = WORLD_FIELDS[0].key

    def notify(self, text: str) -> None:
        self._notice = text

    def set_worlds(self, worlds: list[WorldInfo]) -> None:
        self._worlds = worlds
        self._first = 0

    def get_chosen_world(self) -> WorldInfo | None:
        return self._chosen

    def get_text(self, key: str) -> str:
        return self._text_values[key]

    def get_world_options(self) -> dict[str, object]:
        return dict(self._world_options)

    # ---------- Layout ----------

    def _buttons(self) -> list[tuple[str, str]]:
        # (label, action) for the current page
        if self._page == "main":
            return [("Play", "worlds"), ("Settings", "settings"), ("Quit", "quit")]
        if self._page == "pause":
            return [("Resume", "resume"), ("Save Game", "save"), ("Settings", "settings"), ("Main Menu", "main"), ("Quit Game", "quit")]
        if self._page == "settings":
            rows = [(f"{o.label}: {describe(self._settings.get(o.key))}", f"set:{o.key}") for o in SETTINGS]
            return rows + [("Back", "back")]
        if self._page == "delete":
            return [(f"Yes, delete {self._chosen.name}", "delete"), ("No, keep it", "back")]
        if self._page == "new_world":
            rows = [("", f"field:{field.key}") for field in WORLD_FIELDS]
            rows += [(f"{o.label}: {describe(self._world_options[o.key])}", f"world:{o.key}") for o in WORLD_OPTIONS]
            return rows + [("Create World", "create"), ("Back", "back")]
        rows = []
        for i, world in enumerate(self._worlds[self._first:self._first + WORLDS_PER_PAGE], self._first):
            detail = "damaged" if world.error else f"seed {world.seed}"
            prefix = "DELETE: " if self._deleting else ""
            rows.append((f"{prefix}{world.name}  ({detail})", f"pick:{i}"))
        if len(self._worlds) > WORLDS_PER_PAGE:
            rows.append(("More worlds", "more"))
        rows.append(("New World", "new_world"))
        if self._worlds:
            rows.append(("Cancel deleting" if self._deleting else "Delete a world", "toggle_delete"))
        return rows + [("Back", "back")]

    def _layout(self, screen_size: tuple[int, int]) -> list[tuple[str, str, pygame.Rect]]:
        buttons = self._buttons()
        # Rows squeeze together if the list outgrows the window
        step = min(56, (screen_size[1] - 170) // len(buttons))
        top = max(150, screen_size[1] // 2 - len(buttons) * step // 2 + 30)
        left = (screen_size[0] - BUTTON_WIDTH) // 2
        height = min(BUTTON_HEIGHT, step - 4)
        return [(label, action, pygame.Rect(left, top + i * step, BUTTON_WIDTH, height))
                for i, (label, action) in enumerate(buttons)]

    # ---------- Input ----------

    def handle_event(self, event: pygame.event.Event, screen_size: tuple[int, int]) -> str | None:
        # Returns an action for the caller, or None if the menu dealt with it
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for _, action, rect in self._layout(screen_size):
                if rect.collidepoint(event.pos):
                    return self._press(action)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return self._back()
            if self._page == "new_world":
                return self._type(event)
        return None

    def _back(self) -> str | None:
        if self._page == "pause":
            return "resume"
        if self._page == "settings":
            self.open(self._previous)
        elif self._page in BACK_TO:
            self._deleting = False
            self.open(BACK_TO[self._page])
        return None

    def _press(self, action: str) -> str | None:
        if action in ("settings", "worlds", "new_world"):
            self._previous = self._page
            self._deleting = False
            self.open(action)
        elif action == "back":
            return self._back()
        elif action == "toggle_delete":
            self._deleting = not self._deleting
        elif action == "more":
            self._first += WORLDS_PER_PAGE
            if self._first >= len(self._worlds):
                self._first = 0
        elif action.startswith("set:"):
            self._settings.cycle(action[4:])
            return "settings_changed"
        elif action.startswith("field:"):
            self._focus = action[6:]
        elif action.startswith("world:"):
            key = action[6:]
            option = next(o for o in WORLD_OPTIONS if o.key == key)
            self._world_options[key] = option.next_after(self._world_options[key])
        elif action.startswith("pick:"):
            self._chosen = self._worlds[int(action[5:])]
            if self._deleting:
                self.open("delete")
            elif self._chosen.error:
                self.notify(f"Can't load: {self._chosen.error}")
            else:
                return "play"
        else:
            if action == "delete":
                self._deleting = False
            return action
        return None

    def _type(self, event: pygame.event.Event) -> str | None:
        keys = [field.key for field in WORLD_FIELDS]
        field = WORLD_FIELDS[keys.index(self._focus)]
        text = self._text_values[field.key]
        if event.key == pygame.K_RETURN:
            return "create"
        if event.key == pygame.K_TAB:
            self._focus = keys[(keys.index(self._focus) + 1) % len(keys)]
        elif event.key == pygame.K_BACKSPACE:
            self._text_values[field.key] = text[:-1]
        elif event.unicode.isprintable() and len(text) < field.max_length:
            self._text_values[field.key] = text + event.unicode
        return None

    # ---------- Drawing ----------

    def _draw_field(self, screen: pygame.Surface, key: str, rect: pygame.Rect) -> None:
        field = next(f for f in WORLD_FIELDS if f.key == key)
        value = self._text_values[key]
        focused = key == self._focus
        pygame.draw.rect(screen, (15, 15, 20), rect)
        pygame.draw.rect(screen, (255, 220, 110) if focused else (130, 130, 130), rect, 2)
        cursor = "_" if focused and pygame.time.get_ticks() // 500 % 2 else ""
        shown = value + cursor if value or focused else f"({field.hint})"
        color = "white" if value or focused else (140, 140, 140)
        text = self._text.render(f"{field.label}: {shown}", True, color)
        screen.blit(text, text.get_rect(midleft=(rect.x + 12, rect.centery)))

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill((90, 90, 90), special_flags=pygame.BLEND_RGB_MULT)  # dim what's behind
        layout = self._layout(screen.get_size())
        middle = screen.get_width() // 2
        title = self._title.render(TITLES[self._page], True, "white")
        screen.blit(title, title.get_rect(center=(middle, layout[0][2].top - 80)))
        if self._notice:
            note = self._text.render(self._notice, True, (255, 220, 110))
            screen.blit(note, note.get_rect(center=(middle, layout[0][2].top - 28)))
        mouse = pygame.mouse.get_pos()
        for label, action, rect in layout:
            if action.startswith("field:"):
                self._draw_field(screen, action[6:], rect)
                continue
            pygame.draw.rect(screen, (85, 85, 95) if rect.collidepoint(mouse) else (40, 40, 48), rect)
            pygame.draw.rect(screen, "white", rect, 2)
            text = self._text.render(label, True, "white")
            screen.blit(text, text.get_rect(center=rect.center))