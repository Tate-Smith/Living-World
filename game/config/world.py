# World generation settings. Each save keeps its own copy, so editing the
# defaults here only affects NEW worlds.

from dataclasses import dataclass, asdict, fields, is_dataclass, replace
from typing import Any
from game.config.validate import require, require_range

@dataclass(frozen=True)
class ClimateConfig:
    warmest: float = 30.0        # °C at sea level, middle of the warm band
    coldest: float = -8.0        # °C at sea level, middle of the cold band
    cooling: float = 6.5         # °C lost per 1000 m of height
    season_shift: float = 0.07   # band movement, fraction of world height (0-0.5)

@dataclass(frozen=True)
class ElevationConfig:
    # m where water, sand, grass, highland, rock and snow begin (in order, minus water's floor)
    terrain_limits: tuple[float, ...] = (-200, 0, 8, 600, 1400)
    # Each continentalness value (0-1) maps to the elevation (m) below it
    continent_points: tuple[float, ...] = (0.0, 0.40, 0.46, 0.52, 0.535, 0.60, 1.0)
    elevation_points: tuple[float, ...] = (-4000, -3000, -200, 0, 8, 150, 500)
    level_meters: int = 50             # m per ledge level
    snow_temperature: float = -3.0     # °C, land colder than this is snow
    hill_height: float = 600.0         # m
    mountain_height: float = 1500.0    # m
    peak_height: float = 2000.0        # m added on crags
    rift_depth: float = 250.0          # m
    plateau_height: float = 600.0      # m
    mound_height: float = 300.0        # m, scales small bumps
    land_volcano_height: float = 1500.0  # m above the ground around it
    sea_volcano_peak: float = 900.0      # m above sea level

@dataclass(frozen=True)
class WaterConfig:
    freezing: float = -6.0             # °C, water turns to ice below this
    river_flow: float = 30000.0        # flow needed for a river; lower = more rivers
    river_max_half_width: float = 8.0  # tiles (0.5-16)
    ocean_min_cells: int = 2000        # smaller below-sea areas are inland pits
    lake_min_cells: int = 8            # smaller lakes are skipped
    river_depth: float = 2.0           # m

@dataclass(frozen=True)
class GeologyConfig:
    plate_count: int = 16          # 2-64
    land_volcanoes: int = 7        # at most
    sea_volcanoes: int = 4         # at most
    # A deposit forms where ore noise is above this (0-1, higher = rarer)
    coal_threshold: float = 0.80
    iron_threshold: float = 0.80
    copper_threshold: float = 0.80
    gold_threshold: float = 0.84

@dataclass(frozen=True)
class SoilConfig:
    # 0-1 for sandstone, limestone, granite, metamorphic, basalt
    rock_fertility: tuple[float, ...] = (0.45, 0.70, 0.40, 0.45, 0.85)

@dataclass(frozen=True)
class MineralConfig:
    # Share of tiles (0-1) that get an outcrop
    coal_share: float = 0.025
    iron_share: float = 0.02
    copper_share: float = 0.018
    gold_share: float = 0.007
    bare_rock_share: float = 0.05     # boulders on rocky ground
    loose_share: float = 0.003        # boulders elsewhere
    pebble_share: float = 0.006       # loose rocks on ordinary ground
    rocky_pebble_share: float = 0.04  # loose rocks on rocky ground

@dataclass(frozen=True)
class SeabedConfig:
    outcrop_threshold: float = 0.66    # 0-1, higher = fewer rocky outcrops
    outcrop_size: int = 96             # tiles across the largest outcrops
    floor_level_meters: float = 10.0   # m per ledge level under water

@dataclass(frozen=True)
class CaveConfig:
    tunnel_size: int = 64              # tiles across the noise that shapes tunnels
    tunnel_width: float = 0.035        # 0-0.2, higher = wider tunnels
    chamber_size: int = 48             # tiles across chambers
    chamber_threshold: float = 0.70    # 0-1, higher = fewer chambers
    entrance_spacing: int = 64         # tiles, at most one entrance per square this big
    entrance_chance: float = 1.0       # 0-1
    ore_threshold: float = 0.62        # 0-1, lower = more ore deposits
    ore_share: float = 0.22            # share of wall-side tiles in a deposit with ore
    entrance_max_depth: float = 150.0  # m, entrances only open into shallower caves
    depth_size: int = 768              # tiles across the slopes between depths
    min_depth: float = 20.0            # m below ground
    max_depth: float = 600.0
    bump_meters: float = 5.0           # unevenness of cave floors
    level_meters: float = 10.0         # m per ledge level underground
    pool_spacing: int = 64             # tiles, at most one pool per square this big (48+)
    water_pool_chance: float = 0.35    # 0-1
    lava_pool_chance: float = 0.45     # 0-1, only below lava_depth
    lava_depth: float = 300.0          # m
    crack_width: float = 0.04          # 0-0.2, higher = wider crevasses
    pit_threshold: float = 0.75        # 0-1, higher = fewer round pits

@dataclass(frozen=True)
class SiteConfig:
    # Scales every point of interest type in game/content/sites.py
    chance_scale: float = 1.0     # higher = more sites
    spacing_scale: float = 1.0    # 0.5 or more, higher = farther apart

@dataclass(frozen=True)
class WorldConfig:
    climate: ClimateConfig = ClimateConfig()
    elevation: ElevationConfig = ElevationConfig()
    water: WaterConfig = WaterConfig()
    geology: GeologyConfig = GeologyConfig()
    soil: SoilConfig = SoilConfig()
    minerals: MineralConfig = MineralConfig()
    seabed: SeabedConfig = SeabedConfig()
    caves: CaveConfig = CaveConfig()
    sites: SiteConfig = SiteConfig()

def validate(config: WorldConfig) -> None:
    c, e, w = config.climate, config.elevation, config.water
    g, m = config.geology, config.minerals
    require(c.warmest > c.coldest, "climate.warmest must be above climate.coldest")
    require(c.cooling >= 0, "climate.cooling can't be negative")
    require_range("climate.season_shift", c.season_shift, 0, 0.5)

    limits = e.terrain_limits
    require(len(limits) == 5 and all(a < b for a, b in zip(limits, limits[1:])), "elevation.terrain_limits needs 5 increasing values")
    require(limits[1] == 0, "elevation.terrain_limits[1] is sea level and must be 0")
    points = e.continent_points
    require(len(points) == len(e.elevation_points), "elevation.continent_points and elevation_points must be the same length")
    require(all(a < b for a, b in zip(points, points[1:])), "elevation.continent_points must increase")
    require(e.level_meters > 0, "elevation.level_meters must be above 0")

    require(w.river_flow > 0, "water.river_flow must be above 0")
    require_range("water.river_max_half_width", w.river_max_half_width, 0.5, 16)
    require(w.ocean_min_cells >= 1 and w.lake_min_cells >= 1, "water cell minimums must be at least 1")

    require_range("geology.plate_count", g.plate_count, 2, 64)
    require(g.land_volcanoes >= 0 and g.sea_volcanoes >= 0, "volcano counts can't be negative")
    for name in ("coal", "iron", "copper", "gold"):
        require_range(f"geology.{name}_threshold", getattr(g, f"{name}_threshold"), 0, 1)

    require(len(config.soil.rock_fertility) == 5, "soil.rock_fertility needs 5 values")
    for value in config.soil.rock_fertility:
        require_range("soil.rock_fertility", value, 0, 1)
    for field in fields(m):
        require_range(f"minerals.{field.name}", getattr(m, field.name), 0, 1)

    require(w.river_depth > 0, "water.river_depth must be above 0")

    seabed = config.seabed
    require_range("seabed.outcrop_threshold", seabed.outcrop_threshold, 0, 1)
    require(seabed.outcrop_size > 0, "seabed.outcrop_size must be above 0")
    require(seabed.floor_level_meters > 0, "seabed.floor_level_meters must be above 0")

    caves = config.caves
    require_range("caves.tunnel_width", caves.tunnel_width, 0.01, 0.2)
    require(caves.tunnel_size > 0 and caves.chamber_size > 0, "cave sizes must be above 0")
    require(caves.entrance_spacing >= 32, "caves.entrance_spacing must be at least 32")
    require(0 <= caves.min_depth < caves.max_depth, "caves.min_depth must be below caves.max_depth")
    require(caves.level_meters >= 8 and caves.depth_size >= 384,
            "caves.level_meters (8+) or depth_size (384+) would make floors too steep to walk")
    require(caves.pool_spacing >= 60, "caves.pool_spacing must be at least 60")
    require_range("caves.crack_width", caves.crack_width, 0, 0.2)
    require_range("caves.pit_threshold", caves.pit_threshold, 0, 1)
    require(config.sites.chance_scale >= 0 and config.sites.spacing_scale >= 0.5,
            "sites.chance_scale can't be negative and sites.spacing_scale must be at least 0.5")
    for name in ("chamber_threshold", "entrance_chance", "ore_threshold", "ore_share",
                 "water_pool_chance", "lava_pool_chance"):
        require_range(f"caves.{name}", getattr(caves, name), 0, 1)

DEFAULTS: WorldConfig = WorldConfig()
validate(DEFAULTS)  # a typo above stops the game at startup
_active: WorldConfig = DEFAULTS

def _build(defaults: Any, saved: dict) -> Any:
    # Saved values laid over the defaults, so settings added later still get a value
    changes: dict = {}
    for field in fields(defaults):
        if field.name not in saved:
            continue
        value, current = saved[field.name], getattr(defaults, field.name)
        if is_dataclass(current):
            value = _build(current, value)
        elif isinstance(current, tuple):
            value = tuple(value)  # JSON turns tuples into lists
        changes[field.name] = value
    return replace(defaults, **changes)

def active() -> WorldConfig:
    # Call this inside functions, never at import time, or you'll miss a world's own values
    return _active

def use_world_config(saved: dict | None) -> None:
    global _active
    config = _build(DEFAULTS, saved or {})
    validate(config)
    _active = config

def world_config_state() -> dict:
    return asdict(_active)