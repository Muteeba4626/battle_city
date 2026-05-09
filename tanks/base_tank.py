"""Base tank class with grid-aligned movement."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Tuple

import pygame

from battle_city.constants import Direction, PASSABLE_TILES, UP
from battle_city.core.grid import Grid
from battle_city.settings import TILE_SIZE


@dataclass
class BaseTank:
    grid_pos: Tuple[int, int]
    speed_tiles: float
    direction: Direction = field(default=UP, init=False)
    recoil_timer: float = field(default=0.0, init=False)

    def __post_init__(self) -> None:
        self.direction = UP
        self.pixel_pos = pygame.Vector2(self.grid_pos[0] * TILE_SIZE, self.grid_pos[1] * TILE_SIZE)
        self._target_pos = self.pixel_pos.copy()
        self._moving = False
        self.speed_pixels = self.speed_tiles * TILE_SIZE

    @property
    def facing_angle(self) -> int:
        if self.direction == (0, -1):
            return 0
        if self.direction == (1, 0):
            return -90
        if self.direction == (0, 1):
            return 180
        return 90

    @property
    def center(self) -> pygame.Vector2:
        return pygame.Vector2(
            self.pixel_pos.x + TILE_SIZE / 2,
            self.pixel_pos.y + TILE_SIZE / 2,
        )

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(self.pixel_pos.x, self.pixel_pos.y, TILE_SIZE, TILE_SIZE)

    def update_movement(
        self, dt: float, grid: Grid, desired_direction: Optional[Direction]
    ) -> None:
        if desired_direction is not None:
            self.direction = desired_direction

        if self._moving:
            self._move_toward_target(dt)

        if not self._moving and desired_direction is not None:
            self._attempt_move(grid, desired_direction)

    def update_recoil(self, dt: float) -> None:
        if self.recoil_timer > 0:
            self.recoil_timer = max(0.0, self.recoil_timer - dt)

    def trigger_recoil(self) -> None:
        self.recoil_timer = 0.12

    def recoil_offset(self) -> pygame.Vector2:
        """Small backward offset for a shooting recoil effect."""
        if self.recoil_timer <= 0:
            return pygame.Vector2(0, 0)
        strength = 3 * (self.recoil_timer / 0.12)
        return pygame.Vector2(self.direction) * -strength

    def _attempt_move(self, grid: Grid, direction: Direction) -> None:
        next_x = self.grid_pos[0] + direction[0]
        next_y = self.grid_pos[1] + direction[1]
        next_pos = (next_x, next_y)

        if not grid.in_bounds(next_pos):
            return

        if grid.get_tile(next_pos) not in PASSABLE_TILES:
            return

        self._moving = True
        self._target_pos = pygame.Vector2(next_x * TILE_SIZE, next_y * TILE_SIZE)

    def _move_toward_target(self, dt: float) -> None:
        delta = self._target_pos - self.pixel_pos
        distance = delta.length()
        if distance == 0:
            self._finish_move()
            return

        step = self.speed_pixels * dt
        if step >= distance:
            self.pixel_pos = self._target_pos
            self._finish_move()
            return

        self.pixel_pos += delta.normalize() * step

    def _finish_move(self) -> None:
        self.grid_pos = (
            int(self.pixel_pos.x // TILE_SIZE),
            int(self.pixel_pos.y // TILE_SIZE),
        )
        self._moving = False
