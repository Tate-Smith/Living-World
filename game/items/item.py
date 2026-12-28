# What an item IS. How many you have belongs to the inventory.

from dataclasses import dataclass
from enum import Enum

class ItemCategory(Enum):
    RAW_MATERIAL = "Raw material"
    WOOD_PLANT = "Wood and plants"
    STONE_MINERAL = "Stone and minerals"
    FOOD = "Food"
    TOOL = "Tool"
    EQUIPMENT = "Equipment"
    CRAFTING = "Crafting material"
    MISC = "Miscellaneous"

@dataclass(frozen=True)  # frozen = can't be changed by accident while playing
class Item:
    item_id: str       # used in code and save files, so never rename it
    name: str          # shown to the player
    description: str
    category: ItemCategory
    max_stack: int = 99