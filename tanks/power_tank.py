"""Power Tank — Utility-Based Agent that balances Eagle attack, player intercept, and cover-seeking."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import pygame

from battle_city.ai.utility import utility_next_direction, utility_should_shoot
from battle_city.constants import Direction, TileType
from battle_city.core.grid import Grid
from battle_city.settings import TILE_SIZE
from battle_city.systems.bullets import BulletManager
from battle_city.systems.health import Health
from battle_city.tanks.base_tank import BaseTank
from battle_city.tanks.player_tank import PlayerTank

GridPos = Tuple[int, int]

POWER_TANK_SHOOT_COOLDOWN: float = 0.6  # seconds between shots


@dataclass
class PowerTank(BaseTank):
    """Utility-based enemy tank.

    Unlike the goal-focused Fast Tank or the model-based Armor Tank, the Power
    Tank scores every possible action with a multi-factor utility function and
    picks the highest-scoring one each tick.  The three factors are:
      • Eagle proximity  (always important)
      • Player proximity (only when HP is healthy)
      • Steel cover      (valuable when HP is low)
    """

    health: Health
    state: str = "spawning"
    next_direction: Optional[Direction] = None
    shoot_timer: float = 0.0
    hurt_timer: float = 0.0

    # ------------------------------------------------------------------
    # AI update — called once per game tick
    # ------------------------------------------------------------------

    def update_ai(
        self,
        dt: float,
        grid: Grid,
        eagle_pos: GridPos,
        player: PlayerTank,
        bullets: BulletManager,
    ) -> None:
        """Compute utility for each neighbour and pick the best move + shoot decision."""
        self._tick_timers(dt)

        move_dir = utility_next_direction(
            grid,
            self.grid_pos,
            eagle_pos,
            player.grid_pos,
            self.health.hp,
            self.health.max_hp,
        )
        if move_dir is not None:
            self.direction = move_dir
        self.next_direction = move_dir

        # Decide whether to shoot this tick.
        should_shoot = utility_should_shoot(
            grid, self.grid_pos, self.direction, player.grid_pos, eagle_pos
        )

        # State label for HUD debug overlay.
        hp_ratio = self.health.hp / max(1, self.health.max_hp)
        if should_shoot:
            self.state = "firing"
            self._try_shoot(bullets)
        elif hp_ratio <= 0.5:
            self.state = "seeking cover"
        elif move_dir is not None:
            self.state = "utility chase"
        else:
            next_pos = (
                self.grid_pos[0] + self.direction[0],
                self.grid_pos[1] + self.direction[1],
            )
            if grid.in_bounds(next_pos) and grid.get_tile(next_pos) == TileType.BRICK:
                self.state = "drilling"
                self._try_shoot(bullets)
            else:
                self.state = "blocked"

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def take_hit(self) -> bool:
        """Apply damage. Returns True if tank is destroyed (not just hurt)."""
        self.hurt_timer = 0.25
        died = self.health.take_damage(1)
        return died and not self.health.is_alive()

    def is_alive(self) -> bool:
        return self.health.is_alive()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _try_shoot(self, bullets: BulletManager) -> None:
        if self.shoot_timer > 0:
            return
        self.shoot_timer = POWER_TANK_SHOOT_COOLDOWN
        bullets.spawn(self._barrel_tip(), self.direction, owner="enemy")
        self.trigger_recoil()

    def _barrel_tip(self) -> pygame.Vector2:
        dir_vec = pygame.Vector2(self.direction)
        offset = dir_vec * (TILE_SIZE / 2 - 4)
        return self.center + offset

    def _tick_timers(self, dt: float) -> None:
        if self.shoot_timer > 0:
            self.shoot_timer = max(0.0, self.shoot_timer - dt)
        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
