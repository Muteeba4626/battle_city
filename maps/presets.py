"""Preset configs and difficulty scaling for CSP map generation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from battle_city.settings import GRID_HEIGHT, GRID_WIDTH, PLAYER_SPAWN

GridPos = Tuple[int, int]


@dataclass(frozen=True)
class MapPreset:
    name: str
    base_wall_density: float
    wall_growth: float
    steel_density: float
    forest_density: float
    water_density: float
    enemy_spawns: List[GridPos]


EAGLE_POS: GridPos = (GRID_WIDTH // 2, GRID_HEIGHT - 2)
DEFAULT_SPAWNS: List[GridPos] = [(2, 2), (GRID_WIDTH // 2, 2), (GRID_WIDTH - 3, 2)]

EASY = MapPreset(
    name="easy",
    base_wall_density=0.22,
    wall_growth=0.01,
    steel_density=0.05,
    forest_density=0.10,
    water_density=0.06,
    enemy_spawns=DEFAULT_SPAWNS,
)

MEDIUM = MapPreset(
    name="medium",
    base_wall_density=0.28,
    wall_growth=0.015,
    steel_density=0.07,
    forest_density=0.08,
    water_density=0.08,
    enemy_spawns=DEFAULT_SPAWNS,
)

HARD = MapPreset(
    name="hard",
    base_wall_density=0.34,
    wall_growth=0.02,
    steel_density=0.10,
    forest_density=0.06,
    water_density=0.10,
    enemy_spawns=DEFAULT_SPAWNS,
)


def preset_for_level(level_index: int) -> MapPreset:
    """Pick a base preset by level index."""
    if level_index <= 0:
        return EASY
    if level_index == 1:
        return MEDIUM
    return HARD


def scaled_wall_density(preset: MapPreset, level_index: int) -> float:
    """Increase wall density gently as levels increase (cap at 40%)."""
    growth = max(0, level_index) * preset.wall_growth
    return min(0.40, preset.base_wall_density + growth)


def player_spawn() -> GridPos:
    return PLAYER_SPAWN
