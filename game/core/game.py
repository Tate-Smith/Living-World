import pygame
from collections import deque
from game.core.settings import DISPLAY_WIDTH, DISPLAY_HEIGHT, FPS, GAME_TITLE, BLOCK_SIZE, WORLD_HEIGHT, WORLD_WIDTH, SEED, MAX_DT
from game.core.camera import Camera
from game.player.player import Player
from game.player.player_controller import PlayerController
from game.world.world import World
from game.render.minimap import Minimap
from game.systems.weather_system import WeatherSystem
from game.render.weather_view import WeatherView
from game.systems.wildfire import WildfireSystem
from game.systems.environment import Environment
from game.entities.animal_manager import AnimalManager
from game.player.harvesting import Harvester, Scavenger
from game.systems.save_system import SaveSystem
from game.systems.time_system import TimeSystem
from game.player.interaction import InteractionSystem, Target
from game.render.interaction_view import InteractionView
from game.items.inventory import Inventory
from game.items.registry import require_items
from game.world.resources import harvest_item_ids
from game.entities.species import SPECIES
from game.entities.survival import loot
from game.render.slots import SlotPainter, slot_rects
from game.ui.inventory_screen import InventoryScreen
from game.items.dropped import DroppedItems
from game.entities.animal import offset_to
from game.render.effects import HarvestEffects
from game.player.digging import Digger

YEAR_SECONDS = 120000  # one game year in real seconds (about 33 hours)
SAVE_PATH = "saves/world.json"  # delete this file to start over
AUTOSAVE_SECONDS = 60
SWING_TIME = 0.35  # seconds between hits
MESSAGE_SECONDS = 3.0  # how long a message stays on screen

class Game:
    # Owns all the objects and connects them
    def __init__(self):
        # pygame setup
        pygame.init()
        pygame.display.set_caption(GAME_TITLE)
        self._screen: pygame.Surface = pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT), pygame.RESIZABLE)
        self._clock: pygame.time.Clock = pygame.time.Clock()  # controls the frame rate
        self._running: bool = True

        # The world and the player
        self._world: World = World(seed=SEED)
        spawn: pygame.Vector2 = self._world.find_spawn()
        self._player: Player = Player(spawn.x, spawn.y)
        self._player.update()  # match the rect to the starting position
        self._controller: PlayerController = PlayerController(self._player)
        self._camera: Camera = Camera(*self._screen.get_size())
        self._camera.snap_to(self._player.get_position())  # start centered on the player
        self._font: pygame.font.Font = pygame.font.Font(None, 28)

        # Weather and the environment
        self._season: float = 0.0  # 0 to 1, one full year
        self._minimap: Minimap = Minimap(self._world.overview())
        self._weather: WeatherSystem = WeatherSystem(WORLD_WIDTH, WORLD_HEIGHT, SEED)
        self._weather_view: WeatherView = WeatherView()
        self._dt: float = 0.0
        self._damage_timer: float = 0.0
        self._fires: WildfireSystem = WildfireSystem()
        self._environment: Environment = Environment(WORLD_WIDTH, WORLD_HEIGHT)
        self._time: TimeSystem = TimeSystem()

        # Harvesting and animals
        # Check that everything that can drop is a registered item
        require_items(harvest_item_ids() + ["sand"] + [resource for species in SPECIES for resource, _ in loot(species)])   
        self._drops: DroppedItems = DroppedItems()
        self._inventory: Inventory = Inventory()
        self._painter: SlotPainter = SlotPainter()
        self._inventory_screen: InventoryScreen = InventoryScreen(self._inventory, self._painter)
        self._effects: HarvestEffects = HarvestEffects()
        self._cooldown: float = 0.0
        self._holding: bool = False
        self._harvester: Harvester = Harvester(self._inventory, self._world, self._drops, self._effects)
        self._message: str = ""  # what the last harvest did
        self._message_left: float = 0.0
        self._queued: bool = False  # a press waiting for the swing to finish
        self._animals: AnimalManager = AnimalManager(SEED)
        # Must be created before _load_game(), which restores the dug patches
        self._digger: Digger = Digger(self._inventory, self._world, self._drops)
        self._interaction: InteractionSystem = InteractionSystem([Scavenger(self._animals, self._inventory, self._drops), self._harvester, self._digger])
        self._interaction_view: InteractionView = InteractionView()

        # Debug menu
        self._show_chunks: bool = False
        self._frame_times: deque = deque(maxlen=120)  # last 120 frames, about 2 seconds

        # Saving
        self._saves: SaveSystem = SaveSystem(SAVE_PATH, SEED)
        self._autosave_timer: float = AUTOSAVE_SECONDS
        self._paused: bool = False
        self._load_game()  # must come after every system exists

    def _save_game(self):
        # Each system says what it needs remembered
        pos = self._player.get_position()
        self._saves.save({
            "player": [pos.x, pos.y],
            "season": self._season,
            "time": self._time.get_time(),
            "inventory": self._inventory.get_state(),
            "world": self._world.get_state(),
            "environment": self._environment.get_state(),
            "animals": self._animals.get_state(),
            "drops": self._drops.get_state(),
            "dug": self._digger.get_state(),
        })

    def _load_game(self):
        data = self._saves.load()
        if data is None:
            return  # a new game

        # Only load what the file has, so older saves survive new features
        self._season = data.get("season", self._season)
        if "time" in data:
            self._time.set_time(data["time"])
        loaders = (
            ("inventory", self._inventory.load_state),
            ("world", self._world.load_state),
            ("environment", self._environment.load_state),
            ("animals", self._animals.load_state),
            ("drops", self._drops.load_state),
            ("dug", self._digger.load_state),
        )
        for key, load_state in loaders:
            if key in data:
                load_state(data[key])
        if "player" in data:
            self._player.set_position(*data["player"])
        self._camera.snap_to(self._player.get_position())
        for stack in self._inventory.take_overflow():  # whatever didn't fit
            self._drops.drop(stack.item_id, stack.amount, self._player.get_position(), durability=stack.durability)

    def run(self):
        # Main game loop
        self._running = True
        dt: float = 0.0  # seconds since the last frame

        while self._running:
            self.handle_events()
            if self._paused:
                self._dt = 0.0  # freezes rain and snow too
            else:
                self.update(dt)
            self.draw()
            # Keep ticking while paused, so dt doesn't pile up
            dt = min(self._clock.tick(FPS) / 1000, MAX_DT)
        self._save_game()  # save on the way out
        pygame.quit()

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
            elif event.type == pygame.KEYDOWN:
                self._handle_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and not self._paused:
                self._handle_click(event.pos, event.button)
            elif event.type == pygame.MOUSEWHEEL and not self._paused:
                self._inventory.scroll(-event.y)

    def _handle_click(self, position: tuple[int, int], button: int) -> None:
        if button not in (1, 3):  # left and right only
            return
        if self._inventory_screen.is_open():
            used = self._inventory_screen.click(position, button, self._screen.get_size())
            if not used and button == 1 and self._inventory.get_held():
                self._drop(True)  # clicked outside, so throw it out
            return
        if button != 1:
            return
        for i, rect in slot_rects(self._screen.get_size(), backpack=False):
            if rect.collidepoint(position):
                self._inventory.select(i)
                return
        self._interact()

    def _say(self, text: str) -> None:
        self._message = text
        self._message_left = MESSAGE_SECONDS

    def _interact(self) -> None:
        if self._inventory_screen.is_open():
            return
        if self._cooldown > 0:
            self._queued = True  # do it as soon as the swing finishes
            return
        target = self._current_target()
        if target is None:
            self._say("Nothing in reach")
            return
        self._say(target.action())
        self._cooldown = SWING_TIME
        self._holding = target.repeat

    def _update_holding(self, dt: float) -> None:
        self._cooldown = max(0.0, self._cooldown - dt)
        if self._holding and not (pygame.key.get_pressed()[pygame.K_e] or pygame.mouse.get_pressed()[0]):
            self._holding = False  # button let go
        if self._cooldown == 0 and (self._queued or self._holding):
            self._queued = False
            self._interact()

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            if self._inventory_screen.is_open():
                self._close_inventory()  # Esc closes this before it pauses
            else:
                self._paused = not self._paused
        elif key == pygame.K_TAB and not self._paused:
            if self._inventory_screen.is_open():
                self._close_inventory()
            else:
                self._inventory_screen.toggle()
        elif key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif key == pygame.K_c:
            self._show_chunks = not self._show_chunks
        elif key == pygame.K_m:
            self._minimap.toggle()
        elif key == pygame.K_MINUS:
            self._minimap.zoom(1)
        elif key == pygame.K_EQUALS:
            self._minimap.zoom(-1)
        elif key == pygame.K_F9:
            self._save_game()
            self._say("Game saved")
        elif key == pygame.K_F1 and not self._paused:  # TEMPORARY until crafting
            for tool in ("axe", "pickaxe", "shovel"):
                self._inventory.add(tool)
            self._say("Tools added")
        elif key == pygame.K_e and not self._paused:
            self._interact()
        elif pygame.K_1 <= key <= pygame.K_9 and not self._paused:
            self._inventory.select(key - pygame.K_1)
        elif key == pygame.K_q and not self._paused:
            self._drop(bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))  # Shift = whole stack

    def _close_inventory(self) -> None:
        self._inventory_screen.close()
        if self._inventory.get_held():  # no room to put it back
            self._drop(True)

    def _drop(self, whole_stack: bool) -> None:
        stack = self._inventory.take_for_drop(whole_stack)
        if stack is None:
            return
        player = self._player.get_position()
        cursor = pygame.Vector2(pygame.mouse.get_pos()) + self._camera.get_offset()
        direction = offset_to(player, cursor)
        if direction.length_squared() == 0:
            direction = pygame.Vector2(0, 1)
        spot = player + direction.normalize() * 48  # toss it toward the mouse
        if self._world.collides(spot, 6):
            spot = player  # don't throw it into a tree or a wall
        self._drops.drop(stack.item_id, stack.amount, spot, player, stack.durability)

    def _current_target(self) -> Target | None:
        cursor = None
        if pygame.mouse.get_focused():  # only if the mouse is over the window
            # Screen position + camera offset = world position
            cursor = pygame.Vector2(pygame.mouse.get_pos()) + self._camera.get_offset()
        return self._interaction.find(self._player.get_position(), cursor)

    def _draw_pause(self):
        # Dim the frozen game and put a label in the middle
        self._make_solid()
        self._screen.fill((110, 110, 110), special_flags=pygame.BLEND_RGB_MULT)
        label = self._font.render("Paused - press Esc to resume", True, "white")
        self._screen.blit(label, label.get_rect(center=self._screen.get_rect().center))

    def _make_solid(self) -> None:
        # Marks every screen pixel solid, so see-through images and text
        # drawn next blend properly. Colors don't change.
        self._screen.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_ADD)

    def update(self, dt: float):
        # Player movement
        self._controller.handle_input(dt * self._weather.get_speed_factor(), self._world)
        self._dt = dt
        tile = self._player.get_position() / BLOCK_SIZE
        self._effects.update(dt)
        self._digger.update(dt)
        self._update_holding(dt)

        # Weather and storms
        self._weather.update(dt, tile.x, tile.y, self._season)
        pull = pygame.Vector2(self._weather.get_pull(tile.x, tile.y))
        if pull.length_squared() > 0:
            self._player.move(pull / 300, dt, self._world)  # 300 = player speed
        self._damage_timer -= dt
        if self._damage_timer <= 0:  # storm damage a few times a second
            self._damage_timer = 0.15
            self._world.damage(self._weather.get_damage(tile.x, tile.y))
        self._fires.update(dt, tile.x, tile.y, self._weather, self._world)
        self._environment.update(dt, tile.x, tile.y, self._weather, self._world, self._season)

        # Wrap around the world, follow with the camera, load chunks
        self._camera.shift(self._player.wrap(self._world.size_px()))
        self._player.update()
        got = self._drops.update(dt, self._player.get_position(), self._inventory)
        if got:
            self._say(got)
        self._camera.adjust_center(*self._screen.get_size())
        self._camera.update(player_pos=self._player.get_position(), dt=dt)
        self._world.update(self._screen.get_size(), self._camera)

        # Animals, then the clock
        self._animals.update(dt, self._player.get_position(), self._world, self._fires.get_fires(), self._weather, self._season,
                             self._time.is_night())
        self._season = (self._season + dt / YEAR_SECONDS) % 1
        self._time.update(dt)

        self._message_left -= dt
        if self._message_left <= 0:
            self._message = ""

        self._autosave_timer -= dt
        if self._autosave_timer <= 0:
            self._autosave_timer = AUTOSAVE_SECONDS
            self._save_game()

    def draw(self):
        # Order matters: later things appear on top
        self._screen.fill("black")
        self._world.draw(self._screen, self._camera)
        self._world.draw_waves(self._screen, self._camera, self._weather.get_wave_strength())
        self._digger.draw(self._screen, self._camera)
        self._make_solid()  # for dropped items
        feet = self._camera.apply(self._player.get_position()).y + 8
        self._world.draw_tall(self._screen, self._camera, feet, self._player.draw, self._animals.get_drawables(self._screen, self._camera), self._effects.shake_offset)
        self._effects.draw(self._screen, self._camera)
        self._weather_view.draw(self._screen, self._camera, self._weather, self._dt)
        if self._time.get_darkness() > 0:  # night, drawn under the fires so they glow
            self._screen.fill(self._time.get_tint(), special_flags=pygame.BLEND_RGB_MULT)
        self._weather_view.draw_fires(self._screen, self._camera, self._fires.get_fires())

        self._make_solid()  # for the HUD: prompt, text, hotbar and menus
        self._drops.draw(self._screen, self._camera, self._painter)

        if not self._paused and not self._inventory_screen.is_open():
            self._interaction_view.draw(self._screen, self._camera, self._current_target())

        # Coordinates and the clock
        pos: pygame.Vector2 = self._player.get_position()
        text: str = f"X: {int(pos.x // BLOCK_SIZE)}, Y: {WORLD_HEIGHT - 1 - int(pos.y // BLOCK_SIZE)}   {self._time.describe()}"
        self._screen.blit(self._font.render(text, True, "white", "black"), (10, 10))

        self._minimap.draw(self._screen, self._player.get_position(), self._world.size_px())
        self._minimap.draw_storms(self._screen, self._player.get_position(), self._world.size_px(),
                                  self._weather.get_storms() + self._fires.get_fires())

        # Debug menu
        # get_rawtime() is how long the last frame's work took, not counting the FPS wait
        self._frame_times.append(self._clock.get_rawtime())
        if self._show_chunks:
            self._world.draw_debug(self._screen, self._camera)
            lines: list = [
                f"FPS: {self._clock.get_fps():.0f}",
                f"Frame time: {self._clock.get_rawtime()} ms",
                f"Slowest recent: {max(self._frame_times)} ms",
                self._weather.describe(),
                self._environment.describe(),
                self._animals.describe(),
                self._world.describe_water(self._player.get_position()),
            ] + self._world.debug_info(self._player.get_position(), self._season)

            # Stack the lines under your X/Y text
            for i, line in enumerate(lines):
                image = self._font.render(line, True, "white", "black")
                self._screen.blit(image, (10, 36 + i * 22))

        if self._message:
            image = self._font.render(self._message, True, "white", "black")
            self._screen.blit(image, (10, self._screen.get_height() - 30))
        if self._inventory_screen.is_open():
            self._inventory_screen.draw(self._screen)
        else:
            self._painter.draw_hotbar(self._screen, self._inventory)
            if not self._paused:
                self._inventory_screen.draw_hotbar_tooltip(self._screen)
        if self._paused:
            self._draw_pause()
        pygame.display.flip()