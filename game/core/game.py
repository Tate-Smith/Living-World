import pygame
from game.core.settings import DISPLAY_WIDTH, DISPLAY_HEIGHT, FPS, GAME_TITLE

# pygame setup
pygame.init()
pygame.display.set_caption(GAME_TITLE)
screen = pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT))
clock = pygame.time.Clock()
running = True
dt = 0.01

player_pos = pygame.Vector2(screen.get_width() / 2, screen.get_height() / 2)

while running:
    # poll for events
    # pygame.QUIT event means the user clicked X to close your window
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # fill the screen with a color to wipe away anything from last frame
    screen.fill("white")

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

    player_pos += dir * 300 * dt

    # RENDER YOUR GAME HERE
    pygame.draw.circle(screen, "red", player_pos, 10)

    # flip() the display to put your work on screen
    pygame.display.flip()

    # To normalize speed accross all FPS
    dt = clock.tick(FPS) / 1000