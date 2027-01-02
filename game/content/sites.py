# Every kind of point of interest. To add one, add a SiteType line (plus a
# landmark plant and art if you want something to see).

from dataclasses import dataclass
from game.content.plants import STANDING_STONES, ANCIENT_TREE, BONE_FIELD, CRYSTAL_SPIRE, CRYSTAL_CLUSTER
from game.world.layers import SURFACE, UNDERWATER, CAVES

@dataclass(frozen=True)
class SiteType:
    key: str                     # saved, so never rename it
    name: str
    description: str             # shown when you examine it
    color: tuple[int, int, int]  # minimap marker
    finder: str                  # "ground", "ore", "sea", "cave", "volcano" or "mouth"
    layer: str = SURFACE
    cell: int = 384              # tiles, at most one per square this big
    chance: float = 1.0
    grounds: tuple[str, ...] = ()  # allowed ground, empty = any dry land
    minimum: float = 0.0         # meters: elevation on land, depth elsewhere
    highest: bool = False        # pick the highest (or deepest) spot, not the middle one
    landmark: int | None = None  # plant id placed there

SITES: tuple[SiteType, ...] = (
    SiteType("summit", "Summit", "The land falls away on every side.", (255, 255, 255), "ground",
             cell=512, minimum=1400, highest=True),
    SiteType("crater", "Volcanic crater", "Heat shimmers above the old rim.", (255, 90, 40), "volcano"),
    SiteType("cavern", "Great cavern", "Cold air pours out of the dark.", (170, 120, 255), "mouth"),
    SiteType("outcrop", "Ore outcrop", "Bright veins run through the rock.", (255, 210, 60), "ore", chance=0.6),
    SiteType("stones", "Standing stones", "Weathered stones, upright in a rough ring.", (200, 200, 210), "ground",
             chance=0.4, grounds=("grass", "highland", "tundra", "savanna"), landmark=STANDING_STONES),
    SiteType("tree", "Ancient tree", "Its trunk is wider than you are tall.", (90, 220, 90), "ground",
             chance=0.4, grounds=("forest floor", "rainforest floor", "taiga"), landmark=ANCIENT_TREE),
    SiteType("bones", "Bone field", "Something very large died here long ago.", (235, 225, 190), "ground",
             chance=0.5, grounds=("desert", "savanna"), landmark=BONE_FIELD),
    SiteType("spire", "Crystal spire", "It hums faintly when the wind catches it.", (120, 220, 255), "ground",
             cell=448, chance=0.5, grounds=("rock", "snow", "volcanic rock"), landmark=CRYSTAL_SPIRE),
    SiteType("grotto", "Crystal grotto", "Crystals throw back what little light there is.", (210, 130, 255), "cave",
             layer=CAVES, cell=192, chance=0.4, minimum=180, landmark=CRYSTAL_CLUSTER),
    SiteType("trench", "Deep trench", "The floor drops further than your light reaches.", (60, 140, 255), "sea",
             layer=UNDERWATER, cell=512, minimum=1500, highest=True),
)
SITE_TYPES: dict[str, SiteType] = {site.key: site for site in SITES}