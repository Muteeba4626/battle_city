"""Map validator for CSP-generated layouts."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from battle_city.core.grid import Grid
from battle_city.maps.constraints import (
    eagle_has_wall_ring,
    spawns_far_from_player,
    spawns_reachable,
    wall_density_ok,
    water_does_not_block_only_path,
)

GridPos = Tuple[int, int]


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    reason: str = ""


class MapValidator:
    """Runs all constraints on a layout."""

    def validate(
        self,
        layout: List[List[int]],
        eagle_pos: GridPos,
        player_spawn: GridPos,
        enemy_spawns: List[GridPos],
        max_wall_density: float,
        min_spawn_distance: int,
    ) -> ValidationResult:
        grid = Grid(len(layout[0]), len(layout))
        grid.load_layout(layout)

        if not eagle_has_wall_ring(grid, eagle_pos):
            return ValidationResult(False, "Eagle missing wall ring.")
        if not spawns_far_from_player(enemy_spawns, player_spawn, min_spawn_distance):
            return ValidationResult(False, "Spawn too close to player.")
        if not wall_density_ok(grid, max_wall_density):
            return ValidationResult(False, "Wall density too high.")
        if not spawns_reachable(grid, enemy_spawns, eagle_pos):
            return ValidationResult(False, "Spawn cannot reach Eagle.")
        if not water_does_not_block_only_path(grid, enemy_spawns, eagle_pos):
            return ValidationResult(False, "Water blocks the only path.")

        return ValidationResult(True, "")
