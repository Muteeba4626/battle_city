"""HUD rendering for player stats."""
from __future__ import annotations

from dataclasses import dataclass
import pygame

from typing import Optional

from battle_city.core.grid import Grid
from battle_city.settings import (
    BOSS_BAR_BG,
    BOSS_BAR_FILL,
    COLOR_ACCENT,
    COLOR_PANEL,
    COLOR_PANEL_BORDER,
    COLOR_TEXT,
    HUD_ACCENT,
    HUD_BAR_BG,
    HUD_BAR_FILL,
    HUD_SCORE_COLOR,
    MINIMAP_BG,
    MINIMAP_BORDER,
    MINIMAP_BOSS,
    MINIMAP_ENEMY,
    MINIMAP_PLAYER,
    MINIMAP_TILE,
    TILE_COLORS,
    WINDOW_PADDING,
)
from battle_city.tanks.boss_tank import BossTank
from battle_city.tanks.armor_tank import ArmorTank
from battle_city.tanks.basic_tank import BasicTank
from battle_city.tanks.fast_tank import FastTank
from battle_city.tanks.player_tank import PlayerTank
from battle_city.tanks.power_tank import PowerTank


@dataclass
class HUDData:
    score: int
    wave_label: str
    remaining_enemies: int
    level: int
    enemy_count: int


class HUD:
    """Polished HUD for player stats and map info."""

    def __init__(self) -> None:
        self.font = pygame.font.Font(None, 22)
        self.title_font = pygame.font.Font(None, 26)

    def draw(
        self,
        surface: pygame.Surface,
        player: PlayerTank,
        boss: Optional[BossTank],
        grid: Grid,
        basic_tanks: Optional[list[BasicTank]],
        fast_tanks: Optional[list[FastTank]],
        armor_tanks: Optional[list[ArmorTank]],
        hud_data: Optional[HUDData],
        power_tanks: Optional[list[PowerTank]] = None,
    ) -> None:
        self._draw_player_panel(surface, player)
        if hud_data is not None:
            self._draw_score_panel(surface, hud_data)
            self._draw_wave_panel(surface, hud_data)
        self._draw_minimap(surface, grid, player, basic_tanks, fast_tanks, armor_tanks, boss, power_tanks)

        if boss is not None and boss.is_alive():
            self._draw_boss_bar(surface, boss)

    def _draw_player_panel(self, surface: pygame.Surface, player: PlayerTank) -> None:
        padding = 8
        rect = pygame.Rect(WINDOW_PADDING, WINDOW_PADDING, 180, 46)
        pygame.draw.rect(surface, COLOR_PANEL, rect, border_radius=8)
        pygame.draw.rect(surface, COLOR_PANEL_BORDER, rect, 1, border_radius=8)

        hp_ratio = player.health.hp / max(1, player.health.max_hp)
        bar = pygame.Rect(rect.x + 10, rect.y + 10, 120, 8)
        pygame.draw.rect(surface, HUD_BAR_BG, bar, border_radius=4)
        fill = pygame.Rect(bar.x, bar.y, int(bar.width * hp_ratio), bar.height)
        pygame.draw.rect(surface, HUD_BAR_FILL, fill, border_radius=4)

        text = self.font.render(f"Lives: {player.health.lives}", True, COLOR_TEXT)
        surface.blit(text, (rect.x + 10, rect.y + 24))
        label = self.font.render("HP", True, COLOR_ACCENT)
        surface.blit(label, (bar.x + bar.width + 6, bar.y - 4))

    def _draw_score_panel(self, surface: pygame.Surface, hud_data: HUDData) -> None:
        rect = pygame.Rect(surface.get_width() - 170 - WINDOW_PADDING, WINDOW_PADDING, 170, 46)
        pygame.draw.rect(surface, COLOR_PANEL, rect, border_radius=8)
        pygame.draw.rect(surface, COLOR_PANEL_BORDER, rect, 1, border_radius=8)
        title = self.font.render("Score", True, COLOR_TEXT)
        value = self.title_font.render(str(hud_data.score), True, HUD_SCORE_COLOR)
        surface.blit(title, (rect.x + 10, rect.y + 6))
        surface.blit(value, (rect.x + 10, rect.y + 22))

    def _draw_wave_panel(self, surface: pygame.Surface, hud_data: HUDData) -> None:
        rect = pygame.Rect(WINDOW_PADDING, WINDOW_PADDING + 54, 180, 42)
        pygame.draw.rect(surface, COLOR_PANEL, rect, border_radius=8)
        pygame.draw.rect(surface, COLOR_PANEL_BORDER, rect, 1, border_radius=8)
        text = self.font.render(f"{hud_data.wave_label}", True, COLOR_TEXT)
        remaining = self.font.render(f"Enemies: {hud_data.remaining_enemies}", True, COLOR_TEXT)
        surface.blit(text, (rect.x + 10, rect.y + 6))
        surface.blit(remaining, (rect.x + 10, rect.y + 22))

    def _draw_boss_bar(self, surface: pygame.Surface, boss: BossTank) -> None:
        bar_width = 220
        bar_height = 12
        x = surface.get_width() - bar_width - WINDOW_PADDING
        y = WINDOW_PADDING + 4

        bg_rect = pygame.Rect(x, y, bar_width, bar_height)
        pygame.draw.rect(surface, BOSS_BAR_BG, bg_rect, border_radius=6)

        hp_ratio = boss.health.hp / max(1, boss.health.max_hp)
        fill_width = int(bar_width * hp_ratio)
        fill_rect = pygame.Rect(x, y, fill_width, bar_height)
        pygame.draw.rect(surface, BOSS_BAR_FILL, fill_rect, border_radius=6)

    def _draw_minimap(
        self,
        surface: pygame.Surface,
        grid: Grid,
        player: PlayerTank,
        basic_tanks: Optional[list[BasicTank]],
        fast_tanks: Optional[list[FastTank]],
        armor_tanks: Optional[list[ArmorTank]],
        boss: Optional[BossTank],
        power_tanks: Optional[list[PowerTank]] = None,
    ) -> None:
        size = MINIMAP_TILE
        width = grid.width * size
        height = grid.height * size
        x = surface.get_width() - width - WINDOW_PADDING
        y = surface.get_height() - height - WINDOW_PADDING

        panel = pygame.Rect(x - 4, y - 4, width + 8, height + 8)
        pygame.draw.rect(surface, MINIMAP_BG, panel, border_radius=6)
        pygame.draw.rect(surface, MINIMAP_BORDER, panel, 1, border_radius=6)

        for (gx, gy), tile in grid.iter_tiles():
            color = TILE_COLORS[tile]
            rect = pygame.Rect(x + gx * size, y + gy * size, size, size)
            pygame.draw.rect(surface, color, rect)

        def dot(pos: tuple[int, int], color: tuple[int, int, int]) -> None:
            rect = pygame.Rect(x + pos[0] * size, y + pos[1] * size, size, size)
            pygame.draw.rect(surface, color, rect)

        dot(player.grid_pos, MINIMAP_PLAYER)
        for tank in basic_tanks or []:
            dot(tank.grid_pos, MINIMAP_ENEMY)
        for tank in fast_tanks or []:
            dot(tank.grid_pos, MINIMAP_ENEMY)
        for tank in armor_tanks or []:
            dot(tank.grid_pos, MINIMAP_ENEMY)
        for tank in power_tanks or []:
            dot(tank.grid_pos, MINIMAP_ENEMY)
        if boss is not None:
            dot(boss.grid_pos, MINIMAP_BOSS)
