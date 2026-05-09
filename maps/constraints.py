"""Validation constraints for generated maps."""
from __future__ import annotations

from typing import Iterable, List, Tuple

from battle_city.ai.bfs import bfs_shortest_path
from battle_city.constants import TileType
from battle_city.core.grid import Grid

GridPos = Tuple[int, int]


def eagle_has_wall_ring(grid: Grid, eagle_pos: GridPos) -> bool:
    """Ensure the Eagle is protected by a complete wall ring."""
    ex, ey = eagle_pos
    neighbors = [
        (ex - 1, ey - 1),
        (ex, ey - 1),
        (ex + 1, ey - 1),
        (ex - 1, ey),
        (ex + 1, ey),
        (ex - 1, ey + 1),
        (ex, ey + 1),
        (ex + 1, ey + 1),
    ]
    for pos in neighbors:
        if not grid.in_bounds(pos):
            return False
        if grid.get_tile(pos) not in (TileType.BRICK, TileType.STEEL):
            return False
    return True


def spawns_far_from_player(spawns: Iterable[GridPos], player_spawn: GridPos, min_distance: int) -> bool:
    """Keep enemy spawns away from the player start."""
    for spawn in spawns:
        if _manhattan(spawn, player_spawn) < min_distance:
            return False
    return True


def wall_density_ok(grid: Grid, max_density: float) -> bool:
    """Total wall density (brick + steel) should not exceed the limit."""
    interior_positions = _interior_positions(grid.width, grid.height)
    wall_count = 0
    for pos in interior_positions:
        if grid.get_tile(pos) in (TileType.BRICK, TileType.STEEL):
            wall_count += 1
    return wall_count / max(1, len(interior_positions)) <= max_density


def spawns_reachable(grid: Grid, spawns: Iterable[GridPos], eagle_pos: GridPos) -> bool:
    """Every spawn must be able to reach the Eagle (bricks can be drilled)."""
    blocked = {TileType.STEEL, TileType.WATER}
    for spawn in spawns:
        if not bfs_shortest_path(grid, spawn, eagle_pos, blocked_tiles=blocked):
            return False
    return True


def water_does_not_block_only_path(grid: Grid, spawns: Iterable[GridPos], eagle_pos: GridPos) -> bool:
    """If water blocks the only path, reject the map."""
    for spawn in spawns:
        path_without_water = bfs_shortest_path(
            grid,
            spawn,
            eagle_pos,
            blocked_tiles={TileType.STEEL},
        )
        path_with_water = bfs_shortest_path(
            grid,
            spawn,
            eagle_pos,
            blocked_tiles={TileType.STEEL, TileType.WATER},
        )
        if path_without_water and not path_with_water:
            return False
    return True


def _interior_positions(width: int, height: int) -> List[GridPos]:
    return [(x, y) for y in range(1, height - 1) for x in range(1, width - 1)]


def _manhattan(a: GridPos, b: GridPos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
