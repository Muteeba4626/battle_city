"""Level management for Phase 1 (single placeholder level)."""
from __future__ import annotations

from battle_city.constants import TileType
from battle_city.core.grid import Grid
from battle_city.maps.csp_map_generator import CSPMapGenerator
from battle_city.maps.presets import DEFAULT_SPAWNS
from battle_city.settings import BOSS_PLAYER_SPAWN, GRID_HEIGHT, GRID_WIDTH, PLAYER_SPAWN
from battle_city.systems.base import Eagle


class LevelManager:
    """Provides grid layouts per level."""

    def __init__(self, use_random_maps: bool = True, boss_arena: bool = False) -> None:
        self.use_random_maps = use_random_maps
        self.boss_arena = boss_arena
        self.generator = CSPMapGenerator()
        self.enemy_spawns: list[tuple[int, int]] = []
        self.player_spawn: tuple[int, int] = (0, 0)

    def load_level(self, level_index: int) -> tuple[Grid, Eagle]:
        if self.boss_arena:
            layout, eagle_pos, player_spawn = self._build_boss_arena()
            self.player_spawn = player_spawn
        elif self.use_random_maps:
            map_data = self.generator.generate(level_index)
            layout = map_data.layout
            eagle_pos = map_data.eagle_pos
            self.enemy_spawns = map_data.enemy_spawns
            self.player_spawn = map_data.player_spawn
        else:
            layout, eagle_pos = self._build_default_layout()
            self.player_spawn = PLAYER_SPAWN
            self.enemy_spawns = DEFAULT_SPAWNS
        grid = Grid(GRID_WIDTH, GRID_HEIGHT)
        grid.load_layout(layout)
        return grid, Eagle(eagle_pos)

    def _build_default_layout(self) -> tuple[list[list[int]], tuple[int, int]]:
        """Create a simple map showing all tile types."""
        layout = [[TileType.EMPTY for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]

        # Border walls (steel) to frame the world.
        for x in range(GRID_WIDTH):
            layout[0][x] = TileType.STEEL
            layout[GRID_HEIGHT - 1][x] = TileType.STEEL
        for y in range(GRID_HEIGHT):
            layout[y][0] = TileType.STEEL
            layout[y][GRID_WIDTH - 1] = TileType.STEEL

        # Eagle/base near bottom-center.
        eagle_x, eagle_y = GRID_WIDTH // 2, GRID_HEIGHT - 2
        layout[eagle_y][eagle_x] = TileType.EAGLE

        # Brick ring around the Eagle for visual clarity.
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                layout[eagle_y + dy][eagle_x + dx] = TileType.BRICK

        # Water channel across the map.
        for x in range(4, GRID_WIDTH - 4):
            if x % 2 == 0:
                layout[8][x] = TileType.WATER

        # Forest patch.
        for y in range(14, 18):
            for x in range(3, 8):
                layout[y][x] = TileType.FOREST

        # Brick maze section.
        for x in range(10, 20):
            if x % 2 == 0:
                layout[12][x] = TileType.BRICK
                layout[16][x] = TileType.BRICK

        return layout, (eagle_x, eagle_y)

    def _build_boss_arena(self) -> tuple[list[list[int]], tuple[int, int], tuple[int, int]]:
        """Create a dedicated boss arena with steel cover and open lanes."""
        layout = [[TileType.EMPTY for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]

        # Border steel frame.
        for x in range(GRID_WIDTH):
            layout[0][x] = TileType.STEEL
            layout[GRID_HEIGHT - 1][x] = TileType.STEEL
        for y in range(GRID_HEIGHT):
            layout[y][0] = TileType.STEEL
            layout[y][GRID_WIDTH - 1] = TileType.STEEL

        # Eagle/base near bottom-center as a visual landmark.
        eagle_x, eagle_y = GRID_WIDTH // 2, GRID_HEIGHT - 2
        layout[eagle_y][eagle_x] = TileType.EAGLE

        # Steel cover pillars for tactical play.
        for y in range(5, 21):
            if y % 3 == 0:
                layout[y][6] = TileType.STEEL
                layout[y][GRID_WIDTH - 7] = TileType.STEEL

        for x in range(9, GRID_WIDTH - 9):
            if x % 4 == 0:
                layout[8][x] = TileType.STEEL
                layout[16][x] = TileType.STEEL

        # Small forest patches for visibility mind games.
        for y in range(10, 13):
            for x in range(2, 5):
                layout[y][x] = TileType.FOREST
            for x in range(GRID_WIDTH - 5, GRID_WIDTH - 2):
                layout[y][x] = TileType.FOREST

        return layout, (eagle_x, eagle_y), BOSS_PLAYER_SPAWN
