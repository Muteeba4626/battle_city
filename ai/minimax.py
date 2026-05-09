"""Minimax with alpha-beta pruning for the Boss Tank."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

from battle_city.constants import Direction, PASSABLE_TILES, TileType
from battle_city.core.grid import Grid

GridPos = Tuple[int, int]


@dataclass(frozen=True)
class MinimaxState:
    boss_pos: GridPos
    player_pos: GridPos
    boss_hp: int
    player_hp: int


@dataclass
class MinimaxStats:
    nodes: int = 0
    prunes: int = 0


@dataclass(frozen=True)
class MinimaxAction:
    kind: str
    direction: Optional[Direction] = None
    target: Optional[GridPos] = None


def choose_action(
    grid: Grid,
    state: MinimaxState,
    depth: int,
    aggression: float,
    boss_max_hp: int,
) -> tuple[MinimaxAction, MinimaxStats]:
    """Pick the best action for the boss using minimax with alpha-beta."""
    stats = MinimaxStats()
    best_score = float("-inf")
    best_action = MinimaxAction("wait")

    for action in _boss_actions(grid, state):
        next_state = _apply_action(state, action, grid, is_boss=True)
        score = _minimax(
            grid,
            next_state,
            depth - 1,
            False,
            float("-inf"),
            float("inf"),
            aggression,
            boss_max_hp,
            stats,
        )
        if score > best_score:
            best_score = score
            best_action = action

    return best_action, stats


def _minimax(
    grid: Grid,
    state: MinimaxState,
    depth: int,
    maximizing: bool,
    alpha: float,
    beta: float,
    aggression: float,
    boss_max_hp: int,
    stats: MinimaxStats,
) -> float:
    """Minimax recursion with alpha-beta pruning."""
    stats.nodes += 1
    if depth <= 0 or state.boss_hp <= 0 or state.player_hp <= 0:
        return _evaluate_state(grid, state, aggression, boss_max_hp)

    if maximizing:
        value = float("-inf")
        for action in _boss_actions(grid, state):
            child = _apply_action(state, action, grid, is_boss=True)
            value = max(
                value,
                _minimax(
                    grid,
                    child,
                    depth - 1,
                    False,
                    alpha,
                    beta,
                    aggression,
                    boss_max_hp,
                    stats,
                ),
            )
            alpha = max(alpha, value)
            if alpha >= beta:
                stats.prunes += 1
                break  # prune remaining branches
        return value

    value = float("inf")
    for action in _player_actions(grid, state):
        child = _apply_action(state, action, grid, is_boss=False)
        value = min(
            value,
            _minimax(
                grid,
                child,
                depth - 1,
                True,
                alpha,
                beta,
                aggression,
                boss_max_hp,
                stats,
            ),
        )
        beta = min(beta, value)
        if alpha >= beta:
            stats.prunes += 1
            break  # prune remaining branches
    return value


def _boss_actions(grid: Grid, state: MinimaxState) -> List[MinimaxAction]:
    actions = [MinimaxAction("wait")]
    for direction, pos in _move_options(grid, state.boss_pos):
        actions.append(MinimaxAction("move", direction=direction, target=pos))
    if _line_of_sight(grid, state.boss_pos, state.player_pos):
        direction = _direction_to(state.boss_pos, state.player_pos)
        actions.append(MinimaxAction("shoot", direction=direction, target=state.player_pos))
    return actions


def _player_actions(grid: Grid, state: MinimaxState) -> List[MinimaxAction]:
    actions = [MinimaxAction("wait")]
    for direction, pos in _move_options(grid, state.player_pos):
        actions.append(MinimaxAction("move", direction=direction, target=pos))
    if _line_of_sight(grid, state.player_pos, state.boss_pos):
        direction = _direction_to(state.player_pos, state.boss_pos)
        actions.append(MinimaxAction("shoot", direction=direction, target=state.boss_pos))
    return actions


def _apply_action(
    state: MinimaxState,
    action: MinimaxAction,
    grid: Grid,
    is_boss: bool,
) -> MinimaxState:
    boss_pos = state.boss_pos
    player_pos = state.player_pos
    boss_hp = state.boss_hp
    player_hp = state.player_hp

    if action.kind == "move" and action.target is not None:
        if is_boss:
            boss_pos = action.target
        else:
            player_pos = action.target
    elif action.kind == "shoot":
        if is_boss and _line_of_sight(grid, state.boss_pos, state.player_pos):
            player_hp = max(0, player_hp - 1)
        if not is_boss and _line_of_sight(grid, state.player_pos, state.boss_pos):
            boss_hp = max(0, boss_hp - 1)

    return MinimaxState(boss_pos, player_pos, boss_hp, player_hp)


def _evaluate_state(grid: Grid, state: MinimaxState, aggression: float, boss_max_hp: int) -> float:
    """Heuristic score (higher is better for the boss)."""
    score = 0.0
    distance = _manhattan(state.boss_pos, state.player_pos)

    if distance <= 3:
        score += 60 * aggression
    if _line_of_sight(grid, state.boss_pos, state.player_pos):
        score += 50 * aggression

    if _near_steel(grid, state.boss_pos):
        score += 30

    if state.player_hp <= 1:
        score += 20

    missing = max(0, boss_max_hp - state.boss_hp)
    score -= 40 * missing

    if grid.get_tile(state.player_pos) == TileType.FOREST:
        score -= 20

    return score


def _move_options(grid: Grid, pos: GridPos) -> Iterable[Tuple[Direction, GridPos]]:
    x, y = pos
    for direction in [(0, -1), (1, 0), (0, 1), (-1, 0)]:
        nx, ny = x + direction[0], y + direction[1]
        next_pos = (nx, ny)
        if not grid.in_bounds(next_pos):
            continue
        if grid.get_tile(next_pos) not in PASSABLE_TILES:
            continue
        yield direction, next_pos


def _line_of_sight(grid: Grid, a: GridPos, b: GridPos) -> bool:
    if a[0] == b[0]:
        step = 1 if b[1] > a[1] else -1
        for y in range(a[1] + step, b[1], step):
            if grid.get_tile((a[0], y)) in _blocking_tiles():
                return False
        return True
    if a[1] == b[1]:
        step = 1 if b[0] > a[0] else -1
        for x in range(a[0] + step, b[0], step):
            if grid.get_tile((x, a[1])) in _blocking_tiles():
                return False
        return True
    return False


def _direction_to(a: GridPos, b: GridPos) -> Direction:
    if a[0] == b[0]:
        return (0, -1) if b[1] < a[1] else (0, 1)
    if a[1] == b[1]:
        return (-1, 0) if b[0] < a[0] else (1, 0)
    # Default orientation when not aligned.
    return (0, -1)


def _near_steel(grid: Grid, pos: GridPos) -> bool:
    x, y = pos
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        neighbor = (x + dx, y + dy)
        if not grid.in_bounds(neighbor):
            continue
        if grid.get_tile(neighbor) == TileType.STEEL:
            return True
    return False


def _manhattan(a: GridPos, b: GridPos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _blocking_tiles() -> set[TileType]:
    return {TileType.BRICK, TileType.STEEL, TileType.WATER, TileType.EAGLE}
