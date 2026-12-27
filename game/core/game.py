import pygame
from game.core.settings import DISPLAY_WIDTH, DISPLAY_HEIGHT, FPS, GAME_TITLE, BLOCK_SIZE, WORLD_HEIGHT, WORLD_WIDTH, SEED
from game.core.camera import Camera
from game.player.player import Player
from game.player.player_controller import PlayerController
from game.world.world import World
from collections import deque
from game.render.minimap import Minimap
from game.world.weather_system import WeatherSystem
from game.render.weather_view import WeatherView
from game.world.wildfire import WildfireSystem
from game.world.environment import Environment
from game.player.harvesting import Inventory, Harvester
from game.entities.animal_manager import AnimalManager
from game.core.save_system import SaveSystem
from game.world.time_system import TimeSystem

YEAR_SECONDS = 120000  # length of one game year (120000 s is about 33 hours)
SAVE_PATH = "saves/world.json"  # delete this file to start over
AUTOSAVE_SECONDS = 60

class Game:
    # Owns all the objects and connects to them
    def __init__(self):
        # pygame setup
        pygame.init()
        pygame.display.set_caption(GAME_TITLE)
        self._screen : pygame.Surface = pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT), pygame.RESIZABLE)
        self._clock : pygame.time.Clock = pygame.time.Clock() # Used to manage how fast the screen updates
        self._running : bool = True

        self._world : World = World(seed=SEED)
        spawn : pygame.Vector2 = self._world.find_spawn()
        self._player : Player = Player(spawn.x, spawn.y)
        self._player.update()  # Update the player's rect to match the initial position
        self._controller : PlayerController = PlayerController(self._player)
        self._camera : Camera = Camera(*self._screen.get_size())
        self._camera.snap_to(self._player.get_position())  # Start the camera centered on the player

        self._font : pygame.font.Font = pygame.font.Font(None, 28)

        self._season: float = 0.0  # 0 to 1, one full year

        self._minimap: Minimap = Minimap(self._world.overview())
        self._weather: WeatherSystem = WeatherSystem(WORLD_WIDTH, WORLD_HEIGHT, SEED)
        self._weather_view: WeatherView = WeatherView()
        self._dt: float = 0.0
        self._damage_timer: float = 0.0
        self._fires: WildfireSystem = WildfireSystem()
        self._environment: Environment = Environment(WORLD_WIDTH, WORLD_HEIGHT)

        # Harvesting. The Harvester puts what you gather into the Inventory.
        self._inventory: Inventory = Inventory()
        self._harvester: Harvester = Harvester(self._inventory)
        self._message: str = ""  # what the last harvest did

        self._animals: AnimalManager = AnimalManager(SEED)

        self._time: TimeSystem = TimeSystem()
        self._saves: SaveSystem = SaveSystem(SAVE_PATH, SEED)
        self._autosave_timer: float = AUTOSAVE_SECONDS
        self._load_game()  # must come after every system exists

        # Debug info
        self._show_chunks : bool = False
        self._frame_times : deque = deque(maxlen=120)  # last 120 frames, about 2 seconds

    def run(self):
        # Main game loop: input, then simulate, then draw
        self._running : bool = True
        dt : float = 0.0  # Delta time between frames

        while self._running:
            self.handle_events()
            self.update(dt)
            self.draw()
            dt = self._clock.tick(FPS) / 1000  # Convert milliseconds to seconds
        self._save_game()  # save on the way out
        pygame.quit()

    def handle_events(self):
        # KEYDOWN happens once per press, so holding a key doesn't repeat it
        for event in pygame.event.get():
            if event.type == pygame.QUIT:  # the user closed the window
                self._running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.display.toggle_fullscreen()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_c:
                self._show_chunks = not self._show_chunks  # toggle the chunk map
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_t:
                self._season = (self._season + 0.25) % 1  # skip a season
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                self._minimap.toggle()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_MINUS:
                self._minimap.zoom(1)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_EQUALS:
                self._minimap.zoom(-1)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_1:
                pos = self._player.get_position() / BLOCK_SIZE
                self._weather.spawn("tornado", pos.x, pos.y, self._weather.get_test_level())
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_2:
                pos = self._player.get_position() / BLOCK_SIZE
                self._weather.spawn("hurricane", pos.x, pos.y, self._weather.get_test_level())
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_3:
                self._weather.toggle_forced()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_4:
                self._weather.toggle_snow()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_LEFTBRACKET:
                self._weather.change_test_level(-1)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_RIGHTBRACKET:
                self._weather.change_test_level(1)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_5:
                self._weather.trigger_cycle()
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_6, pygame.K_7):
                pos = self._player.get_position() / BLOCK_SIZE
                kind = "blizzard" if event.key == pygame.K_6 else "sandstorm"
                self._weather.spawn(kind, pos.x, pos.y, self._weather.get_test_level())
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_8:
                pos = self._player.get_position() / BLOCK_SIZE
                self._fires.start(pos.x + 8, pos.y, self._weather.get_test_level(), self._world)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_9:
                self._environment.toggle_fast()  # fast-forward regrowth
            # game.py, in handle_events, above the K_e line
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_0:
                self._animals.stage_hunt(self._player.get_position(), self._world)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F5:
                self._save_game()
                self._message = "Game saved"
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_n:
                self._time.skip_hours(3)  # testing
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_e:
                found = self._animals.scavenge(self._player.get_position())
                if found:  # remains come first, then plants
                    for resource, amount in found:
                        self._inventory.add(resource, amount)
                    self._message = ", ".join(f"+{amount} {resource}" for resource, amount in found)
                else:
                    self._message = self._harvester.use(self._player.get_position(), self._world)

    def update(self, dt : float):
        # Player movement (slowed by blizzards and sandstorms)
        self._controller.handle_input(dt * self._weather.get_speed_factor(), self._world)
        self._dt = dt
        tile = self._player.get_position() / BLOCK_SIZE

        # Weather, and storms dragging you around
        self._weather.update(dt, tile.x, tile.y, self._season)
        pull = pygame.Vector2(self._weather.get_pull(tile.x, tile.y))
        if pull.length_squared() > 0:
            self._player.move(pull / 300, dt, self._world)  # 300 = player speed
        self._damage_timer -= dt
        if self._damage_timer <= 0:  # storm damage a few times a second
            self._damage_timer = 0.15
            self._world.damage(self._weather.get_damage(tile.x, tile.y))

        # Fire, then snow, flooding and regrowth
        self._fires.update(dt, tile.x, tile.y, self._weather, self._world)
        self._environment.update(dt, tile.x, tile.y, self._weather, self._world)

        # Wrap around the world edges, then follow with the camera
        self._camera.shift(self._player.wrap(self._world.size_px()))
        self._player.update()
        self._camera.adjust_center(*self._screen.get_size())
        self._camera.update(player_pos=self._player.get_position(), dt=dt)
        self._world.update(self._screen.get_size(), self._camera)
        self._animals.update(dt, self._player.get_position(), self._world, self._fires.get_fires(), self._weather, self._season,
                             self._time.is_night())
        self._season = (self._season + dt / YEAR_SECONDS) % 1

        self._time.update(dt)
        self._autosave_timer -= dt
        if self._autosave_timer <= 0:
            self._autosave_timer = AUTOSAVE_SECONDS
            self._save_game()

    def _save_game(self):
        pos = self._player.get_position()
        self._saves.save({
            "player": [pos.x, pos.y],
            "season": self._season,
            "time": self._time.get_time(),
            "inventory": self._inventory.get_state(),
            "world": self._world.get_state(),
            "environment": self._environment.get_state(),
            "animals": self._animals.get_state(),
        })

    def _load_game(self):
        data = self._saves.load()
        if data is None:
            return  # a new game
        self._season = data["season"]
        self._time.set_time(data["time"])
        self._inventory.load_state(data["inventory"])
        self._world.load_state(data["world"])
        self._environment.load_state(data["environment"])
        self._animals.load_state(data["animals"])
        self._player.set_position(*data["player"])
        self._camera.snap_to(self._player.get_position())

    def draw(self):
        # Drawing order matters: later things appear on top
        self._screen.fill("black")
        self._world.draw(self._screen, self._camera)
        self._world.draw_waves(self._screen, self._camera, self._weather.get_wave_strength())
        feet = self._camera.apply(self._player.get_position()).y + 8
        self._world.draw_tall(self._screen, self._camera, feet, self._player.draw, self._animals.get_drawables(self._screen, self._camera))
        self._weather_view.draw(self._screen, self._camera, self._weather, self._dt)
        if self._time.get_darkness() > 0:
            self._screen.fill(self._time.get_tint(), special_flags=pygame.BLEND_RGB_MULT)
        self._weather_view.draw_fires(self._screen, self._camera, self._fires.get_fires())

        pos : pygame.Vector2 = self._player.get_position()
        text : str = f"X: {int(pos.x // BLOCK_SIZE)}, Y: {WORLD_HEIGHT - 1 - int(pos.y // BLOCK_SIZE)}   {self._time.describe()}"
        self._screen.blit(self._font.render(text, True, "white", "black"), (10, 10))

        # get_rawtime() is how long the last frame's work took, not counting the FPS wait
        self._frame_times.append(self._clock.get_rawtime())
        self._minimap.draw(self._screen, self._player.get_position(), self._world.size_px())
        self._minimap.draw_storms(self._screen, self._player.get_position(), self._world.size_px(), self._weather.get_storms() + self._fires.get_fires())

        if self._show_chunks:
            self._world.draw_debug(self._screen, self._camera)

            lines : list = [
                f"FPS: {self._clock.get_fps():.0f}",
                f"Frame time: {self._clock.get_rawtime()} ms",
                f"Slowest recent: {max(self._frame_times)} ms",
                self._weather.describe(),
                self._environment.describe(),
                self._world.describe_water(self._player.get_position()),
            ] + self._world.debug_info(self._player.get_position(), self._season)

            # Stack the lines under your X/Y text
            for i, line in enumerate(lines):
                image = self._font.render(line, True, "white", "black")
                self._screen.blit(image, (10, 36 + i * 22))

        # Inventory in the bottom-left corner, last harvest message above it
        bottom = self._screen.get_height()
        for i, line in enumerate((self._inventory.describe(), self._message)):
            if line:  # skip the message until you've harvested something
                image = self._font.render(line, True, "white", "black")
                self._screen.blit(image, (10, bottom - 30 - i * 24))
        pygame.display.flip()