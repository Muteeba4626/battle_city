"""Rendering system for tiles and basic debug overlays."""
from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Optional, Tuple

import pygame

from battle_city.constants import TileType
from battle_city.core.grid import Grid
from battle_city.core.state_manager import StateManager
from battle_city.settings import (
    AI_TEXT_COLOR,
    ARMOR_TANK_ACCENT,
    ARMOR_TANK_COLOR,
    ARMOR_TANK_HURT,
    ASTAR_PATH_COLOR,
    ASTAR_PATH_NODE,
    BASIC_TANK_ACCENT,
    BASIC_TANK_COLOR,
    BFS_PATH_COLOR,
    BFS_PATH_NODE,
    BOSS_ACCENT,
    BOSS_ARENA_GLOW,
    BOSS_COLOR,
    BOSS_DECISION_COLOR,
    BOSS_HURT,
    BULLET_COLOR,
    BULLET_TRAIL_COLOR,
    COLOR_MUTED,
    COLOR_PANEL,
    COLOR_PANEL_BORDER,
    COLOR_TEXT,
    ENEMY_INDICATOR,
    FAST_TANK_ACCENT,
    FAST_TANK_COLOR,
    FAST_TANK_LABEL,
    FAST_TANK_TRAIL,
    EAGLE_DESTROYED_COLOR,
    EXPLOSION_COLOR,
    EXPLOSION_OUTLINE,
    PLAYER_ACCENT,
    PLAYER_COLOR,
)
from battle_city.systems.base import Eagle
from battle_city.systems.bullets import BulletManager
from battle_city.systems.effects import ExplosionManager
from battle_city.tanks.armor_tank import ArmorTank
from battle_city.tanks.basic_tank import BasicTank
from battle_city.tanks.boss_tank import BossTank
from battle_city.tanks.fast_tank import FastTank
from battle_city.tanks.player_tank import PlayerTank
from battle_city.tanks.power_tank import PowerTank
from battle_city.ui.hud import HUD, HUDData
from battle_city.settings import (
    COLOR_BG,
    COLOR_GRID_LINE,
    GRID_HEIGHT,
    GRID_WIDTH,
    SHOW_GRID_LINES,
    TILE_COLORS,
    TILE_SIZE,
    WINDOW_PADDING,
)
from battle_city.utils.helpers import clamp


@dataclass
class Camera:
    viewport_size: Tuple[int, int]
    world_size: Tuple[int, int]
    offset: Tuple[int, int] = (0, 0)

    def center_world(self) -> None:
        """Center the world inside the viewport."""
        vx, vy = self.viewport_size
        wx, wy = self.world_size
        ox = clamp((vx - wx) // 2, 0, vx)
        oy = clamp((vy - wy) // 2, 0, vy)
        self.offset = (ox, oy)

    def apply(self, rect: pygame.Rect) -> pygame.Rect:
        """Apply camera offset to a rect."""
        ox, oy = self.offset
        return rect.move(ox, oy)


class Renderer:
    """Draws the grid and debug overlays."""

    def __init__(self, screen: pygame.Surface, grid: Grid, state: StateManager) -> None:
        self.screen = screen
        self.grid = grid
        self.state = state
        self.hud = HUD()
        self.ai_font = pygame.font.Font(None, 20)
        self.debug_font = pygame.font.Font(None, 16)
        self.coord_cache: dict[tuple[int, int], pygame.Surface] = {}
        self.base_offset = (0, 0)
        self.shake_timer = 0.0
        self.shake_strength = 0.0

        world_width = GRID_WIDTH * TILE_SIZE
        world_height = GRID_HEIGHT * TILE_SIZE
        self.camera = Camera(screen.get_size(), (world_width, world_height))
        self.camera.center_world()
        self.base_offset = self.camera.offset

    def draw(
        self,
        player: Optional[PlayerTank] = None,
        bullets: Optional[BulletManager] = None,
        eagle: Optional[Eagle] = None,
        effects: Optional[ExplosionManager] = None,
        basic_tanks: Optional[list[BasicTank]] = None,
        armor_tanks: Optional[list[ArmorTank]] = None,
        fast_tanks: Optional[list[FastTank]] = None,
        boss: Optional[BossTank] = None,
        hud_data: Optional["HUDData"] = None,
        power_tanks: Optional[list[PowerTank]] = None,
    ) -> None:
        self._apply_screen_shake()
        self.screen.fill(COLOR_BG)
        self._draw_tiles()
        if boss is not None:
            self._draw_boss_arena_effect()
        if self.state.show_bfs_path and basic_tanks is not None:
            self._draw_bfs_paths(basic_tanks)
        if self.state.show_astar_path and armor_tanks is not None:
            self._draw_astar_paths(armor_tanks)
        if self.state.show_greedy_heuristic and eagle is not None:
            self._draw_greedy_heuristic(eagle)
        if bullets is not None:
            self._draw_bullets(bullets)
        if player is not None:
            self._draw_player(player)
        if basic_tanks is not None:
            self._draw_basic_tanks(basic_tanks)
        if fast_tanks is not None:
            self._draw_fast_tanks(fast_tanks)
        if armor_tanks is not None:
            self._draw_armor_tanks(armor_tanks)
        if power_tanks is not None:
            self._draw_power_tanks(power_tanks)
        if boss is not None:
            self._draw_boss_tank(boss)
            if self.state.show_ai_state:
                self._draw_boss_decision(boss)
        if self.state.show_ai_state:
            if basic_tanks is not None:
                self._draw_ai_states(basic_tanks)
            if fast_tanks is not None:
                self._draw_fast_ai_states(fast_tanks)
            if armor_tanks is not None:
                self._draw_armor_ai_states(armor_tanks)
            if power_tanks is not None:
                self._draw_power_ai_states(power_tanks)
            if boss is not None:
                self._draw_boss_ai_state(boss)
            self._draw_algorithm_panel(basic_tanks, fast_tanks, armor_tanks, boss, power_tanks)
        if eagle is not None and not eagle.alive:
            self._draw_destroyed_eagle(eagle)
        if effects is not None:
            self._draw_explosions(effects)
        if self.state.show_collision_debug and bullets is not None:
            self._draw_collision_debug(player, basic_tanks, fast_tanks, armor_tanks, boss, bullets)
        if self.state.show_grid and SHOW_GRID_LINES:
            self._draw_grid_lines()
        if self.state.show_tile_coords:
            self._draw_tile_coords()
        if player is not None:
            self.hud.draw(self.screen, player, boss, self.grid, basic_tanks, fast_tanks, armor_tanks, hud_data, power_tanks)
        if self.state.show_performance:
            self._draw_performance_panel()
        self._draw_state_overlays()
        pygame.display.flip()

    def update_shake(self, dt: float) -> None:
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        if self.shake_timer == 0:
            self.shake_strength = 0.0

    def shake(self, strength: float, duration: float = 0.15) -> None:
        self.shake_strength = max(self.shake_strength, strength)
        self.shake_timer = max(self.shake_timer, duration)

    def _apply_screen_shake(self) -> None:
        if self.shake_timer <= 0:
            self.camera.offset = self.base_offset
            return
        jitter = self.shake_strength
        dx = random.uniform(-jitter, jitter)
        dy = random.uniform(-jitter, jitter)
        self.camera.offset = (int(self.base_offset[0] + dx), int(self.base_offset[1] + dy))

    def _draw_tiles(self) -> None:
        time_ms = pygame.time.get_ticks()
        for (x, y), tile in self.grid.iter_tiles():
            rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            rect = self.camera.apply(rect)
            self._draw_tile(rect, tile, time_ms)

    def _draw_tile(self, rect: pygame.Rect, tile: TileType, time_ms: int) -> None:
        color = TILE_COLORS[tile]
        if tile == TileType.WATER:
            # Subtle wave animation by modulating blue channel.
            wave = 15 if (time_ms // 400) % 2 == 0 else -10
            color = (color[0], color[1], clamp(color[2] + wave, 0, 255))
        pygame.draw.rect(self.screen, color, rect)

        # Simple texture hints for clarity.
        if tile == TileType.BRICK:
            self._draw_brick_pattern(rect)
        elif tile == TileType.STEEL:
            pygame.draw.rect(self.screen, (210, 210, 230), rect, 2)
        elif tile == TileType.FOREST:
            pygame.draw.circle(
                self.screen,
                (20, 100, 40),
                rect.center,
                max(2, TILE_SIZE // 5),
            )

    def _draw_player(self, player: PlayerTank) -> None:
        base_surface = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        body_rect = base_surface.get_rect().inflate(-6, -6)
        pygame.draw.rect(base_surface, PLAYER_COLOR, body_rect, border_radius=4)
        pygame.draw.rect(base_surface, PLAYER_ACCENT, body_rect, 2, border_radius=4)

        turret_width = max(4, TILE_SIZE // 6)
        turret_rect = pygame.Rect(
            body_rect.centerx - turret_width // 2,
            body_rect.top - 2,
            turret_width,
            body_rect.height // 2,
        )
        pygame.draw.rect(base_surface, PLAYER_ACCENT, turret_rect, border_radius=2)

        angle = player.facing_angle
        if self.grid.get_tile(player.grid_pos) == TileType.FOREST:
            base_surface.set_alpha(120)

        rotated = pygame.transform.rotate(base_surface, angle)

        recoil = player.recoil_offset()
        center_x = player.pixel_pos.x + TILE_SIZE / 2 + recoil.x
        center_y = player.pixel_pos.y + TILE_SIZE / 2 + recoil.y
        screen_center = (center_x + self.camera.offset[0], center_y + self.camera.offset[1])

        rect = rotated.get_rect(center=screen_center)
        self.screen.blit(rotated, rect)

    def _draw_bullets(self, bullets: BulletManager) -> None:
        for bullet in bullets.iter_bullets():
            pos_x = bullet.pos.x + self.camera.offset[0]
            pos_y = bullet.pos.y + self.camera.offset[1]
            self._draw_glow((pos_x, pos_y), bullet.radius * 3, BULLET_COLOR)
            pygame.draw.circle(self.screen, BULLET_COLOR, (pos_x, pos_y), bullet.radius)

            tail_x = pos_x - bullet.direction[0] * bullet.radius * 2
            tail_y = pos_y - bullet.direction[1] * bullet.radius * 2
            pygame.draw.line(
                self.screen,
                BULLET_TRAIL_COLOR,
                (pos_x, pos_y),
                (tail_x, tail_y),
                2,
            )

    def _draw_glow(self, pos: tuple[float, float], radius: float, color: tuple[int, int, int]) -> None:
        size = int(radius * 2 + 4)
        glow = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*color, 90), (size // 2, size // 2), int(radius))
        self.screen.blit(glow, (pos[0] - size / 2, pos[1] - size / 2))

    def _draw_basic_tanks(self, tanks: list[BasicTank]) -> None:
        for tank in tanks:
            base_surface = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            body_rect = base_surface.get_rect().inflate(-6, -6)
            pygame.draw.rect(base_surface, BASIC_TANK_COLOR, body_rect, border_radius=4)
            pygame.draw.rect(base_surface, BASIC_TANK_ACCENT, body_rect, 2, border_radius=4)

            turret_width = max(4, TILE_SIZE // 6)
            turret_rect = pygame.Rect(
                body_rect.centerx - turret_width // 2,
                body_rect.top - 2,
                turret_width,
                body_rect.height // 2,
            )
            pygame.draw.rect(base_surface, BASIC_TANK_ACCENT, turret_rect, border_radius=2)

            rotated = pygame.transform.rotate(base_surface, tank.facing_angle)
            recoil = tank.recoil_offset()
            center_x = tank.pixel_pos.x + TILE_SIZE / 2 + recoil.x
            center_y = tank.pixel_pos.y + TILE_SIZE / 2 + recoil.y
            screen_center = (center_x + self.camera.offset[0], center_y + self.camera.offset[1])
            rect = rotated.get_rect(center=screen_center)
            self.screen.blit(rotated, rect)
            self._draw_enemy_indicator(screen_center)
            self._draw_health_bar(screen_center, tank.health.hp / max(1, tank.health.max_hp), BASIC_TANK_COLOR)
            self._draw_enemy_label("BFS", screen_center, BASIC_TANK_COLOR)

    def _draw_fast_tanks(self, tanks: list[FastTank]) -> None:
        for tank in tanks:
            base_surface = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            body_rect = base_surface.get_rect().inflate(-6, -6)
            pygame.draw.rect(base_surface, FAST_TANK_COLOR, body_rect, border_radius=4)
            pygame.draw.rect(base_surface, FAST_TANK_ACCENT, body_rect, 2, border_radius=4)

            turret_width = max(4, TILE_SIZE // 6)
            turret_rect = pygame.Rect(
                body_rect.centerx - turret_width // 2,
                body_rect.top - 2,
                turret_width,
                body_rect.height // 2,
            )
            pygame.draw.rect(base_surface, FAST_TANK_ACCENT, turret_rect, border_radius=2)

            rotated = pygame.transform.rotate(base_surface, tank.facing_angle)
            recoil = tank.recoil_offset()
            center_x = tank.pixel_pos.x + TILE_SIZE / 2 + recoil.x
            center_y = tank.pixel_pos.y + TILE_SIZE / 2 + recoil.y
            screen_center = (center_x + self.camera.offset[0], center_y + self.camera.offset[1])
            rect = rotated.get_rect(center=screen_center)
            self.screen.blit(rotated, rect)
            self._draw_fast_trail(screen_center, tank.direction)
            self._draw_enemy_indicator(screen_center)
            self._draw_health_bar(screen_center, tank.health.hp / max(1, tank.health.max_hp), FAST_TANK_COLOR)
            self._draw_enemy_label("Greedy", screen_center, FAST_TANK_LABEL)

    def _draw_armor_tanks(self, tanks: list[ArmorTank]) -> None:
        for tank in tanks:
            base_surface = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            body_rect = base_surface.get_rect().inflate(-4, -4)
            body_color = ARMOR_TANK_HURT if tank.hurt_timer > 0 else ARMOR_TANK_COLOR
            pygame.draw.rect(base_surface, body_color, body_rect, border_radius=4)
            pygame.draw.rect(base_surface, ARMOR_TANK_ACCENT, body_rect, 2, border_radius=4)

            turret_width = max(4, TILE_SIZE // 6)
            turret_rect = pygame.Rect(
                body_rect.centerx - turret_width // 2,
                body_rect.top - 2,
                turret_width,
                body_rect.height // 2,
            )
            pygame.draw.rect(base_surface, ARMOR_TANK_ACCENT, turret_rect, border_radius=2)

            rotated = pygame.transform.rotate(base_surface, tank.facing_angle)
            recoil = tank.recoil_offset()
            center_x = tank.pixel_pos.x + TILE_SIZE / 2 + recoil.x
            center_y = tank.pixel_pos.y + TILE_SIZE / 2 + recoil.y
            screen_center = (center_x + self.camera.offset[0], center_y + self.camera.offset[1])
            rect = rotated.get_rect(center=screen_center)
            self.screen.blit(rotated, rect)
            self._draw_enemy_indicator(screen_center)
            self._draw_health_bar(screen_center, tank.health.hp / max(1, tank.health.max_hp), ARMOR_TANK_COLOR)
            self._draw_enemy_label("A*", screen_center, ARMOR_TANK_COLOR)

    def _draw_power_tanks(self, tanks: list[PowerTank]) -> None:
        from battle_city.settings import POWER_TANK_COLOR, POWER_TANK_ACCENT, POWER_TANK_HURT
        for tank in tanks:
            base_surface = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            body_rect = base_surface.get_rect().inflate(-5, -5)
            body_color = POWER_TANK_HURT if tank.hurt_timer > 0 else POWER_TANK_COLOR
            pygame.draw.rect(base_surface, body_color, body_rect, border_radius=4)
            pygame.draw.rect(base_surface, POWER_TANK_ACCENT, body_rect, 2, border_radius=4)

            # Slightly wider turret to visually distinguish from Armor
            turret_width = max(5, TILE_SIZE // 5)
            turret_rect = pygame.Rect(
                body_rect.centerx - turret_width // 2,
                body_rect.top - 2,
                turret_width,
                body_rect.height // 2,
            )
            pygame.draw.rect(base_surface, POWER_TANK_ACCENT, turret_rect, border_radius=2)

            rotated = pygame.transform.rotate(base_surface, tank.facing_angle)
            recoil = tank.recoil_offset()
            center_x = tank.pixel_pos.x + TILE_SIZE / 2 + recoil.x
            center_y = tank.pixel_pos.y + TILE_SIZE / 2 + recoil.y
            screen_center = (center_x + self.camera.offset[0], center_y + self.camera.offset[1])
            rect = rotated.get_rect(center=screen_center)
            self.screen.blit(rotated, rect)
            self._draw_enemy_indicator(screen_center)
            self._draw_health_bar(screen_center, tank.health.hp / max(1, tank.health.max_hp), POWER_TANK_COLOR)
            self._draw_enemy_label("Util", screen_center, POWER_TANK_COLOR)

    def _draw_boss_tank(self, boss: BossTank) -> None:
        base_surface = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        body_rect = base_surface.get_rect().inflate(-2, -2)
        body_color = BOSS_HURT if boss.hurt_timer > 0 else BOSS_COLOR
        pygame.draw.rect(base_surface, body_color, body_rect, border_radius=5)
        pygame.draw.rect(base_surface, BOSS_ACCENT, body_rect, 2, border_radius=5)

        turret_width = max(5, TILE_SIZE // 5)
        turret_rect = pygame.Rect(
            body_rect.centerx - turret_width // 2,
            body_rect.top - 2,
            turret_width,
            body_rect.height // 2,
        )
        pygame.draw.rect(base_surface, BOSS_ACCENT, turret_rect, border_radius=2)

        rotated = pygame.transform.rotate(base_surface, boss.facing_angle)
        recoil = boss.recoil_offset()
        center_x = boss.pixel_pos.x + TILE_SIZE / 2 + recoil.x
        center_y = boss.pixel_pos.y + TILE_SIZE / 2 + recoil.y
        screen_center = (center_x + self.camera.offset[0], center_y + self.camera.offset[1])
        rect = rotated.get_rect(center=screen_center)
        self.screen.blit(rotated, rect)
        self._draw_enemy_indicator(screen_center)
        self._draw_enemy_label("Boss", screen_center, BOSS_COLOR)

    def _draw_enemy_indicator(self, screen_center: Tuple[float, float]) -> None:
        x, y = screen_center
        points = [(x, y - 16), (x - 5, y - 8), (x + 5, y - 8)]
        pygame.draw.polygon(self.screen, ENEMY_INDICATOR, points)

    def _draw_enemy_label(self, text: str, screen_center: Tuple[float, float], color: tuple[int, int, int]) -> None:
        label = self.debug_font.render(text, True, color)
        x, y = screen_center
        self.screen.blit(label, (x - label.get_width() / 2, y - 30))

    def _draw_health_bar(self, screen_center: Tuple[float, float], ratio: float, color: tuple[int, int, int]) -> None:
        width = 26
        height = 4
        x = screen_center[0] - width / 2
        y = screen_center[1] - 22
        bg_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, bg_rect, border_radius=2)
        fill_rect = pygame.Rect(x, y, int(width * ratio), height)
        pygame.draw.rect(self.screen, color, fill_rect, border_radius=2)

    def _draw_fast_trail(self, screen_center: Tuple[float, float], direction: tuple[int, int]) -> None:
        dx, dy = direction
        tail = (screen_center[0] - dx * 12, screen_center[1] - dy * 12)
        pygame.draw.line(self.screen, FAST_TANK_TRAIL, screen_center, tail, 3)

    def _draw_bfs_paths(self, tanks: list[BasicTank]) -> None:
        for tank in tanks:
            if len(tank.path) < 2:
                continue
            points = []
            for x, y in tank.path:
                px = x * TILE_SIZE + TILE_SIZE / 2 + self.camera.offset[0]
                py = y * TILE_SIZE + TILE_SIZE / 2 + self.camera.offset[1]
                points.append((px, py))

            pygame.draw.lines(self.screen, BFS_PATH_COLOR, False, points, 2)
            for point in points:
                pygame.draw.circle(self.screen, BFS_PATH_NODE, point, 3)

    def _draw_astar_paths(self, tanks: list[ArmorTank]) -> None:
        for tank in tanks:
            if len(tank.path) < 2:
                continue
            points = []
            for x, y in tank.path:
                px = x * TILE_SIZE + TILE_SIZE / 2 + self.camera.offset[0]
                py = y * TILE_SIZE + TILE_SIZE / 2 + self.camera.offset[1]
                points.append((px, py))

            pygame.draw.lines(self.screen, ASTAR_PATH_COLOR, False, points, 2)
            for point in points:
                pygame.draw.circle(self.screen, ASTAR_PATH_NODE, point, 3)

    def _draw_ai_states(self, tanks: list[BasicTank]) -> None:
        for tank in tanks:
            label = self.ai_font.render(f"BFS: {tank.state}", True, AI_TEXT_COLOR)
            x = tank.pixel_pos.x + self.camera.offset[0]
            y = tank.pixel_pos.y + self.camera.offset[1] - 18
            self.screen.blit(label, (x, y))

    def _draw_fast_ai_states(self, tanks: list[FastTank]) -> None:
        for tank in tanks:
            label = self.ai_font.render(f"Greedy: {tank.state}", True, AI_TEXT_COLOR)
            x = tank.pixel_pos.x + self.camera.offset[0]
            y = tank.pixel_pos.y + self.camera.offset[1] - 18
            self.screen.blit(label, (x, y))

    def _draw_armor_ai_states(self, tanks: list[ArmorTank]) -> None:
        for tank in tanks:
            label = self.ai_font.render(f"A*: {tank.state}", True, AI_TEXT_COLOR)
            x = tank.pixel_pos.x + self.camera.offset[0]
            y = tank.pixel_pos.y + self.camera.offset[1] - 18
            self.screen.blit(label, (x, y))

    def _draw_power_ai_states(self, tanks: list[PowerTank]) -> None:
        from battle_city.settings import POWER_TANK_COLOR
        for tank in tanks:
            label = self.ai_font.render(f"Util: {tank.state}", True, POWER_TANK_COLOR)
            x = tank.pixel_pos.x + self.camera.offset[0]
            y = tank.pixel_pos.y + self.camera.offset[1] - 18
            self.screen.blit(label, (x, y))

    def _draw_boss_ai_state(self, boss: BossTank) -> None:
        if self.state.show_minimax_stats:
            text = f"Boss {boss.state}  d{boss.last_depth}  n{boss.last_nodes} p{boss.last_prunes}"
        else:
            text = f"Boss {boss.state}"
        label = self.ai_font.render(text, True, AI_TEXT_COLOR)
        x = boss.pixel_pos.x + self.camera.offset[0]
        y = boss.pixel_pos.y + self.camera.offset[1] - 20
        self.screen.blit(label, (x, y))

    def _draw_boss_decision(self, boss: BossTank) -> None:
        if boss.last_target is None:
            return
        tx, ty = boss.last_target
        center = (
            tx * TILE_SIZE + TILE_SIZE / 2 + self.camera.offset[0],
            ty * TILE_SIZE + TILE_SIZE / 2 + self.camera.offset[1],
        )
        pygame.draw.circle(self.screen, BOSS_DECISION_COLOR, center, 5, 2)
        start = (
            boss.center.x + self.camera.offset[0],
            boss.center.y + self.camera.offset[1],
        )
        pygame.draw.line(self.screen, BOSS_DECISION_COLOR, start, center, 1)

    def _draw_boss_arena_effect(self) -> None:
        time_ms = pygame.time.get_ticks()
        pulse = 25 if (time_ms // 350) % 2 == 0 else -10
        color = (
            clamp(BOSS_ARENA_GLOW[0] + pulse, 0, 255),
            clamp(BOSS_ARENA_GLOW[1] + pulse, 0, 255),
            clamp(BOSS_ARENA_GLOW[2] + pulse, 0, 255),
        )
        rect = pygame.Rect(
            self.camera.offset[0],
            self.camera.offset[1],
            GRID_WIDTH * TILE_SIZE,
            GRID_HEIGHT * TILE_SIZE,
        )
        pygame.draw.rect(self.screen, color, rect, 3)

    def _draw_greedy_heuristic(self, eagle: Eagle) -> None:
        """Show Manhattan distance values (Greedy heuristic) near the Eagle."""
        ex, ey = eagle.grid_pos
        radius = 5
        for y in range(max(0, ey - radius), min(self.grid.height, ey + radius + 1)):
            for x in range(max(0, ex - radius), min(self.grid.width, ex + radius + 1)):
                distance = abs(x - ex) + abs(y - ey)
                label = self.debug_font.render(str(distance), True, COLOR_MUTED)
                pos = (
                    x * TILE_SIZE + 2 + self.camera.offset[0],
                    y * TILE_SIZE + 2 + self.camera.offset[1],
                )
                self.screen.blit(label, pos)

    def _draw_tile_coords(self) -> None:
        for (x, y), _ in self.grid.iter_tiles():
            if (x + y) % 3 != 0:
                continue
            label = self._coord_label(x, y)
            pos = (
                x * TILE_SIZE + 2 + self.camera.offset[0],
                y * TILE_SIZE + 2 + self.camera.offset[1],
            )
            self.screen.blit(label, pos)

    def _coord_label(self, x: int, y: int) -> pygame.Surface:
        key = (x, y)
        if key not in self.coord_cache:
            text = f"{x},{y}"
            self.coord_cache[key] = self.debug_font.render(text, True, COLOR_MUTED)
        return self.coord_cache[key]

    def _draw_collision_debug(
        self,
        player: Optional[PlayerTank],
        basic_tanks: Optional[list[BasicTank]],
        fast_tanks: Optional[list[FastTank]],
        armor_tanks: Optional[list[ArmorTank]],
        boss: Optional[BossTank],
        bullets: BulletManager,
    ) -> None:
        color = (240, 200, 90)
        if player is not None:
            pygame.draw.rect(self.screen, color, self.camera.apply(player.rect), 1)
        for tank in basic_tanks or []:
            pygame.draw.rect(self.screen, color, self.camera.apply(tank.rect), 1)
        for tank in fast_tanks or []:
            pygame.draw.rect(self.screen, color, self.camera.apply(tank.rect), 1)
        for tank in armor_tanks or []:
            pygame.draw.rect(self.screen, color, self.camera.apply(tank.rect), 1)
        if boss is not None:
            pygame.draw.rect(self.screen, color, self.camera.apply(boss.rect), 1)
        for bullet in bullets.iter_bullets():
            pos = (bullet.pos.x + self.camera.offset[0], bullet.pos.y + self.camera.offset[1])
            pygame.draw.circle(self.screen, color, pos, bullet.radius + 1, 1)

    def _draw_performance_panel(self) -> None:
        text = f"FPS {self.state.perf_fps:.1f}  U {self.state.perf_update_ms:.1f}ms  R {self.state.perf_render_ms:.1f}ms"
        label = self.debug_font.render(text, True, COLOR_TEXT)
        padding = 6
        rect = label.get_rect()
        rect.topleft = (WINDOW_PADDING, WINDOW_PADDING + 30)
        rect.inflate_ip(padding * 2, padding * 2)
        pygame.draw.rect(self.screen, COLOR_PANEL, rect, border_radius=6)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, rect, 1, border_radius=6)
        self.screen.blit(label, (rect.x + padding, rect.y + padding))

    def _draw_algorithm_panel(
        self,
        basic_tanks: Optional[list[BasicTank]],
        fast_tanks: Optional[list[FastTank]],
        armor_tanks: Optional[list[ArmorTank]],
        boss: Optional[BossTank],
        power_tanks: Optional[list[PowerTank]] = None,
    ) -> None:
        lines = ["Algorithms:"]
        if basic_tanks:
            lines.append("BFS (Basic Tank)")
        if fast_tanks:
            lines.append("Greedy (Fast Tank)")
        if armor_tanks:
            lines.append("A* (Armor Tank)")
        if power_tanks:
            lines.append("Utility (Power Tank)")
        if boss is not None:
            lines.append("Minimax (Boss)")

        if len(lines) == 1:
            return

        padding = 6
        line_surfaces = [self.debug_font.render(line, True, COLOR_TEXT) for line in lines]
        width = max(surface.get_width() for surface in line_surfaces)
        height = sum(surface.get_height() for surface in line_surfaces) + (len(lines) - 1) * 2
        rect = pygame.Rect(
            WINDOW_PADDING,
            WINDOW_PADDING + 60,
            width + padding * 2,
            height + padding * 2,
        )
        pygame.draw.rect(self.screen, COLOR_PANEL, rect, border_radius=6)
        pygame.draw.rect(self.screen, COLOR_PANEL_BORDER, rect, 1, border_radius=6)
        y = rect.y + padding
        for surface in line_surfaces:
            self.screen.blit(surface, (rect.x + padding, y))
            y += surface.get_height() + 2

    def _draw_explosions(self, effects: ExplosionManager) -> None:
        for explosion in effects.iter_explosions():
            progress = explosion.progress
            radius = int(explosion.max_radius * (0.5 + progress))
            alpha = int(220 * (1 - progress))
            color = (*EXPLOSION_COLOR, alpha)
            outline = (*EXPLOSION_OUTLINE, alpha)
            pos = explosion.pos + pygame.Vector2(self.camera.offset)
            self._draw_faded_circle(pos, radius, color, outline)

    def _draw_destroyed_eagle(self, eagle: Eagle) -> None:
        rect = pygame.Rect(
            eagle.grid_pos[0] * TILE_SIZE,
            eagle.grid_pos[1] * TILE_SIZE,
            TILE_SIZE,
            TILE_SIZE,
        )
        rect = self.camera.apply(rect)
        pygame.draw.rect(self.screen, EAGLE_DESTROYED_COLOR, rect)
        pygame.draw.line(self.screen, (200, 80, 80), rect.topleft, rect.bottomright, 2)
        pygame.draw.line(self.screen, (200, 80, 80), rect.topright, rect.bottomleft, 2)

    def _draw_faded_circle(
        self,
        pos: pygame.Vector2,
        radius: int,
        color: tuple[int, int, int, int],
        outline: tuple[int, int, int, int],
    ) -> None:
        surface = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(surface, color, (radius + 2, radius + 2), radius)
        pygame.draw.circle(surface, outline, (radius + 2, radius + 2), radius, 2)
        self.screen.blit(surface, (pos.x - radius - 2, pos.y - radius - 2))

    def _draw_state_overlays(self) -> None:
        if self.state.is_menu():
            self._draw_menu_overlay()
        elif self.state.is_paused():
            self._draw_pause_overlay()
        elif self.state.is_transition():
            self._draw_transition_overlay()
        elif self.state.game_over:
            self._draw_game_over_overlay()

    def _draw_menu_overlay(self) -> None:
        self._darken_background()
        title = pygame.font.Font(None, 52).render("BATTLE CITY AI", True, COLOR_TEXT)
        subtitle = self.ai_font.render("Press Enter to Start", True, COLOR_TEXT)
        controls = [
            "Move: WASD / Arrows",
            "Shoot: Space",
            "Pause: P",
            "Debug: F1-F5, I",
        ]
        self._center_text(title, y=120)
        self._center_text(subtitle, y=170)
        y = 220
        for line in controls:
            label = self.debug_font.render(line, True, COLOR_TEXT)
            self._center_text(label, y=y)
            y += 20

    def _draw_pause_overlay(self) -> None:
        self._darken_background()
        label = pygame.font.Font(None, 50).render("PAUSED", True, COLOR_TEXT)
        self._center_text(label, y=140)
        hint = self.debug_font.render("Press P to resume", True, COLOR_TEXT)
        self._center_text(hint, y=180)

    def _draw_game_over_overlay(self) -> None:
        self._darken_background()
        text = "VICTORY!" if self.state.win else "GAME OVER"
        label = pygame.font.Font(None, 50).render(text, True, COLOR_TEXT)
        self._center_text(label, y=140)
        hint = self.debug_font.render("Press Enter to restart", True, COLOR_TEXT)
        self._center_text(hint, y=180)

    def _draw_transition_overlay(self) -> None:
        self._darken_background()
        label = pygame.font.Font(None, 48).render(self.state.transition_text, True, COLOR_TEXT)
        self._center_text(label, y=150)

    def _darken_background(self) -> None:
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((10, 10, 16, 180))
        self.screen.blit(overlay, (0, 0))

    def _center_text(self, surface: pygame.Surface, y: int) -> None:
        rect = surface.get_rect(center=(self.screen.get_width() / 2, y))
        self.screen.blit(surface, rect)

    def _draw_brick_pattern(self, rect: pygame.Rect) -> None:
        line_color = (120, 50, 40)
        pygame.draw.line(self.screen, line_color, rect.topleft, rect.topright, 1)
        pygame.draw.line(self.screen, line_color, rect.midleft, rect.midright, 1)
        pygame.draw.line(self.screen, line_color, rect.bottomleft, rect.bottomright, 1)
        pygame.draw.line(self.screen, line_color, rect.topleft, rect.bottomleft, 1)

    def _draw_grid_lines(self) -> None:
        ox, oy = self.camera.offset
        for x in range(GRID_WIDTH + 1):
            x_pos = ox + x * TILE_SIZE
            pygame.draw.line(
                self.screen,
                COLOR_GRID_LINE,
                (x_pos, oy),
                (x_pos, oy + GRID_HEIGHT * TILE_SIZE),
                1,
            )
        for y in range(GRID_HEIGHT + 1):
            y_pos = oy + y * TILE_SIZE
            pygame.draw.line(
                self.screen,
                COLOR_GRID_LINE,
                (ox, y_pos),
                (ox + GRID_WIDTH * TILE_SIZE, y_pos),
                1,
            )
