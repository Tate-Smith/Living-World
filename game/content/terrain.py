class Terrain:
    def __init__(self, name: str, color: tuple, solid: bool = False, speed: float = 1.0):
        self._name : str = name
        self._color : tuple = color
        self._solid : bool = solid  # Determines if the terrain is solid (impassable) or not
        self._speed : float = speed  # Movement speed modifier for this terrain type (1.0 = normal speed)

    def get_speed(self):
        # Returns the movement speed modifier for this terrain type
        return self._speed

    def get_color(self):
        # Returns the color of this terrain type for rendering purposes
        return self._color

    def get_solid(self):
        # Returns whether this terrain type is solid (impassable) or not
        return self._solid

    def get_name(self):
        # Also used to find the tile's image file
        return self._name

# Define some basic terrain types with their respective colors
GRASS = Terrain("grass", (80, 160, 60))
WATER = Terrain("water", (60, 110, 200), speed=0.5)  # Slower movement on water
STONE = Terrain("stone", (130, 130, 130), solid=True)
SAND = Terrain("sand", (220, 200, 140))
SNOW = Terrain("snow", (240, 240, 250))
DEEP_WATER = Terrain("deep water", (30, 70, 150), speed=0.4)
# High ground. Walkable, unlike STONE.
HIGHLAND = Terrain("highland", (125, 140, 75))
ROCK = Terrain("rock", (135, 125, 115), speed=0.7)
VOLCANIC = Terrain("volcanic rock", (75, 65, 70), speed=0.8)
LAVA = Terrain("lava", (240, 100, 30), solid=True)  # can't walk into it
LAKE = Terrain("lake", (30, 120, 230), speed=0.45)
RIVER = Terrain("river", (40, 170, 235), speed=0.6)
ICE = Terrain("ice", (180, 220, 245), speed=1.2)  # walkable, a little faster
TUNDRA_GROUND = Terrain("tundra", (150, 155, 125))
TAIGA_GROUND = Terrain("taiga", (75, 115, 85))
FOREST_FLOOR = Terrain("forest floor", (60, 130, 55))
DESERT = Terrain("desert", (225, 195, 120))
SAVANNA = Terrain("savanna", (180, 170, 80))
RAINFOREST_FLOOR = Terrain("rainforest floor", (35, 110, 50))
WETLAND = Terrain("wetland", (85, 120, 95), speed=0.7)