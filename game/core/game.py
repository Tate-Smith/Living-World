import pygame
from game.core.settings import DISPLAY_WIDTH, DISPLAY_HEIGHT, FPS, GAME_TITLE, BLOCK_SIZE
from game.core.camera import Camera
from game.player.player import Player
from game.player.player_controller import PlayerController
from game.world.world import World

class Game:
    # Owns all the objects and connects to them
    def __init__(self):
        # pygame setup
        pygame.init()
        pygame.display.set_caption(GAME_TITLE)
        self._screen : pygame.Surface = pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT), pygame.RESIZABLE)
        self._clock : pygame.time.Clock = pygame.time.Clock() # Used to manage how fast the screen updates
        self._running : bool = True

        self._world : World = World()
        spawn : pygame.Vector2 = self._world.find_spawn()
        self._player : Player = Player(spawn.x, spawn.y)
        self._player.update()  # Update the player's rect to match the initial position
        self._controller : PlayerController = PlayerController(self._player)
        self._camera : Camera = Camera(*self._screen.get_size())
        self._camera.snap_to(self._player.get_position())  # Start the camera centered on the player

        self._font : pygame.font.Font = pygame.font.Font(None, 28)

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

    def update(self, dt : float):
        # Update game state
        self._controller.handle_input(dt, self._world)
        self._player.update()
        self._camera.adjust_center(*self._screen.get_size())
        self._camera.update(player_pos=self._player.get_position(), dt=dt)

    def draw(self):
        # Draw everything
        self._screen.fill("black")
        self._world.draw(self._screen, self._camera)
        self._player.draw(self._screen, self._camera)

        pos : pygame.Vector2 = self._player.get_position()
        text : str = f"X: {int(pos.x // BLOCK_SIZE)}, Y: {int(pos.y // BLOCK_SIZE)}"
        self._screen.blit(self._font.render(text, True, "white"), (10, 10))
        pygame.display.flip() 