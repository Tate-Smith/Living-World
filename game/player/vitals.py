# Your health, hunger and stamina

from game.core import survival_settings as rules
from game.config.game import GAME

HURT_FLASH: float = 0.25  # seconds the screen edge stays red

class Vitals:
    def __init__(self) -> None:
        self.health: float = rules.MAX_HEALTH
        self.hunger: float = rules.MAX_HUNGER
        self.stamina: float = rules.MAX_STAMINA
        self.cause: str = ""          # what hurt you last
        self.hurt_left: float = 0.0
        self._rest: float = 0.0       # wait before stamina returns
        self._winded: bool = False    # ran out, still recovering
        self.breath: float = GAME.underwater.breath_seconds  # seconds of air left

    def damage(self, amount: float, cause: str) -> None:
        self.health = max(0.0, self.health - amount)
        self.cause = cause
        self.hurt_left = HURT_FLASH

    def is_dead(self) -> bool:
        return self.health <= 0

    def can_sprint(self) -> bool:
        return self.stamina > 0 and not self._winded

    def eat(self, item_id: str) -> bool:
        # False if you're already full
        if self.hunger > rules.MAX_HUNGER - 1:
            return False
        self.hunger = min(rules.MAX_HUNGER, self.hunger + rules.FOOD_VALUES[item_id])
        return True

    def thirsty(self) -> bool:
        return self.stamina < rules.MAX_STAMINA - 1

    def drink(self) -> str:
        # Fresh water gets your breath back
        self.stamina = rules.MAX_STAMINA
        self._winded = False
        return "You drink and feel rested"

    def _hunger_rate(self, moving: bool, sprinting: bool, working: bool, near_campfire: bool) -> float:
        # The most demanding activity wins
        if sprinting:
            return rules.HUNGER_SPRINTING
        if working:
            return rules.HUNGER_WORKING
        if moving:
            return rules.HUNGER_WALKING
        return rules.HUNGER_RESTING if near_campfire else rules.HUNGER_STANDING

    def update(self, dt: float, moving: bool, sprinting: bool, working: bool, near_campfire: bool, underwater: bool = False) -> None:
        if self.is_dead():
            return  # no healing back from zero
        self.hurt_left = max(0.0, self.hurt_left - dt)
        drain = rules.MAX_HUNGER / rules.HUNGER_EMPTY_SECONDS
        drain *= self._hunger_rate(moving, sprinting, working, near_campfire)
        self.hunger = max(0.0, self.hunger - drain * dt)

        if self.hunger <= 0:
            self.damage(rules.STARVE_DAMAGE_PER_SECOND * dt, "starvation")
        else:
            heal = 0.0
            if self.hunger >= rules.MAX_HUNGER * rules.REGEN_HUNGER_SHARE:
                heal += rules.REGEN_PER_SECOND
            if near_campfire:
                heal += rules.CAMPFIRE_HEAL_PER_SECOND
            self.health = min(rules.MAX_HEALTH, self.health + heal * dt)

        self._update_stamina(dt, moving, sprinting)
        self._update_breath(dt, underwater)

    def _update_stamina(self, dt: float, moving: bool, sprinting: bool) -> None:
        if sprinting:
            self.stamina = max(0.0, self.stamina - rules.STAMINA_DRAIN_PER_SECOND * dt)
            self._rest = rules.STAMINA_REGEN_DELAY
            if self.stamina <= 0:
                self._winded = True
            return
        self._rest = max(0.0, self._rest - dt)
        if self._rest == 0:
            regen = rules.STAMINA_REGEN_WALKING if moving else rules.STAMINA_REGEN_STANDING
            self.stamina = min(rules.MAX_STAMINA, self.stamina + regen * dt)
        if self.stamina >= min(rules.STAMINA_RECOVERED, rules.MAX_STAMINA):
            self._winded = False

    def _update_breath(self, dt: float, underwater: bool) -> None:
        config = GAME.underwater
        if not underwater:
            self.breath = min(config.breath_seconds, self.breath + config.breath_refill_per_second * dt)
            return
        self.breath = max(0.0, self.breath - dt)
        if self.breath == 0:
            self.damage(config.drown_damage_per_second * dt, "drowning")

    def reset(self) -> None:
        # Back to full after dying
        self.health = rules.MAX_HEALTH
        self.hunger = rules.MAX_HUNGER
        self.stamina = rules.MAX_STAMINA
        self.hurt_left = self._rest = 0.0
        self._winded = False
        self.breath = GAME.underwater.breath_seconds

    def get_state(self) -> dict:
        return {"health": self.health, "hunger": self.hunger, "stamina": self.stamina, "cause": self.cause, "breath": self.breath}

    def load_state(self, state: dict) -> None:
        # min() keeps old saves valid if you lower a maximum
        self.health = min(state["health"], rules.MAX_HEALTH)
        self.hunger = min(state["hunger"], rules.MAX_HUNGER)
        self.stamina = min(state["stamina"], rules.MAX_STAMINA)
        self.cause = state.get("cause", "")
        full = GAME.underwater.breath_seconds
        self.breath = min(state.get("breath", full), full)