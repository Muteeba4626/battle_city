"""Beginner-friendly BFS implementation for grid pathfinding."""
from __future__ import annotations

from collections import deque
from typing import Dict, Iterable, List, Optional, Tuple

from battle_city.constants import TileType
from battle_city.core.grid import Grid

GridPos = Tuple[int, int]


def bfs_shortest_path(
    grid: Grid,
    start: GridPos,
    goal: GridPos,
    blocked_tiles: Iterable[TileType],
) -> List[GridPos]:
    """Find the shortest path using BFS (Breadth First Search).

    Returns a list of positions from start to goal (inclusive).
    Returns an empty list if no path is found.
    """
    if start == goal:
        return [start]

    blocked = set(blocked_tiles)
    queue: deque[GridPos] = deque([start])
    came_from: Dict[GridPos, Optional[GridPos]] = {start: None}

    # Step 1: Explore the grid level by level (FIFO queue).
    while queue:
        current = queue.popleft()
        if current == goal:
            break

        for neighbor in _neighbors(grid, current):
            if neighbor in came_from:
                continue
            if grid.get_tile(neighbor) in blocked:
                continue

            came_from[neighbor] = current
            queue.append(neighbor)

    # Step 2: If goal not reached, no path exists.
    if goal not in came_from:
        return []

    # Step 3: Reconstruct path by walking backward.
    path: List[GridPos] = []
    current: Optional[GridPos] = goal
    while current is not None:
        path.append(current)
        current = came_from[current]

    path.reverse()
    return path


def _neighbors(grid: Grid, pos: GridPos) -> List[GridPos]:
    x, y = pos
    candidates = [(x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)]
    return [p for p in candidates if grid.in_bounds(p)]
