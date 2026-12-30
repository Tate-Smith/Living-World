# Every survival number. Change these to balance the game.

# Health
MAX_HEALTH: float = 100.0
REGEN_PER_SECOND: float = 0.5       # from food alone
REGEN_HUNGER_SHARE: float = 0.8     # food only heals at this share of hunger or more
CAMPFIRE_HEAL_PER_SECOND: float = 0.6
CAMPFIRE_RANGE_TILES: float = 4.0

# Hunger (100 = full)
MAX_HUNGER: float = 100.0
HUNGER_EMPTY_SECONDS: float = 1500.0  # full to empty while standing
STARVE_DAMAGE_PER_SECOND: float = 1.0
FOOD_VALUES: dict[str, float] = {"berries": 10, "cactus pulp": 8, "meat": 20}
# How much faster (or slower) hunger drops
HUNGER_STANDING: float = 1.0
HUNGER_WALKING: float = 1.3
HUNGER_SPRINTING: float = 2.5
HUNGER_WORKING: float = 1.8         # chopping, mining, digging
HUNGER_RESTING: float = 0.6         # standing still by a campfire

# Stamina
MAX_STAMINA: float = 100.0
SPRINT_MULTIPLIER: float = 1.35
STAMINA_DRAIN_PER_SECOND: float = 20.0
STAMINA_REGEN_STANDING: float = 25.0
STAMINA_REGEN_WALKING: float = 8.0
STAMINA_REGEN_DELAY: float = 1.0     # seconds after sprinting
STAMINA_RECOVERED: float = 20.0      # needed to sprint again after running out

# Death
KEEP_INVENTORY: bool = True          # False = drop everything where you die

# Environmental damage
FIRE_DAMAGE_PER_SECOND: float = 8.0
TORNADO_DAMAGE_PER_LEVEL: float = 4.0  # per second
LIGHTNING_DAMAGE: float = 30.0
LIGHTNING_RADIUS_TILES: float = 2.0

# Predators: damage per bite. Remove a line to make that animal harmless.
PREDATOR_DAMAGE: dict[str, float] = {
    "Wolf": 8, "Brown bear": 18, "Black bear": 14, "Polar bear": 18,
    "Lion": 15, "Jaguar": 14, "Mountain lion": 14,
}
PREDATOR_NOTICE_TILES: float = 6.0   # how close before they come for you
BITE_DISTANCE: float = 28.0          # pixels
BITE_COOLDOWN: float = 1.2           # seconds between bites