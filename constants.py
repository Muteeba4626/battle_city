"""Shared constants and enums used across the project."""
from __future__ import annotations

from enum import IntEnum
from typing import Dict, Set, Tuple


class TileType(IntEnum):
    EMPTY = 0
    BRICK = 1
    STEEL = 2
    WATER = 3
    FOREST = 4
    EAGLE = 5


TILE_NAMES: Dict[TileType, str] = {
    TileType.EMPTY: "Empty",
    TileType.BRICK: "Brick",
    TileType.STEEL: "Steel",
    TileType.WATER: "Water",
    TileType.FOREST: "Forest",
    TileType.EAGLE: "Eagle",
}


Direction = Tuple[int, int]
UP: Direction = (0, -1)
DOWN: Direction = (0, 1)
LEFT: Direction = (-1, 0)
RIGHT: Direction = (1, 0)

DIRECTIONS: Dict[str, Direction] = {
    "UP": UP,
    "DOWN": DOWN,
    "LEFT": LEFT,
    "RIGHT": RIGHT,
}

PASSABLE_TILES: Set[TileType] = {TileType.EMPTY, TileType.FOREST}
BULLET_BLOCKING_TILES: Set[TileType] = {
    TileType.BRICK,
    TileType.STEEL,
    TileType.WATER,
    TileType.EAGLE,
}
