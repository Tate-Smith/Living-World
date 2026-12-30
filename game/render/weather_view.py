# Draws whatever the WeatherSystem says is happening

import math
import random
import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.core.camera import Camera
from game.systems.weather_system import WeatherSystem, shortest

class WeatherView:
    def __init__(self):
        # Each drop is [x, y, speed], with x and y as fractions of the screen
        self._drops = [[random.random(), random.random(), random.uniform(0.7, 1.3)] for _ in range(700)]
        self._wash: pygame.Surface | None = None  # reused full-screen color layer

    def _to_screen(self, screen: pygame.Surface, camera: Camera, x: float, y: float):
        # Tile position -> screen position, taking the nearest wrapped copy
        offset = camera.get_offset()
        w, h = screen.get_size()
        cx, cy = (offset.x + w / 2) / BLOCK_SIZE, (offset.y + h / 2) / BLOCK_SIZE
        return (w / 2 + shortest(x - cx, WORLD_WIDTH) * BLOCK_SIZE, h / 2 + shortest(y - cy, WORLD_HEIGHT) * BLOCK_SIZE)

    def draw(self, screen: pygame.Surface, camera: Camera, weather: WeatherSystem, dt: float):
        for storm in weather.get_storms():
            if storm.get_kind() == "tornado":
                self._tornado(screen, self._to_screen(screen, camera, *storm.get_position()), storm.get_stat("size"), storm.get_level())

        # Darken by multiplying: colors keep their hue, just dimmer
        darkness = weather.get_darkness()
        if darkness > 0.01:
            value = int(255 * (1 - darkness))
            self._blend(screen, (value, value, value), pygame.BLEND_RGB_MULT)
        if weather.get_kind() != "clear":
            self._precipitation(screen, weather, dt)

        self._haze(screen, weather, dt)

        for x, y, age in weather.get_strikes():
            end_x, end_y = self._to_screen(screen, camera, x, y)
            points = [(end_x + random.uniform(-18, 18), end_y * i / 8) for i in range(8)]
            pygame.draw.lines(screen, (255, 255, 210), False, points + [(end_x, end_y)], 3)
            if age < 0.08:  # a brief, mild flash
                self._blend(screen, (55, 55, 65), pygame.BLEND_RGB_ADD)

    def _precipitation(self, screen: pygame.Surface, weather: WeatherSystem, dt: float):
        w, h = screen.get_size()
        snow = weather.get_kind() == "snow"
        wind = weather.get_wind()[0] * (12 if snow else 25)  # pixels per second
        fall = 90 if snow else 900
        length = 0.012 + 0.018 * weather.get_intensity()  # longer when heavier
        for drop in self._drops[:int(len(self._drops) * weather.get_intensity())]:
            drop[0] = (drop[0] + wind * dt / w) % 1
            drop[1] = (drop[1] + fall * drop[2] * dt / h) % 1
            x, y = drop[0] * w, drop[1] * h
            if snow:
                pygame.draw.circle(screen, (245, 245, 255), (x, y), 3)
            else:
                pygame.draw.line(screen, (190, 205, 225), (x, y), (x - wind * length, y - fall * length), 1)

    def _tornado(self, screen: pygame.Surface, base: tuple, size: float, level: int):
        # A swaying funnel with debris. Higher EF = bigger.
        now = pygame.time.get_ticks() / 150
        for i in range(22):
            width = (16 + i * 8) * size
            x = base[0] + math.sin(now + i * 0.4) * i * 2
            y = base[1] - i * 10 * size
            shade = 70 + i * 6
            pygame.draw.ellipse(screen, (shade, shade, shade), (x - width / 2, y - 8 * size, width, 16 * size))
        for i in range(12 * level):  # debris circling the base
            angle = now + i * 2.4
            reach = (15 + (i * 17) % 60) * size
            spot = (base[0] + math.cos(angle) * reach, base[1] + math.sin(angle) * reach * 0.4 - (i % 5) * 9)
            color = (90, 65, 40) if i % 2 else (50, 100, 45)
            pygame.draw.rect(screen, color, (*spot, 5, 5))

    def _haze(self, screen: pygame.Surface, weather: WeatherSystem, dt: float):
        # Washes out the view in a blizzard or sandstorm
        kind, amount = weather.get_haze()
        if amount < 0.03:
            return
        w, h = screen.get_size()
        if kind == "sandstorm":
            fade = [int(255 - amount * k) for k in (60, 100, 160)]
            self._blend(screen, fade, pygame.BLEND_RGB_MULT)
            glow, color = (70, 48, 15), (215, 175, 110)
        else:
            glow, color = (80, 85, 95), (245, 248, 255)
        self._blend(screen, [int(c * amount) for c in glow], pygame.BLEND_RGB_ADD)

        if kind != "sandstorm":
            return  # a blizzard's snow is already drawn as precipitation
        wx = weather.get_wind()[0] * 25  # grit streaming past
        for drop in self._drops[:int(300 * amount)]:
            drop[0] = (drop[0] + wx * drop[2] * dt / w) % 1
            drop[1] = (drop[1] + 40 * drop[2] * dt / h) % 1
            x, y = drop[0] * w, drop[1] * h
            pygame.draw.line(screen, color, (x, y), (x - wx * 0.02, y - 1), 2)

    def _blend(self, screen: pygame.Surface, color: tuple[int, ...] | list[int], mode: int) -> None:
        # Blitting a solid layer is much faster than fill() with a blend mode
        if self._wash is None or self._wash.get_size() != screen.get_size():
            self._wash = pygame.Surface(screen.get_size()).convert()
        self._wash.fill(color)
        screen.blit(self._wash, (0, 0), special_flags=mode)

    def draw_fires(self, screen: pygame.Surface, camera: Camera, fires: list):
        now = pygame.time.get_ticks() / 90
        area = screen.get_rect().inflate(64, 64)
        for fire in fires:
            for tx, ty in fire.get_burning():
                x, y = self._to_screen(screen, camera, tx + 0.5, ty + 0.8)
                if not area.collidepoint(x, y):
                    continue
                flick = math.sin(now + tx * 3 + ty * 7)
                for color, width, height in (((200, 50, 20), 22, 30), ((250, 130, 20), 14, 22), ((255, 225, 90), 7, 12)):
                    tip = (x + flick * 4, y - height - flick * 5)
                    pygame.draw.polygon(screen, color, [(x - width / 2, y), tip, (x + width / 2, y)])