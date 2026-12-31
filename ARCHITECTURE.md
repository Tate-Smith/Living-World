# Living-World — Architecture

A practical map of the current code, for targeted development. It is not a specification of planned systems.

## Runtime

- Python with Pygame and NumPy.
- Entry point: `python -m game.main`.
- `main.py` opens the window, then alternates between the title screen and a `Game` for the chosen world.
- `core/game.py` connects the systems for one world and runs its loop.

## Repository layout

```text
game/
  main.py                Title screen and world loop
  config/                Tunable values: game.py, world.py (saved per world),
                         simulation.py, validate.py
  content/               Definitions: terrain, plants, biomes, species, animal_traits,
                         items, recipes, tools, resources, storms, check.py
tools/                   fingerprint.py, dump_values.py
  core/
    game.py              One world's main loop and system wiring
    display.py           Window and fullscreen
    camera.py            Camera position and screen offset
    settings.py          Display, timing, and world constants
    game_settings.py     Player settings and new-world fields
    survival_settings.py Survival, damage, and predator tuning
  world/
    world.py             Public interface to the world
    map.py, chunk.py     Loaded chunks, edits, damage, regrowth
    placed.py            Placed campfires and chests
    world_generator.py   Combines the generation layers
    elevation.py, climate.py, rainfall.py, hydrology.py, rivers.py
    soil.py, biome.py, plants.py, geology.py, minerals.py
    terrain.py, noise.py, continents.py, cache.py
    resources.py         Harvest rules and drops
    growth.py            Regional vegetation recovery
    overview.py          Minimap image data
    water.py             Water kind and depth
  entities/
    animal.py            One animal: needs, decisions, movement
    animal_manager.py    Spawning, streaming, hunting, breeding, drawing
    species.py, survival.py, spatial_grid.py
    entity.py, entity_manager.py
    behavior.py, interactions.py   Unused placeholders
  player/
    player.py, player_controller.py
    interaction.py       Target selection
    harvesting.py        Harvesting and scavenging
    digging.py           Shovel digging and dug patches
    furniture.py         Placing, opening, breaking campfires and chests
    vitals.py            Health, hunger, stamina
  items/
    item.py, registry.py Item definitions
    tools.py             Tool power and durability
    recipes.py           Crafting recipes
    inventory.py         Stacks, slots, crafting transaction
    dropped.py           Items on the ground
  systems/
    weather_system.py, storms.py, wildfire.py
    environment.py       Snow, wetness, flooding, recovery
    time_system.py       Day/night clock
    hazards.py           Damage to the player
    save_system.py       Reads and writes a save file
    world_library.py     Lists, creates, and deletes worlds
  render/                Map, sprites, minimap, weather, effects, slots,
                         bars, placed objects, death screen, relief
  ui/
    title_screen.py      Menus shown with no world loaded
    menus.py             Menu pages and game states
    inventory_screen.py, crafting_screen.py, chest_screen.py
    interface.py         Unused placeholder

assets/                  animals/, items/, objects/, tiles/
saves/                   Not tracked: worlds/*.json, settings.json
```

## Main system relationships

### World access
`World` is the interface gameplay systems use. It delegates tiles and damage to `Map`, and owns the placed objects so collision includes them. Generation is seeded per world. `Map` generates chunks on demand and keeps changes separately so they survive unloading.

### Interaction
`InteractionSystem` asks each target source (`Scavenger`, `Harvester`, `Digger`, `Furniture`) for targets and picks one. A new interactable implements `targets(position, reach)`.

### Items
`registry.py` defines items, `tools.py` adds tool values, `resources.py` sets harvest drops, and `recipes.py` sets crafting.

### Survival
`Hazards` applies environmental and predator damage, then `Vitals` updates health, hunger, and stamina. `Game` handles death and respawn.

### Saving
`Game` collects each system's `get_state()` and passes it to `SaveSystem`. A new stateful system needs `get_state` and `load_state`, plus an entry in `_save_game` and `_load_game`. Loaders skip missing keys, so older saves still load.

## Extending

- **Tuning:** edit game/config/. New content: edit game/content/.
- **Item or recipe:** add to `registry.py` or `recipes.py`, with an icon in `assets/items/`.
- **Animal:** add to `species.py`, with art in `assets/animals/`.
- **Setting:** add an `Option` to `SETTINGS`.
- **World option:** add to `WORLD_OPTIONS`, then read it in `Game`.

## Important boundaries

- Keep rendering separate from simulation.
- Use `World` for world queries and changes.
- Entity simulation must not force chunks to generate.
- Each system owns its saved state.
