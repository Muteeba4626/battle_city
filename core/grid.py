"""Grid data model for a 26x26 tile world."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, List, Tuple

from battle_city.constants import TileType

GridPos = Tuple[int, int]


@dataclass
class Grid:
    width: int
    height: int
    tiles: List[List[TileType]] = field(init=False)
    change_id: int = 0

    def __post_init__(self) -> None:
        self.tiles = [[TileType.EMPTY for _ in range(self.width)] for _ in range(self.height)]

    def load_layout(self, layout: List[List[int]]) -> None:
        """Load a tile layout from a list of int values."""
        if len(layout) != self.height:
            raise ValueError("Layout height does not match grid height.")
        if any(len(row) != self.width for row in layout):
            raise ValueError("Layout width does not match grid width.")

        for y, row in enumerate(layout):
            for x, value in enumerate(row):
                self.tiles[y][x] = TileType(int(value))

    def in_bounds(self, pos: GridPos) -> bool:
        x, y = pos
        return 0 <= x < self.width and 0 <= y < self.height

    def get_tile(self, pos: GridPos) -> TileType:
        x, y = pos
        return self.tiles[y][x]

    def set_tile(self, pos: GridPos, tile: TileType) -> None:
        x, y = pos
        if self.tiles[y][x] != tile:
            self.tiles[y][x] = tile
            self.change_id += 1

    def iter_tiles(self) -> Iterable[Tuple[GridPos, TileType]]:
        for y in range(self.height):
            for x in range(self.width):
                yield (x, y), self.tiles[y][x]
