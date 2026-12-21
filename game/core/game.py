import pygame
from game.core.settings import DISPLAY_WIDTH, DISPLAY_HEIGHT, FPS, GAME_TITLE, BLOCK_SIZE
from game.core.camera import Camera
from game.player.player import Player
from game.player.player_controller import PlayerController
from game.world.world import World

def run():
    # pygame setup
    pygame.init()
    pygame.display.set_caption(GAME_TITLE)
    screen = pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT), pygame.RESIZABLE)
    clock = pygame.time.Clock()
    world = World()
    running = True
    dt = 0.01

    camera = Camera(DISPLAY_WIDTH, DISPLAY_HEIGHT)
    player_pos = world.find_spawn()
    player = Player(player_pos.x, player_pos.y)
    controller = PlayerController(player)
    font = pygame.font.Font(None, 28)
    camera._offset = player._pos - pygame.Vector2(screen.get_size()) / 2  # start centered

    while running:
        # poll for events
        # pygame.QUIT event means the user clicked X to close the window
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    # Fullscreen toggle
                    pygame.display.toggle_fullscreen()
                    camera.adjust_center(DISPLAY_WIDTH, DISPLAY_HEIGHT)

        # Updates
        controller.handle_input(dt)
        player.update()
        camera.update(player_pos=player._pos, dt=dt)

        # RENDER GAME HERE
        # fill the screen with a color to wipe away anything from last frame
        screen.fill("black")
        world.draw(screen, camera)
        player.draw(screen, camera)

        # Draw the player position in the top left
        player_x = int(player_pos.x // BLOCK_SIZE)
        player_y = int(player_pos.y // BLOCK_SIZE)
        player_coords = font.render(f"X: {player_x}, Y: {player_y}", True, "white")
        screen.blit(player_coords, (10, 10))

        # flip() the display to put your work on screen
        pygame.display.flip()

        # To normalize speed accross all FPS
        dt = clock.tick(FPS) / 1000
    pygame.quit()