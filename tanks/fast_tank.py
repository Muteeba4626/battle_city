"""Fast enemy tank using Greedy Best-First."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import pygame

from battle_city.ai.greedy import greedy_next_direction
from battle_city.constants import Direction, TileType
from battle_city.core.grid import Grid
from battle_city.settings import FAST_TANK_SHOOT_COOLDOWN, TILE_SIZE
from battle_city.systems.bullets import BulletManager
from battle_city.systems.health import Health
from battle_city.tanks.base_tank import BaseTank

GridPos = Tuple[int, int]


@dataclass
class FastTank(BaseTank):
    """Aggressive tank that rushes the Eagle using a greedy heuristic."""

    health: Health
    state: str = "spawning"
    next_direction: Optional[Direction] = None
    shoot_timer: float = 0.0
    trail_timer: float = 0.0

    def update_ai(self, dt: float, grid: Grid, eagle_pos: GridPos, bullets: BulletManager) -> None:
        """Recompute the best next step every tick."""
        self._tick_timers(dt)

        move_dir = greedy_next_direction(
            grid,
            self.grid_pos,
            eagle_pos,
            blocked_tiles={TileType.STEEL, TileType.WATER},
        )
        if move_dir is not None:
            self.direction = move_dir
        self.next_direction = move_dir

        if self._next_tile_is_brick(grid):
            self.state = "drilling"
            self._try_shoot(bullets)
        elif move_dir is None:
            self.state = "stuck"
        else:
            self.state = "rushing"

    def _next_tile_is_brick(self, grid: Grid) -> bool:
        if self.next_direction is None:
            return False
        next_pos = (self.grid_pos[0] + self.next_direction[0], self.grid_pos[1] + self.next_direction[1])
        if not grid.in_bounds(next_pos):
            return False
        return grid.get_tile(next_pos) == TileType.BRICK

    def _try_shoot(self, bullets: BulletManager) -> None:
        if self.shoot_timer > 0:
            return
        self.shoot_timer = FAST_TANK_SHOOT_COOLDOWN
        bullets.spawn(self._barrel_tip(), self.direction, owner="enemy")
        self.trigger_recoil()

    def _barrel_tip(self) -> pygame.Vector2:
        dir_vec = pygame.Vector2(self.direction)
        offset = dir_vec * (TILE_SIZE / 2 - 4)
        return self.center + offset

    def _tick_timers(self, dt: float) -> None:
        if self.shoot_timer > 0:
            self.shoot_timer = max(0.0, self.shoot_timer - dt)
        if self.trail_timer > 0:
            self.trail_timer = max(0.0, self.trail_timer - dt)

    def is_alive(self) -> bool:
        return self.health.is_alive()
