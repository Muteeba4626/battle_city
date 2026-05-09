"""Player tank implementation."""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from battle_city.systems.bullets import BulletManager
from battle_city.systems.health import Health
from battle_city.tanks.base_tank import BaseTank
from battle_city.settings import SHOOT_COOLDOWN, TILE_SIZE


@dataclass
class PlayerTank(BaseTank):
    health: Health

    def __post_init__(self) -> None:
        super().__post_init__()
        self._shoot_timer = 0.0

    def update_timers(self, dt: float) -> None:
        if self._shoot_timer > 0:
            self._shoot_timer = max(0.0, self._shoot_timer - dt)

    def try_shoot(self, bullets: BulletManager) -> None:
        if self._shoot_timer > 0:
            return

        spawn_pos = self._barrel_tip()
        bullets.spawn(spawn_pos, self.direction)
        self._shoot_timer = SHOOT_COOLDOWN
        self.trigger_recoil()

    def _barrel_tip(self) -> pygame.Vector2:
        dir_vec = pygame.Vector2(self.direction)
        offset = dir_vec * (TILE_SIZE / 2 - 4)
        return self.center + offset
