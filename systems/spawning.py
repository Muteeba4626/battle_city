"""Spawning utilities for tanks and enemy waves."""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Iterable, Optional

from battle_city.constants import PASSABLE_TILES
from battle_city.core.grid import Grid
from battle_city.settings import PLAYER_LIVES, PLAYER_MAX_HP, PLAYER_SPAWN, PLAYER_SPEED_TILES
from battle_city.systems.health import Health
from battle_city.tanks.player_tank import PlayerTank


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
    spawn_delay: float
    max_alive: int


@dataclass
class EnemySpawn:
    kind: str
    pos: tuple[int, int]


class EnemySpawner:
    """Spawns enemies in timed waves."""

    def __init__(self, spawn_points: Iterable[tuple[int, int]]) -> None:
        self.spawn_points = list(spawn_points)
        self.spawn_delay = 1.0
        self.max_alive = 4
        self._queue: list[str] = []
        self._timer = 0.0
        self._active = False
        self._wave_label = ""
        self._rng = random.Random()

    def start_wave(self, config: WaveConfig) -> None:
        self._queue = ["basic"] * config.basic + ["fast"] * config.fast + ["armor"] * config.armor
        self._rng.shuffle(self._queue)
        self.spawn_delay = config.spawn_delay
        self.max_alive = config.max_alive
        self._timer = 0.0
        self._active = True
        self._wave_label = config.label

    def update(self, dt: float, alive_count: int, grid: Grid) -> list[EnemySpawn]:
        if not self._active:
            return []
        if not self._queue:
            self._active = False
            return []
        if alive_count >= self.max_alive:
            return []

        self._timer = max(0.0, self._timer - dt)
        if self._timer > 0:
            return []

        spawn_pos = self._find_spawn(grid)
        if spawn_pos is None:
            self._timer = self.spawn_delay
            return []

        kind = self._queue.pop(0)
        self._timer = self.spawn_delay
        return [EnemySpawn(kind=kind, pos=spawn_pos)]

    def remaining(self) -> int:
        return len(self._queue)

    def is_active(self) -> bool:
        return self._active

    def label(self) -> str:
        return self._wave_label

    def _find_spawn(self, grid: Grid) -> Optional[tuple[int, int]]:
        self._rng.shuffle(self.spawn_points)
        for pos in self.spawn_points:
            if grid.get_tile(pos) in PASSABLE_TILES:
                return pos
        return None
