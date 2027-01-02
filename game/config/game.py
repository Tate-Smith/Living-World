# Player and gameplay settings. Changes apply to every world.

from dataclasses import dataclass, field
from game.config.validate import require, require_range, require_no_negatives

@dataclass(frozen=True)
class WindowConfig:
    width: int = 1280
    height: int = 720
    title: str = "Living World"
    fps: int = 60
    max_dt: float = 0.05   # longest time step, seconds
    seed: int = 42         # fallback seed

@dataclass(frozen=True)
class WorldSizeConfig:
    # Changing the size breaks existing saves
    width: int = 10240     # tiles, a multiple of 16
    height: int = 10240    # tiles, a multiple of 16
    spawn_radius: int = 10

@dataclass(frozen=True)
class PlayerConfig:
    speed: float = 300.0                 # pixels per second
    reach_tiles: float = 3.0             # interaction distance
    swing_seconds: float = 0.35          # time between hits
    message_seconds: float = 3.0
    autosave_seconds: float = 60
    max_climb_levels: int = 1            # taller steps up are cliffs

@dataclass(frozen=True)
class HealthConfig:
    maximum: float = 100.0
    regen_per_second: float = 0.5        # from food alone
    regen_hunger_share: float = 0.8      # 0-1, hunger needed to heal
    campfire_heal_per_second: float = 0.6
    campfire_range_tiles: float = 4.0

@dataclass(frozen=True)
class HungerConfig:
    maximum: float = 100.0
    empty_seconds: float = 1500.0        # full to empty while standing
    starve_damage_per_second: float = 1.0
    food_values: dict[str, float] = field(
        default_factory=lambda: {"berries": 10, "cactus pulp": 8, "meat": 20})
    # Multipliers on how fast hunger drops
    standing: float = 1.0
    walking: float = 1.3
    sprinting: float = 2.5
    working: float = 1.8
    resting: float = 0.6                 # still, by a campfire

@dataclass(frozen=True)
class StaminaConfig:
    maximum: float = 100.0
    sprint_multiplier: float = 1.35
    drain_per_second: float = 20.0
    regen_standing: float = 25.0
    regen_walking: float = 8.0
    regen_delay: float = 1.0             # seconds after sprinting
    recovered: float = 20.0              # needed to sprint again

@dataclass(frozen=True)
class DamageConfig:
    keep_inventory: bool = True
    fire_per_second: float = 8.0
    tornado_per_level: float = 4.0       # per second
    lightning: float = 30.0
    lightning_radius_tiles: float = 2.0
    # Damage per bite. Remove an animal to make it harmless.
    predators: dict[str, float] = field(default_factory=lambda: {"Wolf": 8, "Brown bear": 18, "Black bear": 14, "Polar bear": 18,
        "Lion": 15, "Jaguar": 14, "Mountain lion": 14, "Cave spider": 5})
    predator_notice_tiles: float = 6.0
    bite_distance: float = 28.0          # pixels
    bite_cooldown: float = 1.2           # seconds

@dataclass(frozen=True)
class ItemConfig:
    pickup_radius: float = 24            # pixels
    pickup_delay: float = 1.0            # seconds
    despawn_seconds: float = 600         # tools never despawn
    blink_seconds: float = 30            # warning before despawn
    dig_hits: int = 2
    refill_seconds: float = 300          # dug sand refills
    chest_break_hits: int = 3
    campfire_light_tiles: float = 5.0

@dataclass(frozen=True)
class DebugConfig:
    profile_frames: int = 300   # frames recorded when you press P
    refresh_seconds: float = 0.25   # how often the debug text updates

@dataclass(frozen=True)
class WaterPlayConfig:
    shallow_depth: float = 5.0   # m, deeper than this and you swim
    wade_speed: float = 0.65     # movement multiplier
    swim_speed: float = 0.45
    flood_speed: float = 0.6     # applied on flooded ground

@dataclass(frozen=True)
class ReliefConfig:
    hillshade_strength: float = 0.25   # 0-1, how strongly slopes are lit
    hillshade_meters: float = 25.0     # rise per tile that gives full strength
    shadow_brightness: float = 0.7     # 0-1, lower = darker shadow below ledges
    shadow_px: int = 3                 # shadow width per level of height
    face_px_per_level: int = 7         # cliff face height per level
    face_max_px: int = 22              # tallest cliff face (under 32)
    steep_meters: float = 11.0         # rise per tile that makes a step look rocky
    steep_face_px: int = 10            # rock face height on steep steps
    depth_bands: tuple[float, ...] = (2, 5, 20, 200)  # m, edges between water colors
    # Brightness for each band, one more value than depth_bands
    depth_shades: tuple[float, ...] = (1.3, 1.15, 1.0, 0.85, 0.7)
    shadow_max_px: int = 20

@dataclass(frozen=True)
class UnderwaterConfig:
    dive_depth: float = 2.0              # m, shallowest water you can dive in
    swim_speed: float = 0.55             # movement multiplier
    breath_seconds: float = 30.0
    breath_refill_per_second: float = 10.0  # seconds of breath regained each second
    drown_damage_per_second: float = 10.0
    shallow_tint: tuple[int, int, int] = (170, 215, 235)  # screen is multiplied by this
    deep_tint: tuple[int, int, int] = (12, 20, 42)
    tint_full_depth: float = 300.0       # m where the deep tint is reached
    night_dim: float = 0.5               # 0-1, extra darkness at midnight
    bubbles: int = 25
    diver_light_tiles: float = 3.0       # faint glow around you
    diver_light: tuple[int, int, int] = (110, 135, 165)
    # Holding Space to surface takes longer the deeper you are
    surface_base_seconds: float = 0.5
    surface_seconds_per_100m: float = 1.0
    surface_max_seconds: float = 10.0    # keep below breath_seconds

@dataclass(frozen=True)
class SunConfig:
    step_hours: float = 0.5      # game hours between shadow updates
    latitude_drop: float = 0.6   # 0-1, how much lower the sun sits far from the warm band
    max_length: float = 4.0      # longest shadows, near sunrise and sunset

@dataclass(frozen=True)
class LightConfig:
    torch_tiles: float = 5.0             # held or placed
    torch_color: tuple[int, int, int] = (255, 205, 140)
    cave_tint: tuple[int, int, int] = (6, 6, 10)   # how dark unlit caves are
    cave_player_tiles: float = 2.5       # faint light around you with no torch
    cave_player_color: tuple[int, int, int] = (100, 100, 110)
    lava_tiles: float = 3.5              # how far lava's glow reaches

@dataclass(frozen=True)
class ExploreConfig:
    discovery_radius: int = 12   # tiles at which a place counts as found

@dataclass(frozen=True)
class GameConfig:
    window: WindowConfig = WindowConfig()
    world_size: WorldSizeConfig = WorldSizeConfig()
    player: PlayerConfig = PlayerConfig()
    health: HealthConfig = HealthConfig()
    hunger: HungerConfig = HungerConfig()
    stamina: StaminaConfig = StaminaConfig()
    damage: DamageConfig = DamageConfig()
    items: ItemConfig = ItemConfig()
    water: WaterPlayConfig = WaterPlayConfig()
    relief: ReliefConfig = ReliefConfig()
    underwater: UnderwaterConfig = UnderwaterConfig()
    sun: SunConfig = SunConfig()
    light: LightConfig = LightConfig()
    explore: ExploreConfig = ExploreConfig()
    debug: DebugConfig = DebugConfig()

def validate(config: GameConfig) -> None:
    require_no_negatives(config)
    for name, value in (("window.fps", config.window.fps), ("window.max_dt", config.window.max_dt),
            ("player.speed", config.player.speed), ("health.maximum", config.health.maximum),
            ("hunger.maximum", config.hunger.maximum), ("hunger.empty_seconds", config.hunger.empty_seconds),
            ("stamina.maximum", config.stamina.maximum), ("items.dig_hits", config.items.dig_hits),
            ("debug.profile_frames", config.debug.profile_frames),
            ("water.shallow_depth", config.water.shallow_depth), ("water.wade_speed", config.water.wade_speed),
            ("water.swim_speed", config.water.swim_speed), ("water.flood_speed", config.water.flood_speed),
            ("items.chest_break_hits", config.items.chest_break_hits)):
        require(value > 0, f"{name} must be above 0")
    require_range("health.regen_hunger_share", config.health.regen_hunger_share, 0, 1)
    require(config.items.campfire_light_tiles >= 0.5, "items.campfire_light_tiles must be at least 0.5")

    under = config.underwater
    require(under.breath_seconds > 0 and under.swim_speed > 0 and under.tint_full_depth > 0,
        "underwater.breath_seconds, swim_speed and tint_full_depth must be above 0")
    require_range("underwater.night_dim", under.night_dim, 0, 1)

    require(0 < under.surface_max_seconds < under.breath_seconds, "underwater.surface_max_seconds must be above 0 and below breath_seconds")
    require(config.sun.step_hours > 0 and config.sun.max_length >= 1, "sun.step_hours must be above 0 and sun.max_length at least 1")
    require_range("sun.latitude_drop", config.sun.latitude_drop, 0, 1)

    require(config.light.torch_tiles >= 0.5 and config.light.cave_player_tiles >= 0,
        "light.torch_tiles must be at least 0.5 and cave_player_tiles can't be negative")

    view = config.relief
    require(view.hillshade_meters > 0, "relief.hillshade_meters must be above 0")
    require_range("relief.hillshade_strength", view.hillshade_strength, 0, 1)
    require_range("relief.shadow_brightness", view.shadow_brightness, 0, 1)
    require_range("relief.face_max_px", view.face_max_px, 8, 30)
    require_range("relief.steep_face_px", view.steep_face_px, 8, 30)
    require(list(view.depth_bands) == sorted(view.depth_bands), "relief.depth_bands must increase")
    require(len(view.depth_shades) == len(view.depth_bands) + 1, "relief.depth_shades needs one more value than depth_bands")
    require(config.player.max_climb_levels >= 1, "player.max_climb_levels must be at least 1")
    require(config.explore.discovery_radius >= 4, "explore.discovery_radius must be at least 4")

GAME: GameConfig = GameConfig()
validate(GAME)