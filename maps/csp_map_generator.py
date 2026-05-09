"""CSP-based random map generator (backtracking + forward checking)."""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Dict, List, Optional, Tuple

from battle_city.constants import TileType
from battle_city.core.grid import Grid
from battle_city.maps.presets import EAGLE_POS, player_spawn, preset_for_level, scaled_wall_density
from battle_city.settings import GRID_HEIGHT, GRID_WIDTH
from battle_city.maps.validator import MapValidator

GridPos = Tuple[int, int]


@dataclass
class MapConfig:
    width: int
    height: int
    eagle_pos: GridPos
    player_spawn: GridPos
    enemy_spawns: List[GridPos]
    wall_density: float
    steel_density: float
    forest_density: float
    water_density: float
    min_spawn_distance: int = 10
    max_attempts: int = 6


@dataclass
class MapData:
    layout: List[List[int]]
    eagle_pos: GridPos
    enemy_spawns: List[GridPos]
    player_spawn: GridPos


class CSPMapGenerator:
    """Create playable maps using CSP constraints."""

    def __init__(self) -> None:
        self.validator = MapValidator()

    def generate(self, level_index: int, seed: Optional[int] = None) -> MapData:
        preset = preset_for_level(level_index)
        config = MapConfig(
            width=GRID_WIDTH,
            height=GRID_HEIGHT,
            eagle_pos=EAGLE_POS,
            player_spawn=player_spawn(),
            enemy_spawns=preset.enemy_spawns,
            wall_density=scaled_wall_density(preset, level_index),
            steel_density=preset.steel_density,
            forest_density=preset.forest_density,
            water_density=preset.water_density,
        )

        rng = random.Random(seed)

        for _ in range(config.max_attempts):
            layout = self._build_empty_layout(config)
            reserved = self._place_fixed_tiles(layout, config)
            cells = self._collect_fillable_cells(config, reserved)
            rng.shuffle(cells)

            counts = self._count_tiles(layout, config)
            limits = self._compute_limits(config)
            if self._backtrack(layout, cells, 0, counts, limits, config, rng):
                result = self.validator.validate(
                    layout,
                    config.eagle_pos,
                    config.player_spawn,
                    config.enemy_spawns,
                    config.wall_density,
                    config.min_spawn_distance,
                )
                if result.valid:
                    return MapData(layout, config.eagle_pos, config.enemy_spawns, config.player_spawn)

        # Fallback: simple safe layout if CSP fails.
        layout = self._fallback_layout(config)
        return MapData(layout, config.eagle_pos, config.enemy_spawns, config.player_spawn)

    def _build_empty_layout(self, config: MapConfig) -> List[List[int]]:
        return [[int(TileType.EMPTY) for _ in range(config.width)] for _ in range(config.height)]

    def _place_fixed_tiles(self, layout: List[List[int]], config: MapConfig) -> set[GridPos]:
        reserved: set[GridPos] = set()

        # Border steel.
        for x in range(config.width):
            layout[0][x] = int(TileType.STEEL)
            layout[config.height - 1][x] = int(TileType.STEEL)
            reserved.add((x, 0))
            reserved.add((x, config.height - 1))
        for y in range(config.height):
            layout[y][0] = int(TileType.STEEL)
            layout[y][config.width - 1] = int(TileType.STEEL)
            reserved.add((0, y))
            reserved.add((config.width - 1, y))

        # Eagle base and protective ring.
        ex, ey = config.eagle_pos
        layout[ey][ex] = int(TileType.EAGLE)
        reserved.add((ex, ey))

        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                pos = (ex + dx, ey + dy)
                if 0 <= pos[0] < config.width and 0 <= pos[1] < config.height:
                    layout[pos[1]][pos[0]] = int(TileType.BRICK)
                    reserved.add(pos)

        # Keep spawns and player start empty.
        reserved.add(config.player_spawn)
        for spawn in config.enemy_spawns:
            reserved.add(spawn)

        return reserved

    def _collect_fillable_cells(self, config: MapConfig, reserved: set[GridPos]) -> List[GridPos]:
        cells: List[GridPos] = []
        for y in range(1, config.height - 1):
            for x in range(1, config.width - 1):
                if (x, y) not in reserved:
                    cells.append((x, y))
        return cells

    def _compute_limits(self, config: MapConfig) -> Dict[str, int]:
        interior_cells = (config.width - 2) * (config.height - 2)
        max_wall = int(interior_cells * config.wall_density)
        max_steel = int(interior_cells * config.steel_density)
        max_forest = int(interior_cells * config.forest_density)
        max_water = int(interior_cells * config.water_density)
        return {"wall": max_wall, "steel": max_steel, "forest": max_forest, "water": max_water}

    def _count_tiles(self, layout: List[List[int]], config: MapConfig) -> Dict[str, int]:
        counts = {"wall": 0, "steel": 0, "forest": 0, "water": 0}
        for y in range(1, config.height - 1):
            for x in range(1, config.width - 1):
                tile = TileType(layout[y][x])
                if tile in (TileType.BRICK, TileType.STEEL):
                    counts["wall"] += 1
                if tile == TileType.STEEL:
                    counts["steel"] += 1
                if tile == TileType.FOREST:
                    counts["forest"] += 1
                if tile == TileType.WATER:
                    counts["water"] += 1
        return counts

    def _backtrack(
        self,
        layout: List[List[int]],
        cells: List[GridPos],
        index: int,
        counts: Dict[str, int],
        limits: Dict[str, int],
        config: MapConfig,
        rng: random.Random,
    ) -> bool:
        if index >= len(cells):
            return True

        x, y = cells[index]
        domain = self._domain_for_cell(counts, limits)
        rng.shuffle(domain)

        for tile in domain:
            if not self._place_tile(layout, (x, y), tile, counts, limits):
                continue

            # Forward checking: ensure paths still possible after blocking tiles.
            if tile in (TileType.STEEL, TileType.WATER):
                if not self._potential_paths_ok(layout, config):
                    self._remove_tile(layout, (x, y), tile, counts)
                    continue

            if self._backtrack(layout, cells, index + 1, counts, limits, config, rng):
                return True

            self._remove_tile(layout, (x, y), tile, counts)

        return False

    def _domain_for_cell(self, counts: Dict[str, int], limits: Dict[str, int]) -> List[TileType]:
        domain = [TileType.EMPTY]
        if counts["wall"] < limits["wall"]:
            domain.append(TileType.BRICK)
        if counts["wall"] < limits["wall"] and counts["steel"] < limits["steel"]:
            domain.append(TileType.STEEL)
        if counts["forest"] < limits["forest"]:
            domain.append(TileType.FOREST)
        if counts["water"] < limits["water"]:
            domain.append(TileType.WATER)
        return domain

    def _place_tile(
        self,
        layout: List[List[int]],
        pos: GridPos,
        tile: TileType,
        counts: Dict[str, int],
        limits: Dict[str, int],
    ) -> bool:
        if tile == TileType.BRICK:
            if counts["wall"] + 1 > limits["wall"]:
                return False
            counts["wall"] += 1
        elif tile == TileType.STEEL:
            if counts["wall"] + 1 > limits["wall"] or counts["steel"] + 1 > limits["steel"]:
                return False
            counts["wall"] += 1
            counts["steel"] += 1
        elif tile == TileType.FOREST:
            if counts["forest"] + 1 > limits["forest"]:
                return False
            counts["forest"] += 1
        elif tile == TileType.WATER:
            if counts["water"] + 1 > limits["water"]:
                return False
            counts["water"] += 1

        layout[pos[1]][pos[0]] = int(tile)
        return True

    def _remove_tile(
        self,
        layout: List[List[int]],
        pos: GridPos,
        tile: TileType,
        counts: Dict[str, int],
    ) -> None:
        layout[pos[1]][pos[0]] = int(TileType.EMPTY)
        if tile == TileType.BRICK:
            counts["wall"] -= 1
        elif tile == TileType.STEEL:
            counts["wall"] -= 1
            counts["steel"] -= 1
        elif tile == TileType.FOREST:
            counts["forest"] -= 1
        elif tile == TileType.WATER:
            counts["water"] -= 1

    def _potential_paths_ok(self, layout: List[List[int]], config: MapConfig) -> bool:
        grid = Grid(config.width, config.height)
        grid.load_layout(layout)
        blocked = {TileType.STEEL, TileType.WATER}
        for spawn in config.enemy_spawns:
            if not self._bfs_possible(grid, spawn, config.eagle_pos, blocked):
                return False
        return True

    def _bfs_possible(self, grid: Grid, start: GridPos, goal: GridPos, blocked: set[TileType]) -> bool:
        if start == goal:
            return True
        queue = [start]
        visited = {start}
        while queue:
            current = queue.pop(0)
            if current == goal:
                return True
            for nx, ny in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                pos = (current[0] + nx, current[1] + ny)
                if not grid.in_bounds(pos):
                    continue
                if pos in visited:
                    continue
                if grid.get_tile(pos) in blocked:
                    continue
                visited.add(pos)
                queue.append(pos)
        return False

    def _fallback_layout(self, config: MapConfig) -> List[List[int]]:
        layout = self._build_empty_layout(config)
        self._place_fixed_tiles(layout, config)
        return layout
