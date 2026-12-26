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

YEAR_SECONDS = 120000  # one game year lasts 20 minutes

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

        # Debug info
        self._show_chunks : bool = False
        self._frame_times : deque = deque(maxlen=120)  # last 120 frames, about 2 seconds

    def run(self):
        # Main game loop
        self._running : bool = True
        dt : float = 0.0  # Delta time between frames

        while self._running:
            self.handle_events()
            self.update(dt)
            self.draw()
            dt = self._clock.tick(FPS) / 1000  # Convert milliseconds to seconds
        pygame.quit()

    def handle_events(self):
        # poll for events
        # pygame.QUIT event means the user clicked X to close the window
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                # Fullscreen toggle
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
                self._environment.toggle_fast()

    def update(self, dt : float):
        # Update game state
        self._controller.handle_input(dt * self._weather.get_speed_factor(), self._world)
        self._dt = dt
        tile = self._player.get_position() / BLOCK_SIZE
        self._weather.update(dt, tile.x, tile.y, self._season)
        pull = pygame.Vector2(self._weather.get_pull(tile.x, tile.y))
        if pull.length_squared() > 0:
            self._player.move(pull / 300, dt, self._world)  # 300 = player speed
        self._damage_timer -= dt
        if self._damage_timer <= 0:  # storm damage a few times a second
            self._damage_timer = 0.15
            self._world.damage(self._weather.get_damage(tile.x, tile.y))
        self._fires.update(dt, tile.x, tile.y, self._weather, self._world)
        self._environment.update(dt, tile.x, tile.y, self._weather, self._world)
        self._camera.shift(self._player.wrap(self._world.size_px()))
        self._player.update()
        self._camera.adjust_center(*self._screen.get_size())
        self._camera.update(player_pos=self._player.get_position(), dt=dt)
        self._world.update(self._screen.get_size(), self._camera)
        self._season = (self._season + dt / YEAR_SECONDS) % 1

    def draw(self):
        # Draw everything
        self._screen.fill("black")
        self._world.draw(self._screen, self._camera)
        self._world.draw_waves(self._screen, self._camera, self._weather.get_wave_strength())
        feet = self._camera.apply(self._player.get_position()).y + 8
        self._world.draw_tall(self._screen, self._camera, feet, self._player.draw)
        self._weather_view.draw(self._screen, self._camera, self._weather, self._dt)
        self._weather_view.draw_fires(self._screen, self._camera, self._fires.get_fires())

        pos : pygame.Vector2 = self._player.get_position()
        text : str = f"X: {int(pos.x // BLOCK_SIZE)}, Y: {WORLD_HEIGHT - 1 - int(pos.y // BLOCK_SIZE)}"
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
        pygame.display.flip() 