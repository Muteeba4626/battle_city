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
        """Create a dedicated 12x12 boss arena centered on the 26x26 grid.

        The outer 26x26 grid is filled with impenetrable steel so only the
        inner 12x12 region is playable.  Inside the arena there are steel
        pillars for cover, a tiny water patch, and forest for partial
        visibility — matching the spec's 'small arena: mixed terrain'.
        """
        # Fill everything with steel first.
        layout = [[int(TileType.STEEL) for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]

        # 12x12 arena centered on the 26x26 grid.
        ARENA_SIZE = 12
        arena_left   = (GRID_WIDTH  - ARENA_SIZE) // 2   # 7
        arena_top    = (GRID_HEIGHT - ARENA_SIZE) // 2   # 7
        arena_right  = arena_left + ARENA_SIZE            # 19
        arena_bottom = arena_top  + ARENA_SIZE            # 19

        # Clear the interior to empty (playable space).
        for y in range(arena_top, arena_bottom):
            for x in range(arena_left, arena_right):
                layout[y][x] = int(TileType.EMPTY)

        # Surround the arena with a steel border ring.
        for x in range(arena_left, arena_right):
            layout[arena_top][x]        = int(TileType.STEEL)
            layout[arena_bottom - 1][x] = int(TileType.STEEL)
        for y in range(arena_top, arena_bottom):
            layout[y][arena_left]      = int(TileType.STEEL)
            layout[y][arena_right - 1] = int(TileType.STEEL)

        # Eagle near bottom-center of the arena.
        eagle_x = (arena_left + arena_right) // 2   # 13
        eagle_y = arena_bottom - 2                   # 17
        layout[eagle_y][eagle_x] = int(TileType.EAGLE)

        # Steel cover pillars inside the arena.
        pillars = [
            (arena_left + 2, arena_top + 2),
            (arena_right - 3, arena_top + 2),
            (arena_left + 2, arena_bottom - 4),
            (arena_right - 3, arena_bottom - 4),
            (eagle_x - 2, arena_top + 5),
            (eagle_x + 2, arena_top + 5),
        ]
        for px, py in pillars:
            if arena_top < py < arena_bottom - 1 and arena_left < px < arena_right - 1:
                layout[py][px] = int(TileType.STEEL)

        # Small water patch in the mid-top area.
        water_y = arena_top + 3
        for x in range(eagle_x - 1, eagle_x + 2):
            if arena_left < x < arena_right - 1:
                layout[water_y][x] = int(TileType.WATER)

        # Forest patches on the flanks.
        for y in range(arena_top + 4, arena_top + 7):
            lx = arena_left + 1
            rx = arena_right - 2
            if arena_left < lx < arena_right - 1:
                layout[y][lx] = int(TileType.FOREST)
            if arena_left < rx < arena_right - 1:
                layout[y][rx] = int(TileType.FOREST)

        # Boss spawns at the top of the arena; player at the bottom.
        boss_spawn   = (eagle_x, arena_top  + 1)
        player_spawn = (eagle_x, arena_bottom - 3)

        return layout, (eagle_x, eagle_y), player_spawn
