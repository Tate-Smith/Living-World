# Living-World — Development Roadmap

This roadmap describes the intended direction of Living-World and the current state of development. A checked item means a foundational version exists; it does not mean the system is finished or fully realistic. Unchecked items are future work.

The roadmap is a guide, not a rigid implementation order. New work should build on the existing architecture and preserve world generation, chunk loading, simulation performance, and save/load behavior.

## Phase 1: Core Foundation

- [x] Basic Pygame project setup and game loop
- [x] Chunk-based world structure and world/map infrastructure
- [x] Seeded procedural world generation
- [x] Terrain, elevation, and biome infrastructure
- [x] Foundational entity architecture
- [x] Foundational environmental systems
- [x] Rendering and asset management
- [x] Player movement and core game interface

## Phase 2: Environment Simulation

- [x] Elevation and height-map systems
- [x] Biome generation and climate/temperature systems
- [x] Rainfall and precipitation
- [x] River and lake generation
- [x] Weather, storms, and environmental events
- [x] Snow, ice, wetness, and flooding behavior
- [x] Day/night cycle and seasonal changes
- [ ] More complete water simulation and water physics
- [ ] Volcanic systems and eruptions
- [ ] More detailed geological processes and events

## Phase 3: Wildlife and Ecosystems

- [x] Initial wildlife roster and species definitions
- [x] Wildlife spawning and chunk-based streaming
- [x] Creature movement and basic behaviors
- [x] Habitat preferences and environmental suitability
- [x] Basic feeding and survival behaviors
- [x] Predator and prey interactions
- [x] Reproduction and population changes
- [x] Aging, death, and carcass interactions
- [x] Saving and loading animal state
- [ ] More sophisticated animal behavior, needs, and decision-making
- [ ] More realistic migration, territory, social groups, and daily routines
- [ ] Deeper food webs and ecosystem relationships
- [ ] More complete simulation of wildlife in unloaded regions
- [ ] Population balancing and long-term ecological stability

## Phase 4: Player and Environmental Interactions

- [x] Resource harvesting and scavenging
- [x] Inventory and dropped-item systems
- [x] Basic interaction with plants and vegetation
- [x] Vegetation regrowth and regeneration
- [x] Persistent saving of supported world changes
- [ ] More complete terrain modification and destruction
- [ ] Tree cutting and wood harvesting
- [ ] Expanded plant, mineral, and natural resource interactions
- [ ] Crafting, tools, and equipment progression
- [ ] Environmental changes caused by sustained player activity

## Phase 5: Natural and Human-Made Structures

- [ ] Natural structures and points of interest
- [ ] Small settlements and camps
- [ ] Towns and larger settlements
- [ ] Buildings and interiors
- [ ] Roads, paths, and infrastructure
- [ ] Procedurally generated settlement placement and layout
- [ ] Structures that can be used, changed, damaged, and maintained

## Phase 6: NPCs and Civilization Simulation

- [ ] Foundational intelligent NPC architecture
- [ ] Individual NPC needs, goals, routines, and personal histories
- [ ] NPC relationships, social groups, and roles
- [ ] NPC interactions with wildlife and the environment
- [ ] NPC resource gathering, crafting, building, and trade
- [ ] Settlements with populations, economies, and shared resources
- [ ] Civilization development independent of the player
- [ ] Culture, politics, conflict, cooperation, and diplomacy
- [ ] Persistent simulation of NPCs and settlements
- [ ] Realistic interactions that allow the player to participate as an individual

The goal is for NPCs and civilizations to have their own lives and histories. The player should be part of the world rather than a manager who controls the entire civilization.

## Phase 7: Advanced World Simulation

- [x] Foundational climate and weather behavior
- [x] Basic environmental events and environmental effects
- [ ] Complex ecosystems and interconnected food webs
- [ ] Long-term environmental and ecological changes
- [ ] More detailed geological events
- [ ] Volcanic activity and eruptions
- [ ] Advanced water physics and hydrological behavior
- [ ] More complex interactions between wildlife, NPCs, settlements, and the environment
- [ ] World events that develop and unfold without player involvement

## Phase 8: Fantasy, Hostile, and Horror Content

- [ ] Fantasy creatures
- [ ] Hostile and dangerous creatures
- [ ] Rare and unusual entities
- [ ] Horror-themed entities and encounters
- [ ] Unusual environmental phenomena and special events
- [ ] Integration of fictional entities into the world's ecology and simulation

## Phase 9: Persistence, Performance, and Long-Term Expansion

- [x] Foundational world saving and loading
- [x] Saving and loading supported player, environment, wildlife, and world-change state
- [ ] More robust persistence for the full world and civilization simulation
- [ ] Advanced simulation and chunk-loading optimization
- [ ] Efficient long-term simulation of distant regions
- [ ] Expanded world interactions and content
- [ ] More detailed simulation tools and debugging systems
- [ ] Research and experimentation with machine-learning-powered entities
- [ ] Machine-learning systems that meaningfully improve entity behavior without making the simulation unreliable or unnecessarily expensive

## Development Priorities

The long-term vision is ambitious, so development should proceed in layers:

1. Strengthen and test the existing environment, wildlife, interaction, and persistence systems.
2. Improve the simulation of wildlife and ecosystems, including what happens in unloaded regions.
3. Expand player interactions with the environment and make environmental changes more meaningful.
4. Build the foundations for NPCs, settlements, and independent civilization development.
5. Connect these systems so wildlife, NPCs, settlements, and the environment influence one another.
6. Add advanced water and geological simulation, fantasy content, and experimental machine-learning features as the core world becomes stable.

Keep the distinction between implemented functionality and future goals clear. Update this roadmap when meaningful development progress occurs.
