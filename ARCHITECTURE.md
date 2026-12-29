# Living-World — Architecture

This document describes the repository's current code structure. It is a practical map for targeted development, not a specification of every planned system.

## Runtime

- Language: Python
- Framework: Pygame
- Entry point: `python -m game.main`
- Main application coordinator: `game/core/game.py`
- Main settings: `game/core/settings.py`

`Game` creates and connects the player, world, camera, weather, environment, animals, inventory, interaction systems, rendering helpers, and save system. Its main loop handles events, updates systems, draws the frame, and saves state.

## Repository layout

```text
game/
  core/
    game.py             Main loop and system wiring
    camera.py           Camera position and screen offset
    settings.py         Display, timing, seed, and world constants
  world/
    world.py            Public interface to the world/map
    map.py              Loaded chunks, terrain edits, plants, damage, regrowth
    chunk.py            Data for one chunk
    world_generator.py  Combines procedural generation layers
    elevation.py        Elevation and terrain classification
    climate.py          Temperature model
    rainfall.py         Rainfall model
    hydrology.py        Coarse water, lakes, and flow data
    rivers.py           River and inland-water logic
    soil.py             Soil properties
    biome.py            Biome definitions and classification
    plants.py           Plant definitions and placement
    geology.py          Geological noise and features
    minerals.py         Mineral placement
    resources.py        Harvestable resource mapping
    overview.py         Whole-world overview/minimap image data
    terrain.py          Terrain types and properties
    noise.py            Procedural noise helpers
    growth.py           Regional vegetation recovery
    cache.py            Cache helpers
  entities/
    entity.py           Base entity
    entity_manager.py   Entity collection management
    animal.py           Individual animal state, needs, decisions, movement
    animal_manager.py   Spawning, streaming, population, hunting, breeding, drawing
    species.py          Species definitions and habitat/behavior parameters
    survival.py         Animal survival, reproduction, lifespan, and carcass rules
    spatial_grid.py     Spatial lookup for nearby entities
    behavior.py         Behavior-related definitions/helpers
    interactions.py     Entity interaction helpers
  systems/
    weather_system.py   Weather and storm simulation
    storms.py           Storm behavior/data
    environment.py      Snow, wetness, flooding, and vegetation recovery updates
    wildfire.py         Wildfire simulation
    time_system.py      Day/night clock
    save_system.py      Save-file loading and writing
  player/
    player.py           Player state and movement
    player_controller.py Player input/controller
    interaction.py      Target selection and interaction
    harvesting.py       Harvesting and scavenging actions
  items/
    item.py             Item definition
    registry.py         Item registry
    inventory.py        Inventory and stack behavior
    dropped.py          Dropped items in the world
  render/
    map_renderer.py     Terrain/chunk rendering
    tileset.py          Terrain tile images and variants
    animal_sprites.py   Animal animation frames
    minimap.py          Minimap
    weather_view.py     Weather and fire visuals
    effects.py          Harvesting effects
    interaction_view.py Interaction prompts
    remains.py          Carcass sprite treatment
    slots.py            Hotbar/slot drawing
  ui/
    inventory_screen.py Inventory interface
    interface.py        UI interface helpers
    menus.py            Menu helpers

assets/
  animals/              Animal sprite sheets/images
  tiles/                Terrain tile art (where present)

saves/
  world.json            Local world save currently tracked in this repository
```

## Main system relationships

### World generation and access

`World` is the public interface used by gameplay systems. It delegates tile/chunk storage and edits to `Map`, while procedural generation is composed by `world_generator.py` from elevation, climate, rainfall, hydrology, soil, biome, plant, and mineral layers.

The world is divided into chunks. `Map` generates chunks when needed and stores loaded chunks separately from persistent edits and damage records. Coordinates wrap at world boundaries. The renderer loads/draws chunks around the camera.

Gameplay systems should generally call methods on `World` rather than reaching into `Map` or chunk internals directly.

### Animals and entities

`Animal` represents an individual animal: species, position, age, hunger, rest, breeding readiness, decisions, and movement.

`AnimalManager` owns the population. It handles chunk-based spawning and streaming, catch-up for unloaded groups, spatial lookup, hunting, breeding, deaths, carcasses, save/load, and drawable generation.

`Species` definitions in `species.py` describe habitat, group size, movement, speed, flight, hunting relationships, sight, and spawn weighting. Survival and life-cycle constants/rules are in `survival.py`.

### Environment and weather

`WeatherSystem` simulates local weather and moving storms. `Environment` uses weather to update snow, ground wetness, flooding, and vegetation recovery. `WildfireSystem` handles fires. The main game loop passes relevant world/weather information between these systems.

### Player interaction and items

The player controller handles movement. Interaction and harvesting systems select and perform actions against the world or animals. Items are registered in `items/registry.py`; inventory and dropped-item systems manage collected resources.

### Saving

`Game` coordinates save/load and asks each stateful system for its state. `SaveSystem` writes the combined state to `saves/world.json`. When changing a system's persistent data, preserve compatibility with older saves where practical by providing defaults for newly added fields.

## Important boundaries

- Keep rendering separate from simulation where the existing architecture already does so.
- Keep species-specific data in species definitions rather than scattering special cases across unrelated files.
- Use `World` as the interface for world queries and changes.
- Keep chunk loading and unloading in the world/map/rendering flow; entity simulation must not accidentally force large numbers of chunks to generate.
- Keep save/load responsibilities in the owning systems and coordinate their state through `Game`.
