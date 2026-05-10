"""Utility-based action selection for the Power Tank."""
from __future__ import annotations

from typing import Iterable, List, Optional, Tuple

from battle_city.constants import Direction, PASSABLE_TILES, TileType
from battle_city.core.grid import Grid

GridPos = Tuple[int, int]

# ------------------------------------------------------------------
# Public API
# ------------------------------------------------------------------

def utility_next_direction(
    grid: Grid,
    pos: GridPos,
    eagle_pos: GridPos,
    player_pos: GridPos,
    hp: int,
    max_hp: int,
) -> Optional[Direction]:
    """Pick the best move direction using a utility scoring function.

    The Power Tank balances three goals:
      1. Reaching the Eagle (primary mission).
      2. Intercepting the player when close (opportunistic aggression).
      3. Seeking cover when low on HP (self-preservation).

    Returns the direction that maximises the combined utility, or None if
    every neighbour is blocked.
    """
    best_dir: Optional[Direction] = None
    best_score = float("-inf")

    for direction in _directions():
        nx, ny = pos[0] + direction[0], pos[1] + direction[1]
        next_pos = (nx, ny)
        if not grid.in_bounds(next_pos):
            continue
        tile = grid.get_tile(next_pos)
        if tile not in PASSABLE_TILES and tile != TileType.BRICK:
            continue  # blocked by steel / water; we can't enter (brick = shoot through)
        if tile == TileType.STEEL or tile == TileType.WATER:
            continue

        score = _utility(grid, next_pos, eagle_pos, player_pos, hp, max_hp)
        if score > best_score:
            best_score = score
            best_dir = direction

    return best_dir


def utility_should_shoot(
    grid: Grid,
    pos: GridPos,
    direction: Direction,
    player_pos: GridPos,
    eagle_pos: GridPos,
) -> bool:
    """Return True if the Power Tank should fire this tick."""
    # Shoot if player is in line-of-sight.
    if _line_of_sight(grid, pos, player_pos):
        return True
    # Shoot if Eagle is in line-of-sight.
    if _line_of_sight(grid, pos, eagle_pos):
        return True
    # Shoot if next tile in current direction is brick (clear the path).
    nx, ny = pos[0] + direction[0], pos[1] + direction[1]
    next_pos = (nx, ny)
    if grid.in_bounds(next_pos) and grid.get_tile(next_pos) == TileType.BRICK:
        return True
    return False


# ------------------------------------------------------------------
# Internal helpers
# ------------------------------------------------------------------

def _utility(
    grid: Grid,
    pos: GridPos,
    eagle_pos: GridPos,
    player_pos: GridPos,
    hp: int,
    max_hp: int,
) -> float:
    """Compute a scalar utility for being at *pos*."""
    score = 0.0

    # --- Goal 1: Approach Eagle (lower distance = higher utility) ---
    eagle_dist = _manhattan(pos, eagle_pos)
    score += 100.0 / max(1, eagle_dist)  # closer = higher score

    # --- Goal 2: Intercept player when we are healthy ---
    hp_ratio = hp / max(1, max_hp)
    player_dist = _manhattan(pos, player_pos)
    if hp_ratio > 0.5:  # only aggressive when above 50% HP
        score += (30.0 / max(1, player_dist)) * hp_ratio

    # --- Goal 3: Seek cover when hurt ---
    if hp_ratio <= 0.5:
        if _near_steel(grid, pos):
            score += 40.0 * (1.0 - hp_ratio)  # the more hurt, the more valuable

    # --- Penalty: standing in the open when hurt ---
    if hp_ratio <= 0.5 and not _near_steel(grid, pos):
        score -= 20.0

    return score


def _line_of_sight(grid: Grid, a: GridPos, b: GridPos) -> bool:
    """True if a straight row/column path from a to b is unobstructed."""
    blocking = {TileType.BRICK, TileType.STEEL, TileType.WATER, TileType.EAGLE}
    if a[0] == b[0]:
        step = 1 if b[1] > a[1] else -1
        for y in range(a[1] + step, b[1], step):
            if grid.get_tile((a[0], y)) in blocking:
                return False
        return True
    if a[1] == b[1]:
        step = 1 if b[0] > a[0] else -1
        for x in range(a[0] + step, b[0], step):
            if grid.get_tile((x, a[1])) in blocking:
                return False
        return True
    return False


def _near_steel(grid: Grid, pos: GridPos) -> bool:
    x, y = pos
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        neighbor = (x + dx, y + dy)
        if grid.in_bounds(neighbor) and grid.get_tile(neighbor) == TileType.STEEL:
            return True
    return False


def _directions() -> List[Direction]:
    return [(0, -1), (1, 0), (0, 1), (-1, 0)]


def _manhattan(a: GridPos, b: GridPos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
