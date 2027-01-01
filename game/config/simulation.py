# Environment and wildlife simulation settings. Changes apply to every world.

from dataclasses import dataclass, field
from game.config.validate import require, require_range, require_no_negatives

@dataclass(frozen=True)
class TimeConfig:
    day_seconds: float = 1200            # one game day in real seconds
    year_seconds: float = 120000
    start_hour: float = 8.0
    dawn: float = 6.0                    # middle of sunrise
    dusk: float = 20.0                   # middle of sunset
    twilight_hours: float = 2.0
    night_color: tuple[int, int, int] = (80, 95, 150)

@dataclass(frozen=True)
class AnimalConfig:
    group_chance: float = 0.2            # 0-1, per chunk
    think_every: float = 0.2             # seconds between decisions
    hunger_seconds: float = 240          # full to starving
    hungry: float = 0.5                  # 0-1, above this they look for food
    catch_distance: float = 22           # pixels
    tires_after: float = 4               # seconds of fleeing
    tired_speed: float = 0.65            # share of normal speed
    grow_up: float = 300                 # seconds
    breed_wait: float = 600              # seconds
    breed_distance: float = 64           # pixels
    carcass_seconds: float = 1200
    repopulate_seconds: float = 1200
    starve_seconds: float = 600
    hunter_starve_seconds: float = 1800
    forage_every: float = 1.0
    water_food_seconds: float = 60
    # Share of hunger offset by scraps on each ground. Below 1 = slowly starving.
    scraps: dict[str, float] = field(default_factory=lambda: {"sand": 1.5, "desert": 1.1, "snow": 0.9, "ice": 0.9, "rock": 0.9,
                                                                      "moss floor": 1.3, "cave floor": 1.2, "granite floor": 1.2, 
                                                                      "basalt floor": 1.2, "deep floor": 1.2,})
    default_scraps: float = 0.5
    small_lifespan: float = 60000        # seconds
    medium_lifespan: float = 180000
    big_lifespan: float = 360000
    cave_group_chance: float = 0.3       # 0-1, per underground chunk

@dataclass(frozen=True)
class WeatherConfig:
    rarity: float = 3                    # each storm level is this much rarer
    land_weaken_seconds: float = 20      # hurricane loses a level
    storm_every: tuple[float, float] = (5400, 9000)    # seconds (min, max)
    first_storm: tuple[float, float] = (900, 3600)

@dataclass(frozen=True)
class FireConfig:
    burn_seconds: float = 3.0
    max_burning: int = 350
    natural_every: tuple[float, float] = (5400, 9000)  # seconds (min, max)

@dataclass(frozen=True)
class EnvironmentConfig:
    melt_seconds: float = 12000          # higher = slower melting
    max_snow_patches: int = 40

@dataclass(frozen=True)
class RecoveryConfig:
    # "Growth seconds": damp, warm weather counts faster
    scar_heals: float = 120
    burn_heals: float = 180
    plant_regrows: float = 300
    tree_regrows: float = 1200
    seed_every: float = 60
    seeds_per_round: int = 6
    max_planted: int = 6000
    ash_bloom: float = 0.1               # 0-1
    damage_fades: float = 15             # real seconds
    rock_returns: float = 30
    wet_rainfall: float = 2000.0         # mm/year that counts as fully moist

@dataclass(frozen=True)
class SimulationConfig:
    time: TimeConfig = TimeConfig()
    animals: AnimalConfig = AnimalConfig()
    weather: WeatherConfig = WeatherConfig()
    fire: FireConfig = FireConfig()
    environment: EnvironmentConfig = EnvironmentConfig()
    recovery: RecoveryConfig = RecoveryConfig()

def validate(config: SimulationConfig) -> None:
    require_no_negatives(config)
    t, a = config.time, config.animals
    for name, value in (("time.day_seconds", t.day_seconds), ("time.year_seconds", t.year_seconds),
            ("time.twilight_hours", t.twilight_hours), ("animals.hunger_seconds", a.hunger_seconds),
            ("animals.breed_wait", a.breed_wait), ("animals.water_food_seconds", a.water_food_seconds),
            ("environment.melt_seconds", config.environment.melt_seconds),
            ("recovery.seed_every", config.recovery.seed_every),
            ("recovery.wet_rainfall", config.recovery.wet_rainfall)):
        require(value > 0, f"{name} must be above 0")
    require(0 <= t.dawn < t.dusk <= 24, "time.dawn must be before time.dusk, within 0-24")
    require(a.breed_wait >= 120, "animals.breed_wait must be at least 120")
    require_range("animals.group_chance", a.group_chance, 0, 1)
    require_range("recovery.ash_bloom", config.recovery.ash_bloom, 0, 1)
    for name, (low, high) in (("weather.storm_every", config.weather.storm_every), ("weather.first_storm", config.weather.first_storm),
                              ("fire.natural_every", config.fire.natural_every)):
        require(0 <= low <= high, f"{name} must be (min, max)")

    require_range("animals.cave_group_chance", a.cave_group_chance, 0, 1)

SIM: SimulationConfig = SimulationConfig()
validate(SIM)