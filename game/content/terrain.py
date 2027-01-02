# Every kind of ground. The flags decide how other systems treat it.

class Terrain:
    def __init__(self, name: str, color: tuple[int, int, int], solid: bool = False, speed: float = 1.0,
                 water: bool = False, fresh: bool = False, diggable: bool = False, flat: bool = False,
                 varied: bool = True, glow: tuple[int, int, int] | None = None, chasm: bool = False) -> None:
        self._name: str = name
        self._color: tuple[int, int, int] = color
        self._solid: bool = solid        # impassable
        self._speed: float = speed       # movement multiplier (water uses config instead)
        self._water: bool = water        # open (unfrozen) water
        self._fresh: bool = fresh        # rivers and lakes, which can flood
        self._diggable: bool = diggable  # works with a shovel
        self._flat: bool = flat          # drawn as plain art, with no lighting or ledges
        self._varied: bool = varied      # False = always the first picture
        self._glow: tuple[int, int, int] | None = glow  # color of light it gives off
        self._chasm: bool = chasm        # a drop you can't cross, unless you fly

    def is_flat(self) -> bool:
        return self._flat

    def get_speed(self) -> float:
        return self._speed

    def get_color(self) -> tuple[int, int, int]:
        return self._color

    def get_solid(self) -> bool:
        return self._solid

    def get_name(self) -> str:
        # Also used to find the tile's image file
        return self._name

    def is_water(self) -> bool:
        return self._water

    def is_fresh(self) -> bool:
        return self._fresh

    def is_diggable(self) -> bool:
        return self._diggable

    def is_varied(self) -> bool:
        return self._varied

    def get_glow(self) -> tuple[int, int, int] | None:
        return self._glow

    def is_wall(self) -> bool:
        # Plain solid blocks, which a pickaxe can mine underground
        return self._solid and self._flat and self._varied and self._glow is None and not self._chasm

    def is_chasm(self) -> bool:
        return self._chasm

GRASS = Terrain("grass", (80, 160, 60))
WATER = Terrain("water", (60, 110, 200), water=True)
STONE = Terrain("stone", (130, 130, 130), solid=True)
SAND = Terrain("sand", (220, 200, 140), diggable=True)
SNOW = Terrain("snow", (240, 240, 250))
DEEP_WATER = Terrain("deep water", (30, 70, 150), water=True)
HIGHLAND = Terrain("highland", (125, 140, 75))  # high ground, walkable unlike STONE
ROCK = Terrain("rock", (135, 125, 115), speed=0.7)
VOLCANIC = Terrain("volcanic rock", (75, 65, 70), speed=0.8)
LAVA = Terrain("lava", (240, 100, 30), solid=True, glow=(255, 120, 40))
LAKE = Terrain("lake", (30, 120, 230), water=True, fresh=True)
RIVER = Terrain("river", (40, 170, 235), water=True, fresh=True)
ICE = Terrain("ice", (180, 220, 245), speed=1.2)
TUNDRA_GROUND = Terrain("tundra", (150, 155, 125))
TAIGA_GROUND = Terrain("taiga", (75, 115, 85))
FOREST_FLOOR = Terrain("forest floor", (60, 130, 55))
DESERT = Terrain("desert", (225, 195, 120), diggable=True)
SAVANNA = Terrain("savanna", (180, 170, 80))
RAINFOREST_FLOOR = Terrain("rainforest floor", (35, 110, 50))
WETLAND = Terrain("wetland", (85, 120, 95), speed=0.7)

# Underwater floors (see floors.py). SHORE_WALL is where the land is.
SEABED_SAND = Terrain("seabed sand", (190, 180, 135))
SEABED_MUD = Terrain("seabed mud", (95, 95, 85))
SEABED_ROCK = Terrain("seabed rock", (100, 105, 110))
SEABED_BASALT = Terrain("seabed basalt", (60, 55, 65))
LAKEBED = Terrain("lakebed", (110, 95, 70))
RIVER_GRAVEL = Terrain("river gravel", (140, 130, 115))
SHORE_WALL = Terrain("shore wall", (75, 60, 45), solid=True, flat=True, varied=False)

# Caves (see caves.py)
CAVE_FLOOR = Terrain("cave floor", (125, 110, 90))
CAVE_WALL = Terrain("cave wall", (60, 50, 40), solid=True, flat=True)
GRANITE_FLOOR = Terrain("granite floor", (115, 115, 120))
GRANITE_WALL = Terrain("granite wall", (55, 55, 62), solid=True, flat=True)
BASALT_FLOOR = Terrain("basalt floor", (80, 72, 75))
BASALT_WALL = Terrain("basalt wall", (32, 28, 34), solid=True, flat=True)
MOSS_FLOOR = Terrain("moss floor", (85, 105, 75))
MOSS_WALL = Terrain("moss wall", (45, 60, 42), solid=True, flat=True)
DEEP_FLOOR = Terrain("deep floor", (70, 65, 90))
DEEP_WALL = Terrain("deep wall", (30, 26, 45), solid=True, flat=True)
CAVE_WATER = Terrain("cave water", (40, 100, 160), water=True, flat=True)
CAVE_LAVA = Terrain("cave lava", (240, 100, 30), solid=True, flat=True, glow=(255, 120, 40))
CAVE_PIT = Terrain("cave pit", (8, 6, 10), solid=True, flat=True, chasm=True)
PIT_DROP: int = 100  # ledge levels a pit sits below the floor, so it never counts as a cliff
WALL_RISE: int = 3  # ledge levels a cave wall stands above its floor

# Built from the flags, so a new terrain joins the right groups by itself
_ALL: list[Terrain] = [value for value in list(globals().values()) if isinstance(value, Terrain)]
WATER_NAMES: tuple[str, ...] = tuple(t.get_name() for t in _ALL if t.is_water())
FRESH_WATER_NAMES: tuple[str, ...] = tuple(t.get_name() for t in _ALL if t.is_fresh())
DIGGABLE_NAMES: tuple[str, ...] = tuple(t.get_name() for t in _ALL if t.is_diggable())