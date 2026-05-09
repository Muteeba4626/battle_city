"""Bullet system for player shots."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Tuple

import pygame

from battle_city.constants import Direction
from battle_city.core.grid import Grid
from battle_city.settings import BULLET_SPEED_TILES, TILE_SIZE


@dataclass
class Bullet:
    pos: pygame.Vector2
    direction: Direction
    speed: float
    radius: int
    owner: str
    alive: bool = True

    def update(self, dt: float, grid: Grid) -> None:
        dir_vec = pygame.Vector2(self.direction)
        self.pos += dir_vec * self.speed * dt

        grid_x = int(self.pos.x // TILE_SIZE)
        grid_y = int(self.pos.y // TILE_SIZE)
        if not grid.in_bounds((grid_x, grid_y)):
            self.alive = False
            return

class BulletManager:
    """Tracks and updates active bullets."""

    def __init__(self) -> None:
        self._bullets: List[Bullet] = []

    def spawn(self, position: pygame.Vector2, direction: Direction, owner: str = "player") -> None:
        speed_pixels = BULLET_SPEED_TILES * TILE_SIZE
        bullet = Bullet(position, direction, speed_pixels, radius=max(2, TILE_SIZE // 6), owner=owner)
        self._bullets.append(bullet)

    def update(self, dt: float, grid: Grid) -> None:
        for bullet in self._bullets:
            bullet.update(dt, grid)
        self.purge()

    def purge(self) -> None:
        self._bullets = [bullet for bullet in self._bullets if bullet.alive]

    def iter_bullets(self) -> Iterable[Bullet]:
        return list(self._bullets)
