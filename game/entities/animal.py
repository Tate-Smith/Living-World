# One animal: what it needs, what it decides, and how it moves

import random
import pygame
from game.core.settings import BLOCK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.entities.entity import Entity
from game.content.species import Species
from game.entities.survival import (BIG, SMALL, HUNGER_SECONDS, HUNGRY, TIRES_AFTER, TIRED_SPEED, GROW_UP,
                                    BREED_WAIT, GRAZE_PLANTS, STARVE_SECONDS, HUNTER_STARVE_SECONDS,
                                    FORAGE_EVERY, WATER_FOOD_SECONDS, SCRAPS, DEFAULT_SCRAPS, lifespan_of)
from game.world.world import World
from game.systems.weather_system import shortest
from typing import Callable
from game.core import survival_settings as rules
from game.config.simulation import SIM
from game.content.terrain import WATER_NAMES as WATER

RADIUS = 8  # collision size in pixels
THINK_EVERY = SIM.animals.think_every  # seconds between decisions
NEARBY = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))  # tiles within reach
DANGERS = ("Fire", "Tornado")  # everything runs from these
FLEE_DISTANCE = 16 * BLOCK_SIZE  # how far to keep running once out of sight of danger

def offset_to(start: pygame.Vector2, end: pygame.Vector2):
    # Arrow from start to end, the short way around the wrapping world
    return pygame.Vector2(shortest(end.x - start.x, WORLD_WIDTH * BLOCK_SIZE), shortest(end.y - start.y, WORLD_HEIGHT * BLOCK_SIZE))

class Animal(Entity):
    def __init__(self, id: int, x: float, y: float, species: Species, home: tuple, age: float = GROW_UP):
        super().__init__(id, x, y, species.name)
        self._species = species
        self._home = home  # chunk it spawned in
        self._variant = random.randint(1, 5)  # which color
        self._direction = pygame.Vector2()    # (0, 0) = standing
        self._action = "idle"                 # which animation to show
        self._facing_left = False
        self._timer = random.uniform(0, 3)    # until it changes its mind
        self._clock = random.random()         # so herds don't step in sync
        self._swimming = species.moves == "water"
        self._think_in = random.uniform(0, THINK_EVERY)  # spread out the work
        self._age = age                        # seconds; babies start at 0
        self._hunger = random.uniform(0, 0.7)  # 0 = full, 1 = starving
        self._tired = 0.0                      # seconds spent fleeing
        self._fleeing = False
        self._breed_wait = random.uniform(120, BREED_WAIT)
        self._flee_left = 0.0                  # pixels still to run
        self._resting = False                  # asleep for this part of the day
        self._starving: float = 0.0  # seconds spent completely starving
        self._forage_in: float = 0.0
        self._lifespan: float = lifespan_of(species.name) * random.uniform(0.8, 1.2)

    # ---------- Questions other code asks ----------

    def get_species(self):
        return self._species

    def get_position(self):
        return self._position.copy()

    def get_home(self):
        return self._home

    def get_variant(self):
        return self._variant

    def is_flying(self):
        return self._action == "fly"

    def is_young(self):
        return self._age < GROW_UP

    def is_hungry(self):
        return self._hunger > HUNGRY

    def feed(self):
        self._hunger = 0.0

    def can_breed(self):
        return not self.is_young() and self._hunger < HUNGRY and self._breed_wait <= 0

    def bred(self):
        self._breed_wait = BREED_WAIT

    def get_look(self):
        # Everything the drawing code needs
        action = self._action
        if self._swimming and action != "fly":
            action = "fast swim" if action == "run" else "swim"
        return self._species.name, self._variant, action, self._facing_left, self._clock

    # ---------- Needs ----------

    def live(self, dt: float, world: World, appetite: float = 1.0) -> None:
        # Time passing: age, hunger, tiredness and eating
        self._age += dt
        self._breed_wait -= dt
        rate = appetite * (0.3 if self._resting else 1.0)  # sleeping uses little
        self._hunger = min(1.0, self._hunger + rate * dt / HUNGER_SECONDS)

        # Tiredness builds while fleeing and wears off half as fast
        self._tired = self._tired + dt if self._fleeing else max(0.0, self._tired - dt / 2)

        # The starving clock only resets after a real meal
        if self._hunger >= 1.0:
            self._starving += dt
        elif self._hunger < HUNGRY:
            self._starving = 0.0

        if self._species.hunts or self._fleeing or not self.is_hungry():
            return  # predators only eat what they catch
        if not self._near_loaded(self._position, world):
            return
        if self._swimming:
            self._hunger = max(0.0, self._hunger - dt / WATER_FOOD_SECONDS)
            return

        self._forage_in -= dt
        if self._forage_in <= 0:
            self._forage_in = FORAGE_EVERY
            if self._eat_nearby_plant(world):
                return

        # Nothing to graze, so make do with scraps from the ground
        tile = (int(self._position.x // BLOCK_SIZE), int(self._position.y // BLOCK_SIZE))
        share = SCRAPS.get(world.get_tile_name(*tile), DEFAULT_SCRAPS)
        self._hunger = max(0.0, self._hunger - share * rate * dt / HUNGER_SECONDS)

    def _eat_nearby_plant(self, world: World) -> bool:
        tx, ty = int(self._position.x // BLOCK_SIZE), int(self._position.y // BLOCK_SIZE)
        for dx, dy in NEARBY:
            x, y = tx + dx, ty + dy
            if world.get_plant_name(x, y) in GRAZE_PLANTS and not world.is_sapling(x, y):
                world.harvest(x, y)  # it grows back later
                self.feed()
                return True
        return False

    def death_cause(self) -> str | None:
        # "old age", "hunger", or None if it's still going
        if self._age >= self._lifespan:
            return "old age"
        limit = HUNTER_STARVE_SECONDS if self._species.hunts else STARVE_SECONDS
        return "hunger" if self._starving >= limit else None

    def catch_up(self, elapsed: float) -> None:
        # A cheap stand-in for the time spent unloaded
        self._age += elapsed
        self._breed_wait = max(0.0, self._breed_wait - elapsed)
        if elapsed > HUNGER_SECONDS:
            self._hunger = random.uniform(0.0, 0.7)
            self._starving = 0.0
            self._flee_left, self._fleeing = 0.0, False

    # ---------- Decisions ----------

    def think(self, dt: float, look_around: Callable[[], list]) -> None:
        # look_around returns [(name, position)], and is only called when needed
        # others = [(name, position)] of everything that might matter to it
        self._timer -= dt
        self._think_in -= dt
        if self._think_in > 0:
            return
        self._think_in = THINK_EVERY

        others = look_around()

        species = self._species
        sight = species.sight * BLOCK_SIZE
        if self._resting:
            sight *= 0.6  # dozing animals notice less
        # Fire and tornadoes are noticed from farther than anything else
        danger = (self._closest(others, DANGERS, 12 * BLOCK_SIZE) or self._closest(others, species.flees, sight))
        prey = self._closest(others, species.hunts, sight) if self.is_hungry() and not self._resting else None
        # Predators come after you when you get close, hungry or not
        if (not prey and species.name in rules.PREDATOR_DAMAGE and not self._resting and not self.is_young()):
            prey = self._closest(others, ("Player",), rules.PREDATOR_NOTICE_TILES * BLOCK_SIZE)
        fast = "fly" if species.flies else "run"

        if danger:                       # 1. get directly away
            self._flee_left = FLEE_DISTANCE  # starts over while danger is near
            self._fleeing = True
            self._go(-danger, fast)
            return
        if self._flee_left > 0:          #    out of sight, but keep going
            self._go(self._direction, fast)
            return
        if self._fleeing:                #    far enough: calm down
            self._fleeing = False
            self._timer = 0.0

        if prey:                         # 2. chase until within reach
            self._go(prey if prey.length() > 16 else pygame.Vector2(), fast)
        elif self._timer <= 0 or self._action == "run":  # 3. relax
            self._timer = random.uniform(2, 6)
            anywhere = pygame.Vector2(1, 0).rotate(random.uniform(0, 360))
            if self._resting:            # stay put
                self._go(pygame.Vector2(), "idle")
            elif species.flies and random.random() < 0.3:
                self._go(anywhere, "fly")
            elif random.random() < 0.5 and species.moves != "water":
                self._go(pygame.Vector2(), "idle")
            else:                        # fish never stop swimming
                self._go(anywhere, "walk")

    def _closest(self, others: list, names: tuple, limit: float):
        # Arrow to the nearest thing with one of these names, or None
        best = None
        for name, position in others:
            if name in names:
                arrow = offset_to(self._position, position)
                if 0 < arrow.length() < limit:
                    best, limit = arrow, arrow.length()
        return best

    def _go(self, direction: pygame.Vector2, action: str):
        if direction.length_squared() == 0:
            self._direction, self._action = pygame.Vector2(), "idle"
            return
        self._direction, self._action = direction.normalize(), action
        if abs(self._direction.x) > 0.1:  # don't flicker when going straight up
            self._facing_left = self._direction.x < 0

    def set_resting(self, resting: bool):
        self._resting = resting

    def is_resting(self) -> bool:
        return self._resting

    def get_state(self) -> dict:
        return {"species": self._species.name, "x": self._position.x, "y": self._position.y,
                "home": self._home, "variant": self._variant, "age": self._age,
                "hunger": self._hunger, "breed_wait": self._breed_wait,
                "starving": self._starving, "lifespan": self._lifespan}

    def load_state(self, state: dict) -> None:
        self._variant = state["variant"]
        self._hunger = state["hunger"]
        self._breed_wait = state["breed_wait"]
        # Older saves don't have these two
        self._starving = state.get("starving", 0.0)
        self._lifespan = state.get("lifespan", self._lifespan)

    # ---------- Movement ----------

    def _near_loaded(self, pos: pygame.Vector2, world: World):
        # True if this tile and the ones around it are all loaded
        tx, ty = int(pos.x // BLOCK_SIZE), int(pos.y // BLOCK_SIZE)
        return all(world.is_loaded(tx + dx, ty + dy) for dx in (-1, 1) for dy in (-1, 1))

    def _can_enter(self, new: pygame.Vector2, world: World):
        # Never leave loaded land, or asking the map would generate chunks
        if not self._near_loaded(new, world):
            return False
        tx, ty = int(new.x // BLOCK_SIZE), int(new.y // BLOCK_SIZE)
        if self._action == "fly":
            return not world.is_wall(tx, ty)  # only cave walls stop flyers
        wet = world.get_tile_name(tx, ty) in WATER
        moves = self._species.moves
        if moves == "water":
            return wet
        if moves == "land" and wet:
            return False
        return world.can_move(self._position, new, RADIUS)

    def push(self, pull: tuple, dt: float, world: World):
        # Storms drag animals. pull is in pixels per second, the same as for you.
        force = pygame.Vector2(pull)
        if not force or not self._near_loaded(self._position, world):
            return
        if self._species.moves == "water" and self._swimming:
            return                 # underwater, out of the wind
        if self._action == "fly":
            force *= 1.5           # nothing to hold on to
        elif self._species.name in BIG:
            force *= 0.5           # heavy animals hold their ground
        elif self._species.name in SMALL:
            force *= 1.3
        step = force * dt
        # One direction at a time, so they slide along walls instead of sticking
        for axis in (pygame.Vector2(step.x, 0), pygame.Vector2(0, step.y)):
            new = self._position + axis
            if axis and self._can_enter(new, world):
                self._position = pygame.Vector2(new.x % (WORLD_WIDTH * BLOCK_SIZE), new.y % (WORLD_HEIGHT * BLOCK_SIZE))

    def move(self, dt: float, world: World):
        self._clock += dt
        # At the edge of loaded land, wait. Any check here would build a chunk.
        if not self._near_loaded(self._position, world):
            return
        tile = (int(self._position.x // BLOCK_SIZE), int(self._position.y // BLOCK_SIZE))
        self._swimming = world.get_tile_name(*tile) in WATER

        # A bird can't land on water (unless it swims) or inside a tree
        if self._species.flies and self._action != "fly":
            blocked = world.collides(self._position, RADIUS)
            if blocked or (self._swimming and self._species.moves == "land"):
                direction = self._direction if self._direction.length_squared() else pygame.Vector2(1, 0)
                self._go(direction, "fly")

        if self._direction.length_squared() == 0:
            return
        speed = self._species.run if self._action in ("run", "fly") else self._species.walk
        if self._action != "fly" and self._species.moves == "land":
            speed *= world.speed_at(self._position)  # mud, wetland, flooding
        if self._fleeing and self._tired > TIRES_AFTER:
            speed *= TIRED_SPEED  # this is what lets predators catch up
        if self.is_young():
            speed *= 0.8
        step = self._direction * speed * dt
        if self._fleeing:
            self._flee_left -= speed * dt

        # A fleeing animal never doubles back toward what scared it
        turns = (0, 45, -45, 90, -90) if self._fleeing else (0, 45, -45, 90, -90, 180)
        for angle in turns:
            new = self._position + step.rotate(angle)
            if self._can_enter(new, world):
                self._position = pygame.Vector2(new.x % (WORLD_WIDTH * BLOCK_SIZE), new.y % (WORLD_HEIGHT * BLOCK_SIZE))
                if self._fleeing and angle:  # follow the way around the obstacle
                    self._go(step.rotate(angle), self._action)
                return
        self._timer = 0.0  # stuck: choose again