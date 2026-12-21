import pygame
from game.core.settings import DISPLAY_WIDTH, DISPLAY_HEIGHT, FPS, GAME_TITLE, BLOCK_SIZE
from game.core.camera import Camera
from game.world.world import World

# pygame setup
pygame.init()
pygame.display.set_caption(GAME_TITLE)
screen = pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT), pygame.RESIZABLE)
clock = pygame.time.Clock()
world = World()
running = True
dt = 0.01

player_pos = world.find_spawn()
camera = Camera(DISPLAY_WIDTH, DISPLAY_HEIGHT)
font = pygame.font.Font(None, 28)

while running:
    # poll for events
    # pygame.QUIT event means the user clicked X to close the window
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            # Handle key presses
            if event.key == pygame.K_ESCAPE:
                # Fullscreen toggle
                pygame.display.toggle_fullscreen()
                camera.adjust_center(DISPLAY_WIDTH, DISPLAY_HEIGHT)

    # fill the screen with a color to wipe away anything from last frame
    screen.fill("black")

    # Basic character and movement mechanics
    keys = pygame.key.get_pressed()
    dir = pygame.Vector2(0, 0)
    if keys[pygame.K_w] or keys[pygame.K_UP]:
        dir.y -= 1
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
        dir.y += 1
    if keys[pygame.K_a] or keys[pygame.K_LEFT]:
        dir.x -= 1
    if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
        dir.x += 1

    # Makes sure diagonal speed is the same
    if dir.length_squared() > 0:
        dir = dir.normalize()

    # Update the players position
    step = dir * 300 * dt
    for move in ((step.x, 0), (0, step.y)):
        if not world.collides(player_pos + move):
            player_pos += move

    # Update the camera based on the players position
    camera.update(player_pos=player_pos, dt=dt)

    # RENDER GAME HERE
    world.draw(screen, camera)
    pygame.draw.circle(screen, "red", camera.apply(player_pos), 10)

    # Draw the player position in the top left
    player_x = int(player_pos.x // BLOCK_SIZE)
    player_y = int(player_pos.y // BLOCK_SIZE)
    player_coords = font.render(f"X: {player_x}, Y: {player_y}", True, "white")
    screen.blit(player_coords, (10, 10))

    # flip() the display to put your work on screen
    pygame.display.flip()

    # To normalize speed accross all FPS
    dt = clock.tick(FPS) / 1000