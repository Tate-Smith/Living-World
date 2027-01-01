# Spawns, updates, removes and draws all the animals, and decides who lives

import math
import random
import pygame
from game.core.settings import BLOCK_SIZE, CHUNK_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from game.core.camera import Camera
from game.entities.animal import Animal, offset_to
from game.entities.entity_manager import EntityManager
from game.entities.spatial_grid import SpatialGrid
from game.content.species import SPECIES, Species
from game.entities.survival import Carcass, loot, is_resting, lifespan_of, CATCH_DISTANCE, BREED_DISTANCE, BREED_WAIT, GROW_UP, REPOPULATE
from game.render.animal_sprites import AnimalSprites
from game.render.remains import make_remains
from game.systems.weather_system import WeatherSystem
from game.world.world import World
from game.config.simulation import SIM

FRAME_SECONDS = {"idle": 1.0, "walk": 0.18, "run": 0.09, "swim": 0.2, "fast swim": 0.1, "fly": 0.12}  # time per frame
GROUP_CHANCE = SIM.animals.group_chance
FLY_HEIGHT = 28     # how far above its shadow a flying animal is drawn
YOUNG_SIZE = 0.65   # babies are drawn smaller
CHUNK_PIXELS = BLOCK_SIZE * CHUNK_SIZE
NOTICE_DISTANCE = 12 * BLOCK_SIZE  # the farthest anything is ever noticed
GRID_CELL = 8 * BLOCK_SIZE

def chunk_of(position: pygame.Vector2) -> tuple[int, int]:
    return int(position.x) // CHUNK_PIXELS, int(position.y) // CHUNK_PIXELS

def new_grid() -> SpatialGrid:
    return SpatialGrid(GRID_CELL, WORLD_WIDTH * BLOCK_SIZE, WORLD_HEIGHT * BLOCK_SIZE)

class AnimalManager(EntityManager):
    def __init__(self, seed: int, species: list[Species] = SPECIES, group_chance: float = GROUP_CHANCE) -> None:
        self._species_list: list[Species] = species  # what can live on this layer
        self._group_chance: float = group_chance
        super().__init__()  # gives us self._entities: id -> animal
        self._seed: int = seed
        self._active: set = set()  # loaded chunks already filled
        self._saved: dict = {}     # unloaded chunk -> animals waiting there
        self._seen: dict = {}      # chunk -> time it was last active
        self._carcasses: list = []
        self._time: float = 0.0
        self._breed_timer: float = 0.0
        self._next_id: int = 0
        self._deaths: dict = {"hunger": 0, "old age": 0}  # for the debug menu
        self._sprites: AnimalSprites = AnimalSprites()
        self._changed: dict = {}   # cache of small and dead images

    def describe(self) -> str:
        return (f"Animals: {len(self._entities)}, starved {self._deaths['hunger']}, " f"old age {self._deaths['old age']}")

    def get_all(self) -> list[Animal]:
        return list(self._entities.values())

    # ---------- Creating animals ----------

    def _create(self, species: Species, x: float, y: float, home: tuple, age: float) -> Animal:
        # Makes an animal without adding it to the loaded world
        animal = Animal(self._next_id, x, y, species, home, age=age)
        self._next_id += 1
        return animal

    def _can_live(self, species: Species, x: int, y: int, world: World) -> bool:
        # Right ground and height, and not inside a tree or rock
        if world.get_tile_name(x, y) not in species.grounds:
            return False
        if not species.min_level <= world.get_height(x, y) <= species.max_level:
            return False
        if species.moves == "water":
            return True
        # Ferns, tufts and flowers don't block: only solid things do
        center = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
        return not world.collides(center, 8)

    def _spawn(self, chunk: tuple, world: World) -> None:
        # Seeded by chunk, so a place always gets the same kind of group
        rng = random.Random(f"{self._seed} {chunk}")
        if rng.random() > self._group_chance:
            return
        for _ in range(4):  # a few tries, for chunks that are part water
            cx = chunk[0] * CHUNK_SIZE + rng.randrange(3, CHUNK_SIZE - 3)
            cy = chunk[1] * CHUNK_SIZE + rng.randrange(3, CHUNK_SIZE - 3)
            choices = [s for s in self._species_list if self._can_live(s, cx, cy, world)]
            if not choices:
                continue
            species = rng.choices(choices, weights=[s.weight for s in choices])[0]
            for _ in range(rng.randint(*species.herd)):
                x, y = cx + rng.randint(-3, 3), cy + rng.randint(-3, 3)
                if self._can_live(species, x, y, world):
                    # A mix of adult ages, so they don't all die together
                    age = random.uniform(GROW_UP, lifespan_of(species.name) * 0.6)
                    self.add_entity(self._create(species, (x + 0.5) * BLOCK_SIZE, (y + 0.5) * BLOCK_SIZE, chunk, age))
            return

    # ---------- Loading and unloading ----------

    def _catch_up(self, waiting: list, elapsed: float, season: float) -> list:
        # Ages a stored group and adds the babies born while you were away
        if elapsed <= 0:
            return waiting
        for animal in waiting:
            animal.catch_up(elapsed)
        alive = [a for a in waiting if a.death_cause() != "old age"]
        self._deaths["old age"] += len(waiting) - len(alive)

        births = int(elapsed // BREED_WAIT)
        for species in {a.get_species() for a in alive}:
            herd = [a for a in alive if a.get_species() is species]
            adults = [a for a in herd if not a.is_young()]
            if births == 0 or len(adults) < 2:
                continue
            if self._local_season(adults[0].get_position(), season) >= 0.5:
                continue  # babies only in spring and summer
            room = species.herd[1] - len(herd)
            for _ in range(max(0, min(room, births * (len(adults) // 2)))):
                pos = random.choice(adults).get_position()
                age = random.uniform(0, min(elapsed, GROW_UP))
                alive.append(self._create(species, pos.x, pos.y, chunk_of(pos), age))
        return alive

    def _stream(self, world: World, season: float) -> None:
        loaded = world.loaded_chunks()

        for chunk in self._active - loaded:  # remember when you left
            self._seen[chunk] = self._time

        # Put animals in unloaded land away, to bring back later
        for animal in list(self._entities.values()):
            chunk = chunk_of(animal.get_position())
            if chunk not in loaded:
                self._saved.setdefault(chunk, []).append(animal)
                self._seen[chunk] = self._time
                self.remove_entity(animal)

        self._active &= loaded
        for chunk in loaded - self._active:
            # Wait for all neighbors, so spawning never generates a chunk
            x, y = chunk[0] * CHUNK_SIZE, chunk[1] * CHUNK_SIZE
            if not all(world.is_loaded(x + dx, y + dy) for dx in (-1, CHUNK_SIZE) for dy in (-1, CHUNK_SIZE)):
                continue
            self._active.add(chunk)
            if chunk in self._saved:   # the same animals, but older
                elapsed = self._time - self._seen.get(chunk, self._time)
                for animal in self._catch_up(self._saved.pop(chunk), elapsed, season):
                    self.add_entity(animal)
            elif chunk not in self._seen or self._time - self._seen[chunk] > REPOPULATE:
                self._spawn(chunk, world)
            self._seen[chunk] = self._time

    # ---------- Life and death ----------

    def _kill(self, animal: Animal) -> None:
        self._carcasses.append(Carcass(animal.get_species(), animal.get_variant(), animal.get_position()))
        animal.die()
        self.remove_entity(animal)

    def _hunt(self, grid: SpatialGrid) -> None:
        for hunter in list(self._entities.values()):
            species = hunter.get_species()
            if not (hunter.is_alive() and species.hunts and hunter.is_hungry()):
                continue
            for prey in grid.near(hunter.get_position(), CATCH_DISTANCE):
                if not prey.is_alive() or prey.get_species().name not in species.hunts:
                    continue
                if prey.is_flying() and not hunter.is_flying():
                    continue  # out of reach
                if offset_to(hunter.get_position(), prey.get_position()).length() < CATCH_DISTANCE:
                    self._kill(prey)
                    hunter.feed()
                    break

    def _local_season(self, position: pygame.Vector2, season: float) -> float:
        # The lower half of the map has the opposite season
        if position.y > WORLD_HEIGHT * BLOCK_SIZE / 2:
            return (season + 0.5) % 1
        return season

    def _breed(self, season: float, grid: SpatialGrid) -> None:
        # Two fed adults of one kind, close together, have a baby
        for first in list(self._entities.values()):
            species = first.get_species()
            position = first.get_position()
            if not first.can_breed() or self._local_season(position, season) >= 0.5:
                continue
            for second in grid.near(position, BREED_DISTANCE):
                if (second is first or not second.is_alive() or not second.can_breed()
                        or second.get_species() is not species):
                    continue
                if offset_to(position, second.get_position()).length() > BREED_DISTANCE:
                    continue
                # Stop when the local group is already full size
                nearby = sum(1 for a in grid.near(position, CHUNK_PIXELS)
                             if a.is_alive() and a.get_species() is species
                             and offset_to(position, a.get_position()).length() < CHUNK_PIXELS)
                if nearby >= species.herd[1]:
                    continue
                baby = self._create(species, position.x, position.y, chunk_of(position), 0.0)
                self.add_entity(baby)
                grid.insert(position, baby)  # so it counts toward the limit
                first.bred()
                second.bred()
                break

    def get_carcasses(self) -> list:
        return self._carcasses

    def take_carcass(self, carcass: Carcass) -> list:
        # Removes the remains and returns [(resource, amount)]
        if carcass not in self._carcasses:
            return []
        self._carcasses.remove(carcass)
        return loot(carcass.get_species())

    def update(self, dt: float, player_pos: pygame.Vector2, world: World, fires: list, weather: WeatherSystem, season: float, night: bool) -> None:
        self._time += dt
        self._stream(world, season)

        # Everything an animal might notice, as (name, position)
        burning: set = set()
        for fire in fires:
            burning.update(fire.get_burning())
        things = [("Fire", pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE) for x, y in list(burning)[::8]]
        things += [("Tornado", pygame.Vector2(s.get_position()) * BLOCK_SIZE) for s in weather.get_storms() if s.get_kind() == "tornado"]
        things += [(a.get_species().name, a.get_position()) for a in self._entities.values()]
        things.append(("Player", player_pos))

        sights = new_grid()
        for name, position in things:
            sights.insert(position, (name, position))

        for animal in list(self._entities.values()):
            # Winter (around 0.75) makes animals hungrier
            winter = 0.625 < self._local_season(animal.get_position(), season) < 0.875
            animal.set_resting(is_resting(animal.get_species().name, night))
            animal.live(dt, world, 1.5 if winter else 1.0)
            cause = animal.death_cause()
            if cause:
                self._deaths[cause] += 1
                self._kill(animal)
                continue
            pos = animal.get_position()
            animal.think(dt, lambda: sights.near(pos, NOTICE_DISTANCE))
            animal.move(dt, world)
            pos = animal.get_position()
            animal.push(weather.get_pull(pos.x / BLOCK_SIZE, pos.y / BLOCK_SIZE), dt, world)
            pos = animal.get_position()
            tile = (int(pos.x // BLOCK_SIZE), int(pos.y // BLOCK_SIZE))
            if tile in burning and not animal.is_flying():
                self._kill(animal)

        # Built after moving, for hunting and breeding
        bodies = new_grid()
        for animal in self._entities.values():
            bodies.insert(animal.get_position(), animal)
        self._hunt(bodies)
        self._breed_timer -= dt
        if self._breed_timer <= 0:  # no need to check every frame
            self._breed_timer = 1.0
            self._breed(season, bodies)

        for carcass in self._carcasses:
            carcass.update(dt)
        self._carcasses = [c for c in self._carcasses if not c.is_gone()]

    # ---------- Drawing ----------

    def _altered(self, image: pygame.Surface, dead: bool) -> pygame.Surface:
        # The baby or remains version of a picture, made once and remembered
        key = (image, dead)
        if key not in self._changed:
            self._changed[key] = make_remains(image) if dead else pygame.transform.scale_by(image, YOUNG_SIZE)
        return self._changed[key]

    def get_drawables(self, screen: pygame.Surface, camera: Camera) -> list:
        # (draw order, image, screen rect), the same shape tall plants use
        view = screen.get_rect()
        center = camera.get_offset() + pygame.Vector2(view.center)
        found: list = []

        def add(image: pygame.Surface, position: pygame.Vector2, flying: bool) -> None:
            place = pygame.Vector2(view.center) + offset_to(center, position)
            rect = image.get_rect(midbottom=(math.floor(place.x), math.floor(place.y) + 8))
            order = rect.bottom
            if flying:
                rect.y -= FLY_HEIGHT
                order += 1000  # in front of trees
            if rect.colliderect(view):
                found.append((order, image, rect))

        for carcass in self._carcasses:
            species = carcass.get_species()
            action = "swim" if species.moves == "water" else "idle"
            image = self._sprites.get(species.name, carcass.get_variant(), action, False)[0]
            add(self._altered(image, True), carcass.get_position(), False)

        for animal in self._entities.values():
            name, variant, action, left, clock = animal.get_look()
            frames = self._sprites.get(name, variant, action, left)
            image = frames[int(clock / FRAME_SECONDS[action]) % len(frames)]
            if animal.is_young():
                image = self._altered(image, False)
            add(image, animal.get_position(), animal.is_flying())
        return found

    # ---------- Saving ----------

    def get_state(self) -> dict:
        # Animals on screen and animals waiting in unloaded chunks
        animals = list(self._entities.values())
        for waiting in self._saved.values():
            animals += waiting
        seen = dict(self._seen)
        for chunk in self._active:
            seen[chunk] = self._time  # you're here right now
        return {
            "time": self._time,
            "animals": [animal.get_state() for animal in animals],
            "seen": [[x, y, when] for (x, y), when in seen.items()],
            "carcasses": [carcass.get_state() for carcass in self._carcasses],
        }

    def load_state(self, state: dict) -> None:
        species = {s.name: s for s in self._species_list}
        self._entities.clear()
        self._active.clear()
        self._saved.clear()
        self._time = state["time"]
        self._seen = {(x, y): when for x, y, when in state["seen"]}

        # Everyone starts "unloaded" and appears when their chunk loads
        for saved in state["animals"]:
            if saved["species"] not in species:
                continue
            animal = self._create(species[saved["species"]], saved["x"], saved["y"], tuple(saved["home"]), saved["age"])
            animal.load_state(saved)
            self._saved.setdefault(chunk_of(animal.get_position()), []).append(animal)

        self._carcasses = []
        for saved in state["carcasses"]:
            carcass = Carcass(species[saved["species"]], saved["variant"], pygame.Vector2(saved["x"], saved["y"]))
            carcass.set_age(saved["age"])
            self._carcasses.append(carcass)