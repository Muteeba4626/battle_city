"""Greedy Best-First step selection (no full path)."""
from __future__ import annotations

from typing import Iterable, Tuple

from battle_city.constants import Direction, TileType
from battle_city.core.grid import Grid

GridPos = Tuple[int, int]


def greedy_next_direction(
    grid: Grid,
    start: GridPos,
    goal: GridPos,
    blocked_tiles: Iterable[TileType],
) -> Direction | None:
    """Pick the neighbor with the lowest Manhattan heuristic."""
    blocked = set(blocked_tiles)
    best_dir: Direction | None = None
    best_score = 10_000

    for direction in _directions():
        nx, ny = start[0] + direction[0], start[1] + direction[1]
        next_pos = (nx, ny)
        if not grid.in_bounds(next_pos):
            continue
        if grid.get_tile(next_pos) in blocked:
            continue
        score = _manhattan(next_pos, goal)
        if score < best_score:
            best_score = score
            best_dir = direction

    return best_dir


def _directions() -> list[Direction]:
    return [(0, -1), (1, 0), (0, 1), (-1, 0)]


def _manhattan(a: GridPos, b: GridPos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
