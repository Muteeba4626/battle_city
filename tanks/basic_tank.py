"""Basic enemy tank using BFS (Simple Reflex Agent)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import pygame

from battle_city.ai.bfs import bfs_shortest_path
from battle_city.constants import Direction, TileType
from battle_city.core.grid import Grid
from battle_city.settings import BASIC_TANK_REPATH_SECONDS, BASIC_TANK_SHOOT_COOLDOWN, TILE_SIZE
from battle_city.systems.bullets import BulletManager
from battle_city.systems.health import Health
from battle_city.tanks.base_tank import BaseTank
from battle_city.tanks.player_tank import PlayerTank

GridPos = Tuple[int, int]


@dataclass
class BasicTank(BaseTank):
    """Enemy tank that follows a BFS path toward the Eagle."""

    health: Health
    path: List[GridPos] = field(default_factory=list)
    path_index: int = 0
    state: str = "spawning"
    next_direction: Optional[Direction] = None
    last_grid_change: int = 0
    repath_timer: float = BASIC_TANK_REPATH_SECONDS
    shoot_timer: float = 0.0

    def update_ai(self, dt: float, grid: Grid, eagle_pos: GridPos, player: PlayerTank, bullets: BulletManager) -> None:
        """Pick a direction and decide whether to shoot."""
        self._tick_timers(dt)

        if self._should_repath(grid):
            self.plan_path(grid, eagle_pos)

        move_direction = self._direction_from_path(grid)
        if move_direction is not None:
            self.direction = move_direction
        self.next_direction = move_direction

        if self._can_see_player(grid, player):
            self.state = "shooting player"
            self._try_shoot(bullets)
        elif self._next_tile_is_brick(grid):
            self.state = "shooting wall"
            self._try_shoot(bullets)
        elif move_direction is None:
            self.state = "idle"
        else:
            self.state = "chasing"

    def plan_path(self, grid: Grid, eagle_pos: GridPos) -> None:
        """Run BFS and store the path for visualization."""
        blocked = {TileType.STEEL, TileType.WATER}
        self.path = bfs_shortest_path(grid, self.grid_pos, eagle_pos, blocked_tiles=blocked)
        self.path_index = 0
        self.repath_timer = BASIC_TANK_REPATH_SECONDS
        self.last_grid_change = grid.change_id

    def _should_repath(self, grid: Grid) -> bool:
        return self.repath_timer <= 0 or grid.change_id != self.last_grid_change or not self.path

    def _direction_from_path(self, grid: Grid) -> Optional[Direction]:
        """Get the next move direction from the stored BFS path."""
        if not self.path:
            return None

        while self.path_index < len(self.path) and self.path[self.path_index] == self.grid_pos:
            self.path_index += 1

        if self.path_index >= len(self.path):
            return None

        next_tile = self.path[self.path_index]
        dx = next_tile[0] - self.grid_pos[0]
        dy = next_tile[1] - self.grid_pos[1]
        direction = (dx, dy)

        # Face the direction even if the tile is blocked (for shooting walls).
        if direction in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            return direction
        return None

    def _next_tile_is_brick(self, grid: Grid) -> bool:
        if self.next_direction is None:
            return False
        next_pos = (self.grid_pos[0] + self.next_direction[0], self.grid_pos[1] + self.next_direction[1])
        if not grid.in_bounds(next_pos):
            return False
        return grid.get_tile(next_pos) == TileType.BRICK

    def _can_see_player(self, grid: Grid, player: PlayerTank) -> bool:
        """Check row/column visibility with blocking tiles."""
        if self.grid_pos[0] == player.grid_pos[0]:
            return self._clear_column(grid, self.grid_pos[0], self.grid_pos[1], player.grid_pos[1])
        if self.grid_pos[1] == player.grid_pos[1]:
            return self._clear_row(grid, self.grid_pos[1], self.grid_pos[0], player.grid_pos[0])
        return False

    def _clear_row(self, grid: Grid, row: int, x1: int, x2: int) -> bool:
        step = 1 if x2 > x1 else -1
        for x in range(x1 + step, x2, step):
            if grid.get_tile((x, row)) in (TileType.BRICK, TileType.STEEL, TileType.WATER, TileType.EAGLE):
                return False
        return True

    def _clear_column(self, grid: Grid, col: int, y1: int, y2: int) -> bool:
        step = 1 if y2 > y1 else -1
        for y in range(y1 + step, y2, step):
            if grid.get_tile((col, y)) in (TileType.BRICK, TileType.STEEL, TileType.WATER, TileType.EAGLE):
                return False
        return True

    def _try_shoot(self, bullets: BulletManager) -> None:
        if self.shoot_timer > 0:
            return
        self.shoot_timer = BASIC_TANK_SHOOT_COOLDOWN
        bullets.spawn(self._barrel_tip(), self.direction, owner="enemy")
        self.trigger_recoil()

    def _barrel_tip(self) -> pygame.Vector2:
        dir_vec = pygame.Vector2(self.direction)
        offset = dir_vec * (TILE_SIZE / 2 - 4)
        return self.center + offset

    def _tick_timers(self, dt: float) -> None:
        self.repath_timer = max(0.0, self.repath_timer - dt)
        if self.shoot_timer > 0:
            self.shoot_timer = max(0.0, self.shoot_timer - dt)

    def is_alive(self) -> bool:
        return self.health.is_alive()
