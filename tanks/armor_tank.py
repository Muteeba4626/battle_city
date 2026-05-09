"""Armor tank using A* (Model-Based Reflex Agent)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import pygame

from battle_city.ai.astar import astar_path
from battle_city.constants import Direction, TileType
from battle_city.core.grid import Grid
from battle_city.settings import (
    ARMOR_TANK_COVER_SECONDS,
    ARMOR_TANK_HITS_TO_RETREAT,
    ARMOR_TANK_REPATH_SECONDS,
    ARMOR_TANK_SHOOT_COOLDOWN,
    TILE_SIZE,
)
from battle_city.systems.bullets import BulletManager
from battle_city.systems.health import Health
from battle_city.tanks.base_tank import BaseTank

GridPos = Tuple[int, int]

TILE_COSTS: dict[TileType, int | None] = {
    TileType.EMPTY: 1,
    TileType.FOREST: 1,
    TileType.BRICK: 3,
    TileType.STEEL: None,
    TileType.WATER: None,
    TileType.EAGLE: 1,
}


@dataclass
class ArmorTank(BaseTank):
    """Cost-aware tank that uses A* and retreats after taking damage."""

    health: Health
    path: List[GridPos] = field(default_factory=list)
    path_index: int = 0
    target: Optional[GridPos] = None
    cover_target: bool = False
    state: str = "spawning"
    next_direction: Optional[Direction] = None
    last_grid_change: int = 0
    repath_timer: float = ARMOR_TANK_REPATH_SECONDS
    shoot_timer: float = 0.0
    cover_timer: float = 0.0
    hits_taken: int = 0
    hurt_timer: float = 0.0

    def update_ai(self, dt: float, grid: Grid, eagle_pos: GridPos, bullets: BulletManager) -> None:
        """Decide movement and shooting each tick."""
        self._tick_timers(dt)

        if self.cover_timer > 0:
            self.state = "covering"
            self.next_direction = None
            return

        if self.hits_taken >= ARMOR_TANK_HITS_TO_RETREAT and not self.cover_target:
            self._retreat_to_cover(grid)

        if self.target is None:
            self.target = eagle_pos
            self.cover_target = False

        if self._should_repath(grid):
            self.plan_path(grid, self.target)

        move_direction = self._direction_from_path()
        if move_direction is not None:
            self.direction = move_direction
        self.next_direction = move_direction

        if self._next_tile_is_brick(grid):
            self.state = "drilling"
            self._try_shoot(bullets)
        elif move_direction is None:
            self.state = "idle"
        else:
            self.state = "attacking" if not self.cover_target else "retreating"

        if self._at_target():
            self._handle_target_reached()

    def plan_path(self, grid: Grid, target: GridPos) -> None:
        """Run A* and store the path for visualization."""
        self.path = astar_path(grid, self.grid_pos, target, TILE_COSTS)
        self.path_index = 0
        self.repath_timer = ARMOR_TANK_REPATH_SECONDS
        self.last_grid_change = grid.change_id

    def take_hit(self) -> bool:
        """Apply damage, trigger retreat if needed. Returns True if destroyed."""
        self.hits_taken += 1
        self.hurt_timer = 0.25
        died = self.health.take_damage(1)
        return died and not self.health.is_alive()

    def is_alive(self) -> bool:
        return self.health.is_alive()

    def _should_repath(self, grid: Grid) -> bool:
        return self.repath_timer <= 0 or grid.change_id != self.last_grid_change or not self.path

    def _direction_from_path(self) -> Optional[Direction]:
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

    def _try_shoot(self, bullets: BulletManager) -> None:
        if self.shoot_timer > 0:
            return
        self.shoot_timer = ARMOR_TANK_SHOOT_COOLDOWN
        bullets.spawn(self._barrel_tip(), self.direction, owner="enemy")
        self.trigger_recoil()

    def _barrel_tip(self) -> pygame.Vector2:
        dir_vec = pygame.Vector2(self.direction)
        offset = dir_vec * (TILE_SIZE / 2 - 4)
        return self.center + offset

    def _retreat_to_cover(self, grid: Grid) -> None:
        cover = self._find_cover_tile(grid)
        if cover is None:
            return
        self.target = cover
        self.cover_target = True
        self.plan_path(grid, cover)

    def _find_cover_tile(self, grid: Grid) -> Optional[GridPos]:
        """Pick a nearby empty/forest tile next to a steel wall."""
        best: Optional[GridPos] = None
        best_distance = 9999
        for (x, y), tile in grid.iter_tiles():
            if tile != TileType.STEEL:
                continue
            for neighbor in _adjacent_tiles((x, y)):
                if not grid.in_bounds(neighbor):
                    continue
                if grid.get_tile(neighbor) not in (TileType.EMPTY, TileType.FOREST):
                    continue
                distance = _manhattan(self.grid_pos, neighbor)
                if distance < best_distance:
                    best_distance = distance
                    best = neighbor
        return best

    def _at_target(self) -> bool:
        return self.target is not None and self.grid_pos == self.target

    def _handle_target_reached(self) -> None:
        if self.target is None:
            return
        if self.cover_target:
            self.cover_timer = ARMOR_TANK_COVER_SECONDS
            self.target = None
            self.cover_target = False
        elif self.state == "attacking":
            self.target = None

    def _tick_timers(self, dt: float) -> None:
        self.repath_timer = max(0.0, self.repath_timer - dt)
        if self.shoot_timer > 0:
            self.shoot_timer = max(0.0, self.shoot_timer - dt)
        if self.cover_timer > 0:
            self.cover_timer = max(0.0, self.cover_timer - dt)
            if self.cover_timer == 0:
                self.hits_taken = 0
        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)


def _adjacent_tiles(pos: GridPos) -> List[GridPos]:
    x, y = pos
    return [(x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)]


def _manhattan(a: GridPos, b: GridPos) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
