"""Beginner-friendly A* pathfinding implementation."""
from __future__ import annotations

import heapq
from typing import Dict, Iterable, List, Optional, Tuple

from battle_city.constants import TileType
from battle_city.core.grid import Grid

GridPos = Tuple[int, int]


def astar_path(
    grid: Grid,
    start: GridPos,
    goal: GridPos,
    cost_map: Dict[TileType, int | None],
) -> List[GridPos]:
    """Find a lowest-cost path with A* (A-star).

    Returns a list of positions from start to goal (inclusive).
    Returns an empty list if no path is found.
    """
    if start == goal:
        return [start]

    open_heap: list[tuple[int, int, GridPos]] = []
    heapq.heappush(open_heap, (0, 0, start))

    came_from: Dict[GridPos, Optional[GridPos]] = {start: None}
    g_score: Dict[GridPos, int] = {start: 0}
    counter = 0

    # Step 1: Explore the most promising nodes first (lowest f = g + h).
    while open_heap:
        _, _, current = heapq.heappop(open_heap)
        if current == goal:
            break

        for neighbor in _neighbors(grid, current):
            tile_cost = _tile_cost(grid, neighbor, cost_map)
            if tile_cost is None:
                continue  # blocked tile

            tentative_g = g_score[current] + tile_cost
            if neighbor in g_score and tentative_g >= g_score[neighbor]:
                continue

            came_from[neighbor] = current
            g_score[neighbor] = tentative_g
            h = _manhattan(neighbor, goal)
            f = tentative_g + h
            counter += 1
            heapq.heappush(open_heap, (f, counter, neighbor))

    # Step 2: If goal not reached, no path exists.
    if goal not in came_from:
        return []

    # Step 3: Reconstruct the path by walking backward.
    path: List[GridPos] = []
    current: Optional[GridPos] = goal
    while current is not None:
        path.append(current)
        current = came_from[current]

    path.reverse()
    return path


def _neighbors(grid: Grid, pos: GridPos) -> Iterable[GridPos]:
    x, y = pos
    candidates = [(x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)]
    return [p for p in candidates if grid.in_bounds(p)]


def _manhattan(a: GridPos, b: GridPos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _tile_cost(grid: Grid, pos: GridPos, cost_map: Dict[TileType, int | None]) -> int | None:
    tile = grid.get_tile(pos)
    return cost_map.get(tile, None)
