# Short names for survival values. Tune them in game/config/game.py.

from game.config.game import GAME

_health, _hunger, _stamina, _damage = GAME.health, GAME.hunger, GAME.stamina, GAME.damage

MAX_HEALTH: float = _health.maximum
REGEN_PER_SECOND: float = _health.regen_per_second
REGEN_HUNGER_SHARE: float = _health.regen_hunger_share
CAMPFIRE_HEAL_PER_SECOND: float = _health.campfire_heal_per_second
CAMPFIRE_RANGE_TILES: float = _health.campfire_range_tiles

MAX_HUNGER: float = _hunger.maximum
HUNGER_EMPTY_SECONDS: float = _hunger.empty_seconds
STARVE_DAMAGE_PER_SECOND: float = _hunger.starve_damage_per_second
FOOD_VALUES: dict[str, float] = _hunger.food_values
HUNGER_STANDING: float = _hunger.standing
HUNGER_WALKING: float = _hunger.walking
HUNGER_SPRINTING: float = _hunger.sprinting
HUNGER_WORKING: float = _hunger.working
HUNGER_RESTING: float = _hunger.resting

MAX_STAMINA: float = _stamina.maximum
SPRINT_MULTIPLIER: float = _stamina.sprint_multiplier
STAMINA_DRAIN_PER_SECOND: float = _stamina.drain_per_second
STAMINA_REGEN_STANDING: float = _stamina.regen_standing
STAMINA_REGEN_WALKING: float = _stamina.regen_walking
STAMINA_REGEN_DELAY: float = _stamina.regen_delay
STAMINA_RECOVERED: float = _stamina.recovered

KEEP_INVENTORY: bool = _damage.keep_inventory

FIRE_DAMAGE_PER_SECOND: float = _damage.fire_per_second
TORNADO_DAMAGE_PER_LEVEL: float = _damage.tornado_per_level
LIGHTNING_DAMAGE: float = _damage.lightning
LIGHTNING_RADIUS_TILES: float = _damage.lightning_radius_tiles

PREDATOR_DAMAGE: dict[str, float] = _damage.predators
PREDATOR_NOTICE_TILES: float = _damage.predator_notice_tiles
BITE_DISTANCE: float = _damage.bite_distance
BITE_COOLDOWN: float = _damage.bite_cooldown