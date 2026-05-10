"""Spawning utilities for tanks and enemy waves."""
from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Iterable, List, Optional, Tuple

from battle_city.constants import PASSABLE_TILES
from battle_city.core.grid import Grid
from battle_city.settings import PLAYER_LIVES, PLAYER_MAX_HP, PLAYER_SPAWN, PLAYER_SPEED_TILES
from battle_city.systems.health import Health
from battle_city.tanks.player_tank import PlayerTank

GridPos = Tuple[int, int]

# Minimum Manhattan distance between a new enemy spawn and the player.
MIN_SPAWN_PLAYER_DISTANCE = 10


class PlayerSpawner:
    """Creates the player tank at the configured spawn point."""

    def spawn(self, grid_pos: tuple[int, int] | None = None) -> PlayerTank:
        spawn = grid_pos if grid_pos is not None else PLAYER_SPAWN
        health = Health(max_hp=PLAYER_MAX_HP, lives=PLAYER_LIVES)
        return PlayerTank(grid_pos=spawn, speed_tiles=PLAYER_SPEED_TILES, health=health)


@dataclass
class WaveConfig:
    label: str
    basic: int
    fast: int
    armor: int
    power: int
    spawn_delay: float
    max_alive: int
    # Kill count threshold after which "unlock" tank kinds become available.
    # e.g. set to 10 to hold back Fast Tanks until 10 kills in level 1.
    fast_unlock_after_kills: int = 0


@dataclass
class EnemySpawn:
    kind: str
    pos: tuple[int, int]


class EnemySpawner:
    """Spawns enemies in timed waves with kill-count gating and player-proximity fairness."""

    def __init__(self, spawn_points: Iterable[tuple[int, int]]) -> None:
        self.spawn_points = list(spawn_points)
        self.spawn_delay = 1.0
        self.max_alive = 4
        # Full pool queue — populated by start_wave().
        self._held_queue: list[str] = []   # held back (fast unlock gating)
        self._queue: list[str] = []         # ready to spawn
        self._timer = 0.0
        self._active = False
        self._wave_label = ""
        self._rng = random.Random()
        self._fast_unlock_after: int = 0    # kills needed before fast tanks enter queue

    # ------------------------------------------------------------------
    # Wave control
    # ------------------------------------------------------------------

    def start_wave(self, config: WaveConfig) -> None:
        basic_items  = ["basic"] * config.basic
        fast_items   = ["fast"]  * config.fast
        armor_items  = ["armor"] * config.armor
        power_items  = ["power"] * config.power

        self._fast_unlock_after = config.fast_unlock_after_kills

        if self._fast_unlock_after > 0:
            # Hold fast tanks back until enough kills happen.
            self._held_queue = fast_items[:]
            self._queue = basic_items + armor_items + power_items
        else:
            self._held_queue = []
            self._queue = basic_items + fast_items + armor_items + power_items

        self._rng.shuffle(self._queue)
        self.spawn_delay = config.spawn_delay
        self.max_alive = config.max_alive
        self._timer = 0.0
        self._active = True
        self._wave_label = config.label

    def unlock_fast_tanks(self) -> None:
        """Release the held-back fast tanks into the main spawn queue."""
        if self._held_queue:
            self._queue.extend(self._held_queue)
            self._rng.shuffle(self._queue)
            self._held_queue = []

    # ------------------------------------------------------------------
    # Per-frame update
    # ------------------------------------------------------------------

    def update(
        self,
        dt: float,
        alive_count: int,
        grid: Grid,
        player_pos: Optional[GridPos] = None,
    ) -> list[EnemySpawn]:
        if not self._active:
            return []
        if not self._queue:
            if not self._held_queue:
                self._active = False
            return []
        if alive_count >= self.max_alive:
            return []

        self._timer = max(0.0, self._timer - dt)
        if self._timer > 0:
            return []

        spawn_pos = self._find_spawn(grid, player_pos)
        if spawn_pos is None:
            self._timer = self.spawn_delay
            return []

        kind = self._queue.pop(0)
        self._timer = self.spawn_delay
        return [EnemySpawn(kind=kind, pos=spawn_pos)]

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def remaining(self) -> int:
        """Total enemies not yet spawned (queue + held)."""
        return len(self._queue) + len(self._held_queue)

    def is_active(self) -> bool:
        return self._active

    def label(self) -> str:
        return self._wave_label

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _find_spawn(
        self,
        grid: Grid,
        player_pos: Optional[GridPos] = None,
    ) -> Optional[tuple[int, int]]:
        """Pick a passable spawn point that is far from the player."""
        candidates = list(self.spawn_points)
        self._rng.shuffle(candidates)
        for pos in candidates:
            if grid.get_tile(pos) not in PASSABLE_TILES:
                continue
            if player_pos is not None:
                dist = abs(pos[0] - player_pos[0]) + abs(pos[1] - player_pos[1])
                if dist < MIN_SPAWN_PLAYER_DISTANCE:
                    continue
            return pos
        # Fallback: if all points are too close, pick passable one anyway.
        for pos in candidates:
            if grid.get_tile(pos) in PASSABLE_TILES:
                return pos
        return None
