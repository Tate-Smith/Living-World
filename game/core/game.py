import random
from collections import deque
import pygame
from game.core.settings import FPS, BLOCK_SIZE, WORLD_HEIGHT, WORLD_WIDTH, MAX_DT
from game.core.display import apply_fullscreen
from game.systems.world_library import WorldInfo
from game.core import survival_settings as rules
from game.core.game_settings import GameSettings
from game.core.camera import Camera
from game.player.player import Player
from game.player.player_controller import PlayerController
from game.player.harvesting import Harvester, Scavenger
from game.player.digging import Digger
from game.player.furniture import Furniture
from game.player.interaction import InteractionSystem, Target, REACH
from game.player.vitals import Vitals
from game.world.world import World
from game.world.placed import PlacedObject
from game.content.resources import harvest_item_ids
from game.systems.weather_system import WeatherSystem
from game.systems.wildfire import WildfireSystem
from game.systems.environment import Environment
from game.systems.save_system import SaveSystem
from game.systems.time_system import TimeSystem
from game.systems.hazards import Hazards
from game.entities.animal import offset_to
from game.entities.animal_manager import AnimalManager
from game.content.species import SPECIES
from game.entities.survival import loot
from game.items.inventory import Inventory
from game.items.dropped import DroppedItems
from game.content.items import require_items, display_name
from game.content.recipes import recipe_item_ids
from game.render.minimap import Minimap
from game.render.weather_view import WeatherView
from game.render.interaction_view import InteractionView
from game.render.slots import SlotPainter, slot_rects
from game.render.effects import HarvestEffects
from game.render.placed_view import PlacedView
from game.render.status_bars import StatusBars
from game.render.death_screen import DeathScreen
from game.ui.inventory_screen import InventoryScreen
from game.ui.crafting_screen import CraftingScreen
from game.ui.chest_screen import ChestScreen
from game.ui.menus import Menus, GameState
from game.config.world import use_world_config, world_config_state
from game.world.reset import clear_generation_caches
from game.config.game import GAME
from game.config.simulation import SIM
from game.core.profiler import FrameProfiler
from game.player.diving import Diving
from game.world.layers import SURFACE, UNDERWATER, CAVES
from game.player.passages import Passages
from game.render.underwater_view import UnderwaterView
from game.player.mining import Miner
from game.content.cave_species import CAVE_SPECIES
from game.render.cave_map import CaveMap
from game.render.site_view import Journal
from game.player.discovery import Discoveries
from game.player.exploring import Explorer
from game.content.sites import SITE_TYPES

YEAR_SECONDS = SIM.time.year_seconds
AUTOSAVE_SECONDS = GAME.player.autosave_seconds
SWING_TIME = GAME.player.swing_seconds
MESSAGE_SECONDS = GAME.player.message_seconds

class CalmWeather:
    # No storms underground, so nothing pushes or frightens cave animals
    def get_storms(self) -> list:
        return []

    def get_pull(self, x: float, y: float) -> tuple[float, float]:
        return 0.0, 0.0

CALM = CalmWeather()

class Game:
    # Owns all the objects and connects them
    def __init__(self, screen: pygame.Surface, settings: GameSettings, info: WorldInfo) -> None:
        self._screen: pygame.Surface = screen
        self._settings: GameSettings = settings
        self._clock: pygame.time.Clock = pygame.time.Clock()  # controls the frame rate
        self._running: bool = True
        self._result: str = "quit"  # what run() returns

        # The save file holds this world's seed, so it's read first
        self._saves: SaveSystem = SaveSystem(info.path, info.name, info.seed)
        data: dict = self._saves.load()

        # The world and the player
        # Must happen before anything is generated
        use_world_config(data.get("world_config"))
        clear_generation_caches()
        self._world: World = World(seed=info.seed)
        if "spawn" in data:
            spawn = pygame.Vector2(data["spawn"])
        else:  # a world with a player but no spawn is from before spawns were saved
            spawn = self._world.find_spawn(grassland_only="player" in data)
        self._spawn: pygame.Vector2 = pygame.Vector2(spawn)  # where you respawn
        self._player: Player = Player(spawn.x, spawn.y)
        self._player.update()  # match the rect to the starting position
        self._controller: PlayerController = PlayerController(self._player)
        self._camera: Camera = Camera(*self._screen.get_size())
        self._camera.snap_to(self._player.get_position())  # start centered on the player
        self._font: pygame.font.Font = pygame.font.Font(None, 28)
        # Choices made on the New World screen. Saved with the world.
        self._world_options: dict = {}

        # Weather and the environment
        self._season: float = 0.0  # 0 to 1, one full year
        self._minimap: Minimap = Minimap(self._world.overview())
        self._weather: WeatherSystem = WeatherSystem(WORLD_WIDTH, WORLD_HEIGHT, info.seed)
        self._weather_view: WeatherView = WeatherView()
        self._dt: float = 0.0
        self._damage_timer: float = 0.0
        self._fires: WildfireSystem = WildfireSystem()
        self._environment: Environment = Environment(WORLD_WIDTH, WORLD_HEIGHT)
        self._time: TimeSystem = TimeSystem()

        # Items, harvesting and animals
        # Check that everything that can drop or be crafted is a registered item
        require_items(harvest_item_ids() + recipe_item_ids() + ["sand"] + [resource for species in SPECIES + CAVE_SPECIES for resource, _ in loot(species)])
        self._drops: DroppedItems = DroppedItems()
        self._inventory: Inventory = Inventory()
        self._painter: SlotPainter = SlotPainter()
        self._inventory_screen: InventoryScreen = InventoryScreen(self._inventory, self._painter)
        self._crafting_screen: CraftingScreen = CraftingScreen(self._inventory, self._painter)
        self._effects: HarvestEffects = HarvestEffects()
        self._cooldown: float = 0.0
        self._holding: bool = False
        self._queued: bool = False  # a press waiting for the swing to finish
        self._message: str = ""     # what the last action did
        self._message_left: float = 0.0
        self._animals: AnimalManager = AnimalManager(info.seed)
        self._harvester: Harvester = Harvester(self._inventory, self._world, self._drops, self._effects)
        self._digger: Digger = Digger(self._inventory, self._world, self._drops)
        self._furniture: Furniture = Furniture(self._inventory, self._world, self._drops)
        self._chest_screen: ChestScreen = ChestScreen(self._inventory, self._painter)
        self._furniture.on_open = self._open_chest
        self._placed_view: PlacedView = PlacedView()
        self._diving: Diving = Diving(self._world, self._player, self._drops)
        passages = Passages(self._world, self._player, self._diving.set_layer)
        # Underground animals are kept apart from the surface ones
        self._cave_animals: AnimalManager = AnimalManager(info.seed + 1, CAVE_SPECIES, SIM.animals.cave_group_chance)
        self._miner: Miner = Miner(self._inventory, self._world, self._drops, self._effects)
        self._cave_map: CaveMap = CaveMap()
        # Points of interest
        self._discoveries: Discoveries = Discoveries(self._world)
        self._journal: Journal = Journal()
        # What you can interact with depends on the layer you're on
        self._interactions: dict[str, InteractionSystem] = {
            SURFACE: InteractionSystem([Scavenger(self._animals, self._inventory, self._drops), self._harvester,
                                        self._digger, self._furniture, passages]),
            UNDERWATER: InteractionSystem([self._harvester]),
            CAVES: InteractionSystem([Scavenger(self._cave_animals, self._inventory, self._drops), self._harvester,
                                      self._miner, self._furniture, passages]),
        }
        self._interaction_view: InteractionView = InteractionView()
        self._underwater_view: UnderwaterView = UnderwaterView()

        # Survival
        self._vitals: Vitals = Vitals()
        explorer = Explorer(self._world, self._vitals, self._discoveries)
        for system in self._interactions.values():
            system.add_source(explorer)
        self._status_bars: StatusBars = StatusBars()
        self._hazards: Hazards = Hazards()
        self._death_screen: DeathScreen = DeathScreen()

        # Debug menu
        self._show_chunks: bool = False
        self._frame_times: deque = deque(maxlen=120)  # last 120 frames, about 2 seconds
        self._profiler: FrameProfiler = FrameProfiler(GAME.debug.profile_frames)
        self._debug_lines: list[str] = []
        self._debug_due: int = 0  # ticks (ms) when the text is next rebuilt

        # Saving and menus
        self._autosave_timer: float = AUTOSAVE_SECONDS
        self._load_game(data)  # must come after every system exists
        self._menus: Menus = Menus(self._settings)
        self._state: GameState = GameState.PLAYING
        self._apply_settings()
        self._save_game()  # a brand new world records its spawn right away

    # ---------- Saving ----------

    def _save_game(self) -> None:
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
            "placed": self._world.get_placed().get_state(),
            "vitals": self._vitals.get_state(),
            "world_options": self._world_options,
            "spawn": [self._spawn.x, self._spawn.y],
            "weather": self._weather.get_state(),
            "fires": self._fires.get_state(),
            "world_config": world_config_state(),
            "layer": self._world.get_layer(),
            "underwater": self._world.get_underwater_state(),
            "caves": self._world.get_cave_state(),
            "cave_animals": self._cave_animals.get_state(),
            "discoveries": self._discoveries.get_state(),
        })

    def _load_game(self, data: dict) -> None:
        # Only load what the file has, so older saves survive new features
        self._season = data.get("season", self._season)
        self._world_options = data.get("world_options", self._world_options)
        if "time" in data:
            self._time.set_time(data["time"])
        loaders = (
            ("inventory", self._inventory.load_state),
            ("world", self._world.load_state),
            ("environment", self._environment.load_state),
            ("animals", self._animals.load_state),
            ("drops", self._drops.load_state),
            ("dug", self._digger.load_state),
            ("placed", self._world.get_placed().load_state),
            ("vitals", self._vitals.load_state),
            ("weather", self._weather.load_state),
            ("fires", self._fires.load_state),
            ("underwater", self._world.load_underwater_state),
            ("caves", self._world.load_cave_state),
            ("cave_animals", self._cave_animals.load_state),
            ("discoveries", self._discoveries.load_state),
        )
        for key, load_state in loaders:
            if key in data:
                load_state(data[key])
        if "player" in data:
            self._diving.set_layer(data.get("layer", SURFACE))
            self._player.set_position(*data["player"])
            self._rescue_from_rock()
        self._camera.snap_to(self._player.get_position())
        for stack in self._inventory.take_overflow():  # whatever didn't fit
            self._drops.drop(stack.item_id, stack.amount, self._player.get_position(),
                             durability=stack.durability)

    def _rescue_from_rock(self) -> None:
        # Caves can change between versions, so a saved spot may now be solid
        position = self._player.get_position()
        if self._world.get_layer() != CAVES or not self._world.collides(position, 8):
            return
        x, y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        near = self._world.nearest_entrance(x, y)
        if near:
            self._player.set_position((x + near[0] + 0.5) * BLOCK_SIZE, (y - near[1] + 0.5) * BLOCK_SIZE)
            self._camera.snap_to(self._player.get_position())

    # ---------- Main loop and states ----------

    def run(self) -> str:
        # Returns "quit" or "main_menu"
        self._running = True
        dt: float = 0.0  # seconds since the last frame

        while self._running:
            self._profiler.begin_frame()
            self.handle_events()
            if self._state is GameState.PLAYING:
                self.update(dt)
            else:
                self._dt = 0.0  # freezes rain and snow too
            self.draw()
            done = self._profiler.end_frame(self._screen.get_size())
            if done:
                self._say(done)
            # Keep ticking while frozen, so dt doesn't pile up
            dt = min(self._clock.tick(FPS) / 1000, MAX_DT)
        self._save_game()  # save on the way out
        return self._result

    def _apply_settings(self) -> None:
        self._minimap.set_visible(self._settings.get("minimap"))
        self._screen = apply_fullscreen(self._settings.get("fullscreen"))

    def _pause(self) -> None:
        self._holding = self._queued = False
        self._state = GameState.PAUSED
        self._menus.open("pause")

    def _menu_action(self, action: str | None) -> None:
        if action == "resume":
            self._state = GameState.PLAYING
        elif action == "save":
            self._save_game()
            self._menus.notify("Game saved")
        elif action in ("main", "quit"):
            self._close_inventory()
            self._result = "main_menu" if action == "main" else "quit"
            self._running = False
        elif action == "settings_changed":
            self._apply_settings()

    def _handle_menu_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self._settings.cycle("fullscreen")
            self._apply_settings()
        else:
            self._menu_action(self._menus.handle_event(event, self._screen.get_size()))

    # ---------- Input ----------

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
            elif self._state is GameState.DEAD:
                self._handle_death_event(event)
            elif self._state is GameState.PAUSED:
                self._handle_menu_event(event)
            elif event.type == pygame.KEYDOWN:
                self._handle_key(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._handle_click(event.pos, event.button)
            elif event.type == pygame.MOUSEWHEEL:
                self._inventory.scroll(-event.y)

    def _handle_death_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            self._respawn()
        elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
              and self._death_screen.button(self._screen.get_size()).collidepoint(event.pos)):
            self._respawn()

    def _handle_click(self, position: tuple[int, int], button: int) -> None:
        if button not in (1, 3):  # left and right only
            return
        size = self._screen.get_size()
        if self._inventory_screen.is_open():
            if self._chest_screen.click(position, button, size):
                return
            if button == 1 and self._chest_screen.get_chest() is None:  # no crafting in a chest
                message = self._crafting_screen.click(position, size)
                if message is not None:
                    if message:
                        self._say(message)
                    return
            used = self._inventory_screen.click(position, button, size)
            if not used and button == 1 and self._inventory.get_held():
                self._drop(True)  # clicked outside, so throw it out
            return
        if button == 3:  # right-click eats or places
            if self._eat() or self._diving.is_underwater():
                return
            cursor = pygame.Vector2(position) + self._camera.get_offset()
            message = self._furniture.place(self._player.get_position(), cursor)
            if message:
                self._say(message)
            return
        if self._settings.get("hud"):
            for i, rect in slot_rects(size, backpack=False):
                if rect.collidepoint(position):
                    self._inventory.select(i)
                    return
        self._interact()

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            if self._inventory_screen.is_open():
                self._close_inventory()  # Esc closes this before it pauses
            else:
                self._pause()
        elif key == pygame.K_TAB:
            if self._inventory_screen.is_open():
                self._close_inventory()
            else:
                self._inventory_screen.toggle()
        elif key == pygame.K_F11:
            self._settings.cycle("fullscreen")
            self._apply_settings()
        elif key == pygame.K_c:
            self._show_chunks = not self._show_chunks
        elif key == pygame.K_m:
            self._settings.cycle("minimap")
            self._apply_settings()
        elif key == pygame.K_MINUS:
            self._minimap.zoom(1)
        elif key == pygame.K_EQUALS:
            self._minimap.zoom(-1)
        elif key == pygame.K_F5:
            self._save_game()
            self._say("Game saved")
        elif key == pygame.K_j:
            self._journal.open = not self._journal.open
        elif key == pygame.K_SPACE:
            self._dive()
        elif key == pygame.K_e:
            if self._chest_screen.get_chest():
                self._close_inventory()  # E closes what it opened
            else:
                self._interact()
        elif key == pygame.K_p:
            self._profiler.start()
            self._say("Profiling...")
        elif pygame.K_1 <= key <= pygame.K_9:
            self._inventory.select(key - pygame.K_1)
        elif key == pygame.K_q:
            self._drop(bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))  # Shift = whole stack

    # ---------- Actions ----------

    def _say(self, text: str) -> None:
        self._message = text
        self._message_left = MESSAGE_SECONDS

    def _dive(self) -> None:
        # Diving is one press. Surfacing is held, and handled in update().
        if self._diving.is_underwater():
            return
        self._close_inventory()
        self._holding = self._queued = False
        self._say(self._diving.dive())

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
        # Holding the button must not carry on into picking up or opening things
        if self._cooldown == 0 and self._holding and not self._queued:
            target = self._current_target()
            if target is None or not target.repeat:
                self._holding = False
        if self._cooldown == 0 and (self._queued or self._holding):
            self._queued = False
            self._interact()

    def _open_chest(self, chest: PlacedObject) -> None:
        self._chest_screen.open(chest)
        if not self._inventory_screen.is_open():
            self._inventory_screen.toggle()

    def _close_inventory(self) -> None:
        self._chest_screen.close()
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

    def _eat(self) -> bool:
        # True if you were holding food, so the right-click is used up
        stack = self._inventory.get_selected()
        if stack is None or stack.item_id not in rules.FOOD_VALUES:
            return False
        if self._vitals.eat(stack.item_id):
            self._inventory.take_for_drop(False)  # uses up one
            self._say(f"Ate {display_name(stack.item_id)}")
        else:
            self._say("You're not hungry")
        return True

    def _near_campfire(self) -> bool:
        position = self._player.get_position()
        reach = rules.CAMPFIRE_RANGE_TILES * BLOCK_SIZE
        return any(o.kind == "campfire" and offset_to(position, o.center()).length() <= reach for o in self._world.get_placed().all())

    def _die(self) -> None:
        self._close_inventory()
        if not self._settings.get("keep_inventory"):
            position = self._player.get_position()
            for stack in self._inventory.take_all():
                scatter = pygame.Vector2(random.uniform(-24, 24), random.uniform(-24, 24))
                self._drops.drop(stack.item_id, stack.amount, position + scatter, position, stack.durability)
        self._holding = self._queued = False
        self._message = ""
        self._state = GameState.DEAD

    def _respawn(self) -> None:
        self._diving.set_layer(SURFACE)
        self._player.set_position(self._spawn.x, self._spawn.y)
        self._camera.snap_to(self._player.get_position())
        self._vitals.reset()
        self._state = GameState.PLAYING

    def _current_target(self) -> Target | None:
        cursor = None
        if pygame.mouse.get_focused():  # only if the mouse is over the window
            # Screen position + camera offset = world position
            cursor = pygame.Vector2(pygame.mouse.get_pos()) + self._camera.get_offset()
        return self._interactions[self._world.get_layer()].find(self._player.get_position(), cursor)

    def _make_solid(self) -> None:
        # Marks every screen pixel solid, so see-through images and text
        # drawn next blend properly. Colors don't change.
        if not self._screen.get_masks()[3]:
            return  # this display has no transparency to fix
        # Setting the values directly is far faster than a blended fill
        alpha = pygame.surfarray.pixels_alpha(self._screen)
        alpha[:] = 255
        del alpha  # unlocks the screen for drawing again

    # ---------- Update ----------

    def update(self, dt: float) -> None:
        # Player movement
        keys = pygame.key.get_pressed()
        wants_sprint = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        boost = rules.SPRINT_MULTIPLIER if wants_sprint and self._vitals.can_sprint() else 1.0
        before = self._player.get_position()
        surfaced = self._diving.update(dt, keys[pygame.K_SPACE])
        if surfaced:
            self._say(surfaced)
        under = self._diving.is_underwater()
        below = self._world.get_layer() != SURFACE  # underwater or in a cave
        slow = 1.0 if below else self._weather.get_speed_factor()  # storms don't reach down here
        self._controller.handle_input(dt * slow * boost, self._world)
        moved = self._player.get_position() != before
        sprinting = boost > 1.0 and moved
        self._dt = dt
        tile = self._player.get_position() / BLOCK_SIZE
        self._effects.update(dt)
        self._digger.update(dt)
        if not under:
            self._furniture.update()
        chest = self._chest_screen.get_chest()
        if chest and offset_to(self._player.get_position(), chest.center()).length() > REACH:
            self._close_inventory()  # you walked away
        self._update_holding(dt)

        # Weather and storms
        self._weather.update(dt, tile.x, tile.y, self._season)
        pull = pygame.Vector2(self._weather.get_pull(tile.x, tile.y))
        if not below and pull.length_squared() > 0:
            self._player.move(pull / GAME.player.speed, dt, self._world)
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
        self._world.set_time(self._time.get_hour(), self._season)
        self._world.update(self._screen.get_size(), self._camera)

        # Animals, then the clock
        if not below:  # surface wildlife waits while you're below
            self._animals.update(dt, self._player.get_position(), self._world, self._fires.get_fires(), self._weather,
                                 self._season, self._time.is_night())
        self._season = (self._season + dt / YEAR_SECONDS) % 1
        self._time.update(dt)

        if self._world.get_layer() == CAVES:
            self._cave_animals.update(dt, self._player.get_position(), self._world, [], CALM, self._season,
                                      self._time.is_night())
            self._hazards.bites(dt, self._player.get_position(), self._vitals, self._cave_animals)

        # Survival
        if not below:
            self._hazards.update(dt, self._player.get_position(), self._vitals, self._weather, self._fires, self._animals)
        campfire = not under and self._near_campfire()
        self._vitals.update(dt, moved, sprinting, self._cooldown > 0, campfire, under)
        if self._vitals.is_dead():
            self._die()

        position = self._player.get_position()
        news = self._discoveries.update(dt, int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE))
        if news:
            self._say(news)

        self._message_left -= dt
        if self._message_left <= 0:
            self._message = ""

        self._autosave_timer -= dt
        if self._autosave_timer <= 0:
            self._autosave_timer = AUTOSAVE_SECONDS
            self._save_game()

    # ---------- Drawing ----------

    def draw(self) -> None:
        # Order matters: later things appear on top
        self._draw_world()
        self._draw_hud()
        if self._state is GameState.PAUSED:
            self._make_solid()
            self._menus.draw(self._screen)
        elif self._state is GameState.DEAD:
            self._make_solid()
            self._death_screen.draw(self._screen, self._vitals.cause)
        pygame.display.flip()

    def _draw_underwater(self) -> None:
        self._screen.fill("black")
        self._world.draw(self._screen, self._camera)
        self._make_solid()  # for see-through sprites
        position = self._player.get_position()
        feet = self._camera.apply(position).y + 8
        self._world.draw_tall(self._screen, self._camera, feet, self._player.draw, [], self._effects.shake_offset)
        self._effects.draw(self._screen, self._camera)
        depth = self._world.get_depth(int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE))
        lights = self._world.visible_lights(self._screen.get_size(), self._camera)
        diver = self._camera.apply(position)
        self._underwater_view.draw(self._screen, depth, self._time.get_darkness(), self._dt, lights, (diver.x, diver.y))
        self._make_solid()  # for dropped items, HUD and menus
        self._drops.draw(self._screen, self._camera, self._painter)

    def _held_light(self) -> list:
        # A torch in your hand lights the way
        stack = self._inventory.get_selected()
        if stack is None or stack.item_id != "torch":
            return []
        spot = self._camera.apply(self._player.get_position())
        return [(spot, int(GAME.light.torch_tiles * BLOCK_SIZE), GAME.light.torch_color)]

    def _draw_cave(self) -> None:
        self._screen.fill("black")
        self._world.draw(self._screen, self._camera)
        self._make_solid()  # for see-through sprites
        feet = self._camera.apply(self._player.get_position()).y + 8
        objects = self._world.get_placed().all()
        sprites = (self._cave_animals.get_drawables(self._screen, self._camera)
                   + self._placed_view.get_drawables(self._screen, self._camera, objects))
        self._world.draw_tall(self._screen, self._camera, feet, self._player.draw, sprites, self._effects.shake_offset)
        self._effects.draw(self._screen, self._camera)
        own = (self._camera.apply(self._player.get_position()), int(GAME.light.cave_player_tiles * BLOCK_SIZE),
               GAME.light.cave_player_color)
        lights = (self._world.visible_lights(self._screen.get_size(), self._camera)
                  + self._placed_view.lights(self._screen, self._camera, objects) + self._held_light() + [own])
        self._placed_view.draw_dark(self._screen, GAME.light.cave_tint, lights)
        self._make_solid()  # for dropped items, HUD and menus
        self._drops.draw(self._screen, self._camera, self._painter)

    def _draw_world(self) -> None:
        if self._world.get_layer() == CAVES:
            self._draw_cave()
            return
        if self._diving.is_underwater():
            self._draw_underwater()
            return
        self._screen.fill("black")
        self._world.draw(self._screen, self._camera)
        self._world.draw_waves(self._screen, self._camera, self._weather.get_wave_strength())
        self._digger.draw(self._screen, self._camera)
        self._make_solid()  # for see-through sprites
        feet = self._camera.apply(self._player.get_position()).y + 8
        objects = self._world.get_placed().all()
        sprites = (self._animals.get_drawables(self._screen, self._camera) + self._placed_view.get_drawables(self._screen, self._camera, objects))
        self._world.draw_tall(self._screen, self._camera, feet, self._player.draw, sprites, self._effects.shake_offset)
        self._effects.draw(self._screen, self._camera)
        self._weather_view.draw(self._screen, self._camera, self._weather, self._dt)
        if self._time.get_darkness() > 0:  # night, drawn under the fires so they glow
            lights = (self._world.visible_lights(self._screen.get_size(), self._camera)  # glowing lava
                      + self._placed_view.lights(self._screen, self._camera, objects) + self._held_light())
            self._placed_view.draw_dark(self._screen, self._time.get_tint(), lights)
        self._weather_view.draw_fires(self._screen, self._camera, self._fires.get_fires())
        self._make_solid()  # for dropped items, HUD and menus
        self._drops.draw(self._screen, self._camera, self._painter)

    def _draw_dive_prompt(self) -> None:
        if self._diving.is_underwater():
            seconds, progress = self._diving.seconds_to_surface(), self._diving.progress()
            left = seconds * (1 - progress)
            self._underwater_view.draw_prompt(self._screen, f"Hold Space to surface  {left:.1f} s", progress)
        elif self._diving.can_dive():
            self._underwater_view.draw_prompt(self._screen, "Space  Dive")

    def _draw_hud(self) -> None:
        playing = self._state is GameState.PLAYING
        hud: bool = self._settings.get("hud")
        if playing and not self._inventory_screen.is_open():
            self._draw_dive_prompt()
            self._interaction_view.draw(self._screen, self._camera, self._current_target())

        if hud:  # coordinates and the clock
            pos: pygame.Vector2 = self._player.get_position()
            text: str = f"X: {int(pos.x // BLOCK_SIZE)}, Y: {WORLD_HEIGHT - 1 - int(pos.y // BLOCK_SIZE)}   {self._time.describe()}"
            if self._world.get_layer() == CAVES:
                x, y = int(pos.x // BLOCK_SIZE), int(pos.y // BLOCK_SIZE)
                text += f"   Depth {self._world.cave_depth(x, y):.0f} m"
            self._screen.blit(self._font.render(text, True, "white", "black"), (10, 10))

        if self._world.get_layer() != CAVES:
            self._minimap.draw(self._screen, self._player.get_position(), self._world.size_px())
            self._minimap.draw_storms(self._screen, self._player.get_position(), self._world.size_px(),
                                      self._weather.get_storms() + self._fires.get_fires())
        elif self._settings.get("minimap"):
            self._cave_map.draw(self._screen, self._world, self._player.get_position())
        self._draw_sites()
        self._draw_debug()

        if self._message:
            image = self._font.render(self._message, True, "white", "black")
            self._screen.blit(image, (10, self._screen.get_height() - 30))
        if hud:
            self._status_bars.draw(self._screen, self._vitals)

        if self._inventory_screen.is_open():
            self._chest_screen.draw(self._screen)
            self._inventory_screen.draw(self._screen)
            if self._chest_screen.get_chest() is None:
                self._crafting_screen.draw(self._screen)
            hovered = self._chest_screen.hovered(self._screen.get_size())
            if hovered and not self._inventory.get_held():
                self._inventory_screen.draw_tooltip(self._screen, hovered)
        elif hud:
            self._painter.draw_hotbar(self._screen, self._inventory)
            if playing:
                self._inventory_screen.draw_hotbar_tooltip(self._screen)

    def _nearest_site(self) -> str:
        # For testing: where the closest place you haven't found is
        position = self._player.get_position()
        x, y = int(position.x // BLOCK_SIZE), int(position.y // BLOCK_SIZE)
        found = {s.key() for s in self._discoveries.all()}
        best: tuple[float, str] | None = None
        for site in self._world.sites_near(x, y, 200):
            if site.key() in found:
                continue
            offset = offset_to(position, pygame.Vector2(site.x + 0.5, site.y + 0.5) * BLOCK_SIZE) / BLOCK_SIZE
            if best is None or offset.length() < best[0]:
                name = SITE_TYPES[site.kind].name
                best = (offset.length(), f"{name}: {offset.x:.0f} east, {-offset.y:.0f} north")
        return best[1] if best else "No undiscovered place within 200 tiles"

    def _draw_sites(self) -> None:
        # Markers for the places you've found on this layer's map
        layer = self._world.get_layer()
        shown = SURFACE if layer == UNDERWATER else layer
        found = self._discoveries.on_layer(shown)
        if layer == UNDERWATER:  # the surface map also shows trenches down here
            found = found + self._discoveries.on_layer(UNDERWATER)
        spots = [(s.x, s.y, SITE_TYPES[s.kind].color) for s in found]
        position = self._player.get_position()
        if layer != CAVES:
            self._minimap.draw_sites(self._screen, position, self._world.size_px(), spots)
        elif self._settings.get("minimap"):
            self._cave_map.draw_sites(self._screen, position, spots)
        self._journal.draw(self._screen, self._discoveries.all())

    def _draw_debug(self) -> None:
        # get_rawtime() is how long the last frame's work took, not counting the FPS wait
        self._frame_times.append(self._clock.get_rawtime())
        if not self._show_chunks:
            return
        self._world.draw_debug(self._screen, self._camera)
        now = pygame.time.get_ticks()
        if now >= self._debug_due:  # some of these lookups are slow
            self._debug_due = now + int(GAME.debug.refresh_seconds * 1000)
            self._debug_lines = [
                f"FPS: {self._clock.get_fps():.0f}",
                f"Frame time: {self._clock.get_rawtime()} ms",
                f"Slowest recent: {max(self._frame_times)} ms",
                self._weather.describe(),
                self._environment.describe(),
                self._animals.describe(),
                self._world.describe_water(self._player.get_position()),
                self._nearest_site(),
            ] + self._world.debug_info(self._player.get_position(), self._season)

        # Stack the lines under your X/Y text
        for i, line in enumerate(self._debug_lines):
            image = self._font.render(line, True, "white", "black")
            self._screen.blit(image, (10, 36 + i * 22))