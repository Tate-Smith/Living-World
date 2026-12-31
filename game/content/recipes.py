# Every crafting recipe. To add one, add a line to RECIPES.

from dataclasses import dataclass
from game.items.inventory import Inventory

Choice = tuple[str, int]  # (item ID, amount)

@dataclass(frozen=True)
class Recipe:
    output: str
    amount: int
    # Every group is needed, but any ONE choice inside a group will do
    ingredients: tuple[tuple[Choice, ...], ...]
    station: str | None = None  # for workbenches and furnaces later

def _tool(output: str, stone: int) -> Recipe:
    handle = (("sticks", 4), ("wood", 2))  # sticks are used first
    return Recipe(output, 1, (handle, (("fiber", 2),), (("stone", stone),)))

RECIPES: tuple[Recipe, ...] = (
    Recipe("planks", 4, ((("wood", 1),),)),
    Recipe("sticks", 4, ((("wood", 1),),)),
    _tool("axe", 2),
    _tool("pickaxe", 3),
    _tool("shovel", 1),
    Recipe("torch", 2, ((("sticks", 1),), (("fiber", 2),))),
    Recipe("campfire", 1, ((("wood", 4),), (("stone", 3),), (("coal", 1),))),
    Recipe("chest", 1, ((("planks", 8),),)),
)

def recipe_costs(recipe: Recipe, inventory: Inventory) -> list[Choice] | None:
    # What crafting would use right now, or None if something is missing
    costs: list[Choice] = []
    for group in recipe.ingredients:
        met = next((c for c in group if inventory.count(c[0]) >= c[1]), None)
        if met is None:
            return None
        costs.append(met)
    return costs

def recipe_item_ids() -> list[str]:
    ids = [recipe.output for recipe in RECIPES]
    ids += [item_id for r in RECIPES for group in r.ingredients for item_id, _ in group]
    return ids