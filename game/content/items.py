# Every item in the game. To add one, add a single entry.

from typing import Iterable
from game.items.item import Item, ItemCategory

WOOD = ItemCategory.WOOD_PLANT
STONE = ItemCategory.STONE_MINERAL
FOOD = ItemCategory.FOOD
RAW = ItemCategory.RAW_MATERIAL
TOOL = ItemCategory.TOOL
CRAFT = ItemCategory.CRAFTING
MISC = ItemCategory.MISC

_ALL_ITEMS: tuple[Item, ...] = (
    Item("wood", "Wood", "Cut from trees.", WOOD),
    Item("fiber", "Plant Fiber", "Tough strands from grass tufts.", WOOD),
    Item("reeds", "Reeds", "Long stems from wet ground.", WOOD),
    Item("flowers", "Flowers", "A handful of wildflowers.", WOOD),
    Item("cactus pulp", "Cactus Pulp", "Moist flesh of a cactus.", WOOD),
    Item("stone", "Stone", "A solid lump of rock.", STONE),
    Item("coal", "Coal", "Black rock that burns.", STONE),
    Item("iron", "Iron Ore", "Heavy, rust-colored ore.", STONE),
    Item("copper", "Copper Ore", "Ore streaked with green.", STONE),
    Item("gold", "Gold Ore", "Rare, glittering ore.", STONE),
    Item("berries", "Berries", "Picked from shrubs.", FOOD, max_stack=20),
    Item("meat", "Raw Meat", "Taken from an animal's remains.", FOOD, max_stack=20),
    Item("hide", "Hide", "An animal's skin.", RAW),
    Item("feathers", "Feathers", "Light and soft.", RAW),
    Item("axe", "Basic Axe", "Fells trees much faster.", TOOL, max_stack=1),
    Item("pickaxe", "Basic Pickaxe", "Breaks boulders and ore.", TOOL, max_stack=1),
    Item("shovel", "Basic Shovel", "Digs sand.", TOOL, max_stack=1),
    Item("sand", "Sand", "Loose, dry grains.", RAW),
    Item("planks", "Wooden Planks", "Sawn wood for building.", CRAFT),
    Item("sticks", "Sticks", "Handy for tool handles.", CRAFT),
    Item("torch", "Torch", "Hold it to see, or right-click to place.", MISC),
    Item("campfire", "Campfire", "Right-click to place. Lights up the night.", MISC),
    Item("chest", "Storage Chest", "Right-click to place.", MISC),
)

ITEMS: dict[str, Item] = {item.item_id: item for item in _ALL_ITEMS}

def get_item(item_id: str) -> Item:
    if item_id not in ITEMS:
        raise KeyError(f"Unknown item '{item_id}'. Add it to game/content/items.py")
    return ITEMS[item_id]

def display_name(item_id: str) -> str:
    # Falls back to the ID, so an old save with a removed item still loads
    item = ITEMS.get(item_id)
    return item.name if item else item_id

def require_items(item_ids: Iterable[str]) -> None:
    # Fails at startup if a drop table has a typo
    missing = sorted(set(item_ids) - set(ITEMS))
    if missing:
        raise ValueError(f"Items missing from the registry: {', '.join(missing)}")