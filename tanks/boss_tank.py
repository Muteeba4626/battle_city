"""Boss tank using Minimax + Alpha-Beta pruning."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import pygame

from battle_city.ai.minimax import MinimaxAction, MinimaxState, choose_action
from battle_city.constants import Direction
from battle_city.core.grid import Grid
from battle_city.settings import (
    BOSS_SHOOT_COOLDOWN,
    BOSS_SPEED_TILES,
    TILE_SIZE,
)
from battle_city.systems.bullets import BulletManager
from battle_city.systems.health import Health
from battle_city.tanks.base_tank import BaseTank
from battle_city.tanks.player_tank import PlayerTank

GridPos = Tuple[int, int]


@dataclass
class BossTank(BaseTank):
    """Boss tank that makes decisions using minimax."""

    health: Health
    state: str = "spawning"
    next_direction: Optional[Direction] = None
    shoot_timer: float = 0.0
    request_shot: bool = False
    hurt_timer: float = 0.0
    last_action: str = "wait"
    last_target: Optional[GridPos] = None
    last_depth: int = 2
    last_nodes: int = 0
    last_prunes: int = 0

    def __post_init__(self) -> None:
        super().__post_init__()
        self.speed_pixels = BOSS_SPEED_TILES * TILE_SIZE

    def update_ai(self, dt: float, grid: Grid, player: PlayerTank) -> None:
        """Pick a minimax action every tick."""
        self._tick_timers(dt)
        depth, aggression, phase = self._phase_settings()
        self.last_depth = depth

        state = MinimaxState(
            boss_pos=self.grid_pos,
            player_pos=player.grid_pos,
            boss_hp=self.health.hp,
            player_hp=player.health.hp,
        )
        action, stats = choose_action(grid, state, depth, aggression, boss_max_hp=self.health.max_hp)
        self._apply_decision(action, phase, stats)

    def try_shoot(self, bullets: BulletManager) -> None:
        if self.shoot_timer > 0:
            return
        self.shoot_timer = BOSS_SHOOT_COOLDOWN
        bullets.spawn(self._barrel_tip(), self.direction, owner="enemy")
        self.trigger_recoil()

    def take_hit(self) -> bool:
        """Damage the boss and trigger a flash. Returns True if destroyed."""
        self.hurt_timer = 0.35
        died = self.health.take_damage(1)
        return died and not self.health.is_alive()

    def is_alive(self) -> bool:
        return self.health.is_alive()

    def _apply_decision(self, action: MinimaxAction, phase: str, stats) -> None:
        self.request_shot = False
        self.last_action = action.kind
        self.last_target = action.target
        self.last_nodes = stats.nodes
        self.last_prunes = stats.prunes

        if action.kind == "move" and action.direction is not None:
            self.next_direction = action.direction
            self.state = f"{phase} advancing"
        elif action.kind == "shoot" and action.direction is not None:
            self.direction = action.direction
            self.next_direction = None
            self.request_shot = True
            self.state = f"{phase} firing"
        else:
            self.next_direction = None
            self.state = f"{phase} observing"

    def _barrel_tip(self) -> pygame.Vector2:
        dir_vec = pygame.Vector2(self.direction)
        offset = dir_vec * (TILE_SIZE / 2 - 4)
        return self.center + offset

    def _tick_timers(self, dt: float) -> None:
        if self.shoot_timer > 0:
            self.shoot_timer = max(0.0, self.shoot_timer - dt)
        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)

    def _phase_settings(self) -> tuple[int, float, str]:
        hp = self.health.hp
        if hp >= 7:
            return 2, 1.1, "phase 1"
        if hp >= 3:
            return 3, 1.0, "phase 2"
        return 4, 1.3, "phase 3"
