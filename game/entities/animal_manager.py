# Spawns, updates, removes and draws all the animals, and decides who lives

import math
import random
import pygame
from game.core.settings import BLOCK_SIZE, CHUNK_SIZE, WORLD_HEIGHT
from game.core.camera import Camera
from game.entities.animal import Animal, offset_to
from game.entities.entity_manager import EntityManager
from game.entities.species import SPECIES, Species
from game.entities.survival import Carcass, loot, CATCH_DISTANCE, BREED_DISTANCE, REPOPULATE
from game.render.animal_sprites import AnimalSprites
from game.world.world import World
from game.render.remains import make_remains
from game.world.weather_system import WeatherSystem
from game.entities.survival import Carcass, loot, CATCH_DISTANCE, BREED_DISTANCE, REPOPULATE, is_resting


FRAME_SECONDS = {"idle": 1.0, "walk": 0.18, "run": 0.09, "swim": 0.2, "fast swim": 0.1, "fly": 0.12}  # time per frame
GROUP_CHANCE = 0.2  # chance that a chunk gets a group. Raise it to test.
FLY_HEIGHT = 28     # how far above its shadow a flying animal is drawn
YOUNG_SIZE = 0.65   # babies are drawn smaller
CHUNK_PIXELS = BLOCK_SIZE * CHUNK_SIZE

def chunk_of(position: pygame.Vector2):
    return int(position.x) // CHUNK_PIXELS, int(position.y) // CHUNK_PIXELS

class AnimalManager(EntityManager):
    def __init__(self, seed: int):
        super().__init__()  # gives us self._entities: id -> animal
        self._seed = seed
        self._active: set = set()  # loaded chunks already filled
        self._saved: dict = {}     # unloaded chunk -> animals waiting there
        self._seen: dict = {}      # chunk -> time it was last active
        self._carcasses: list = []
        self._time = 0.0
        self._breed_timer = 0.0
        self._next_id = 0
        self._sprites = AnimalSprites()
        self._changed: dict = {}   # cache of small and dead images

    # ---------- Creating animals ----------

    def _create(self, species: Species, x: float, y: float, home: tuple, **extra):
        self.add_entity(Animal(self._next_id, x, y, species, home, **extra))
        self._next_id += 1

    def _can_live(self, species: Species, x: int, y: int, world: World):
        # Right ground, right height, and not inside a plant
        if world.get_tile_name(x, y) not in species.grounds:
            return False
        if not species.min_level <= world.get_height(x, y) <= species.max_level:
            return False
        return world.get_plant_name(x, y) is None or species.moves == "water"

    def _spawn(self, chunk: tuple, world: World):
        # Seeded by chunk, so a place always gets the same kind of group
        rng = random.Random(f"{self._seed} {chunk}")
        if rng.random() > GROUP_CHANCE:
            return
        for _ in range(4):  # a few tries, for chunks that are part water
            cx = chunk[0] * CHUNK_SIZE + rng.randrange(3, CHUNK_SIZE - 3)
            cy = chunk[1] * CHUNK_SIZE + rng.randrange(3, CHUNK_SIZE - 3)
            choices = [s for s in SPECIES if self._can_live(s, cx, cy, world)]
            if not choices:
                continue
            species = rng.choices(choices, weights=[s.weight for s in choices])[0]
            for _ in range(rng.randint(*species.herd)):
                x, y = cx + rng.randint(-3, 3), cy + rng.randint(-3, 3)
                if self._can_live(species, x, y, world):
                    self._create(species, (x + 0.5) * BLOCK_SIZE, (y + 0.5) * BLOCK_SIZE, chunk)
            return

    # ---------- Loading and unloading ----------

    def _stream(self, world: World):
        loaded = world.loaded_chunks()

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
            if chunk in self._saved:   # the same animals as before
                for animal in self._saved.pop(chunk):
                    self.add_entity(animal)
            elif chunk not in self._seen or self._time - self._seen[chunk] > REPOPULATE:
                self._spawn(chunk, world)
            self._seen[chunk] = self._time

    # ---------- Life and death ----------

    def _kill(self, animal: Animal):
        self._carcasses.append(Carcass(animal.get_species(), animal.get_variant(), animal.get_position()))
        animal.die()
        self.remove_entity(animal)

    def _hunt(self):
        animals = list(self._entities.values())
        for hunter in animals:
            species = hunter.get_species()
            if not (hunter.is_alive() and species.hunts and hunter.is_hungry()):
                continue
            for prey in animals:
                if not prey.is_alive() or prey.get_species().name not in species.hunts:
                    continue
                if prey.is_flying() and not hunter.is_flying():
                    continue  # out of reach
                if offset_to(hunter.get_position(), prey.get_position()).length() < CATCH_DISTANCE:
                    self._kill(prey)
                    hunter.feed()
                    break

    def _local_season(self, position: pygame.Vector2, season: float):
        # The lower half of the map has the opposite season
        if position.y > WORLD_HEIGHT * BLOCK_SIZE / 2:
            return (season + 0.5) % 1
        return season

    def _breed(self, season: float):
        # Two fed adults of one kind, close together, have a baby
        ready = [a for a in self._entities.values()  # spring and summer only
                 if a.can_breed() and self._local_season(a.get_position(), season) < 0.5]
        for i, first in enumerate(ready):
            species = first.get_species()
            for second in ready[i + 1:]:
                if (not first.can_breed() or not second.can_breed() or second.get_species() is not species):
                    continue
                if offset_to(first.get_position(), second.get_position()).length() > BREED_DISTANCE:
                    continue
                # Stop when the local group is already full size
                nearby = sum(1 for a in self._entities.values() if a.get_species() is species and offset_to(first.get_position(), a.get_position()).length() < CHUNK_PIXELS)
                if nearby >= species.herd[1]:
                    continue
                pos = first.get_position()
                self._create(species, pos.x, pos.y, chunk_of(pos), age=0.0)
                first.bred()
                second.bred()

    def scavenge(self, pos: pygame.Vector2):
        # Takes the first remains in reach. Returns [(resource, amount)] or None.
        for carcass in self._carcasses:
            if offset_to(pos, carcass.get_position()).length() < 48:
                self._carcasses.remove(carcass)
                return loot(carcass.get_species())
        return None

    def update(self, dt: float, player_pos: pygame.Vector2, world: World, fires: list, weather: WeatherSystem, season: float, night: bool):
        self._stream(world)

        # Things that frighten everyone
        burning = set()
        for fire in fires:
            burning.update(fire.get_burning())
        others = [("Fire", pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE) for x, y in list(burning)[::8]]  # every 8th flame is enough
        others += [("Tornado", pygame.Vector2(s.get_position()) * BLOCK_SIZE) for s in weather.get_storms() if s.get_kind() == "tornado"]

        others += [(a.get_species().name, a.get_position()) for a in self._entities.values()]
        others.append(("Player", player_pos))

        for animal in list(self._entities.values()):
            # Winter (around 0.75) makes animals hungrier
            winter = 0.625 < self._local_season(animal.get_position(), season) < 0.875
            animal.set_resting(is_resting(animal.get_species().name, night))
            animal.live(dt, world, 1.5 if winter else 1.0)
            animal.think(dt, others)
            animal.move(dt, world)
            pos = animal.get_position()
            animal.push(weather.get_pull(pos.x / BLOCK_SIZE, pos.y / BLOCK_SIZE), dt, world)
            pos = animal.get_position()
            tile = (int(pos.x // BLOCK_SIZE), int(pos.y // BLOCK_SIZE))
            if tile in burning and not animal.is_flying():
                self._kill(animal)

        self._hunt()
        self._breed_timer -= dt
        if self._breed_timer <= 0:  # no need to check every frame
            self._breed_timer = 1.0
            self._breed(season)

        for carcass in self._carcasses:
            carcass.update(dt)
        self._carcasses = [c for c in self._carcasses if not c.is_gone()]

    # animal_manager.py, inside AnimalManager
    def stage_hunt(self, player_pos: pygame.Vector2, world: World):
        # Testing: two hungry wolves and three deer, just to your right
        px, py = int(player_pos.x // BLOCK_SIZE), int(player_pos.y // BLOCK_SIZE)
        species = {s.name: s for s in SPECIES}
        for name, dx, dy in (("Deer", 8, -2), ("Deer", 9, 0), ("Deer", 8, 2),
                             ("Wolf", 14, -1), ("Wolf", 14, 1)):
            x, y = px + dx, py + dy
            if not world.is_loaded(x, y) or world.get_tile_name(x, y) in ("water", "deep water", "lake", "river"):
                continue
            pos = pygame.Vector2(x + 0.5, y + 0.5) * BLOCK_SIZE
            self._create(species[name], pos.x, pos.y, chunk_of(pos))
            if name == "Wolf":
                list(self._entities.values())[-1].starve()  # the one just added

    # ---------- Drawing ----------

    def _altered(self, image: pygame.Surface, dead: bool):
        # The baby or remains version of a picture, made once and remembered
        key = (image, dead)
        if key not in self._changed:
            self._changed[key] = make_remains(image) if dead else pygame.transform.scale_by(image, YOUNG_SIZE)
        return self._changed[key]

    def get_drawables(self, screen: pygame.Surface, camera: Camera):
        # (draw order, image, screen rect), the same shape tall plants use
        view = screen.get_rect()
        center = camera.get_offset() + pygame.Vector2(view.center)
        found = []

        def add(image: pygame.Surface, position: pygame.Vector2, flying: bool):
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
            add(self._altered(image, True), carcass.get_position(), False)   # carcass loop

        for animal in self._entities.values():
            name, variant, action, left, clock = animal.get_look()
            frames = self._sprites.get(name, variant, action, left)
            image = frames[int(clock / FRAME_SECONDS[action]) % len(frames)]
            if animal.is_young():
                image = self._altered(image, False)
            add(image, animal.get_position(), animal.is_flying())
        return found

    def get_state(self):
        # Animals on screen and animals waiting in unloaded chunks
        animals = list(self._entities.values())
        for waiting in self._saved.values():
            animals += waiting
        return {
            "time": self._time,
            "animals": [animal.get_state() for animal in animals],
            "seen": [[x, y, when] for (x, y), when in self._seen.items()],
            "carcasses": [carcass.get_state() for carcass in self._carcasses],
        }

    def load_state(self, state: dict):
        species = {s.name: s for s in SPECIES}
        self._entities.clear()
        self._active.clear()
        self._saved.clear()
        self._time = state["time"]
        self._seen = {(x, y): when for x, y, when in state["seen"]}

        # Everyone starts "unloaded" and appears when their chunk loads
        for saved in state["animals"]:
            if saved["species"] not in species:
                continue
            animal = Animal(self._next_id, saved["x"], saved["y"], species[saved["species"]],
                            tuple(saved["home"]), age=saved["age"])
            animal.load_state(saved)
            self._next_id += 1
            self._saved.setdefault(chunk_of(animal.get_position()), []).append(animal)

        self._carcasses = []
        for saved in state["carcasses"]:
            carcass = Carcass(species[saved["species"]], saved["variant"],
                              pygame.Vector2(saved["x"], saved["y"]))
            carcass.set_age(saved["age"])
            self._carcasses.append(carcass)