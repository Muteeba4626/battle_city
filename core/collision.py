"""Centralized collision handling and scoring."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import pygame

from battle_city.constants import TileType
from battle_city.core.grid import Grid
from battle_city.systems.base import Eagle
from battle_city.systems.bullets import Bullet, BulletManager
from battle_city.systems.effects import ExplosionManager
from battle_city.tanks.armor_tank import ArmorTank
from battle_city.tanks.basic_tank import BasicTank
from battle_city.tanks.boss_tank import BossTank
from battle_city.tanks.fast_tank import FastTank
from battle_city.tanks.player_tank import PlayerTank
from battle_city.tanks.power_tank import PowerTank
from battle_city.settings import SCORE_ARMOR, SCORE_BASIC, SCORE_BOSS, SCORE_BRICK, SCORE_POWER, TILE_SIZE


@dataclass
class CollisionResult:
    player_dead: bool
    eagle_destroyed: bool
    score: int


class CollisionSystem:
    """Centralized collision logic (easy to read and extend)."""

    def __init__(self, grid: Grid, effects: ExplosionManager) -> None:
        self.grid = grid
        self.effects = effects

    def resolve(
        self,
        player: PlayerTank,
        bullets: BulletManager,
        eagle: Eagle,
        basic_tanks: list[BasicTank],
        armor_tanks: list[ArmorTank],
        fast_tanks: list[FastTank],
        boss: BossTank | None,
        power_tanks: list[PowerTank] | None = None,
    ) -> CollisionResult:
        """Handle collisions. Returns summary for scoring and game state."""
        score = 0
        player_dead = self._handle_bullet_tank(player, bullets)
        score += self._handle_bullet_basic_tank(basic_tanks, bullets)
        score += self._handle_bullet_fast_tank(fast_tanks, bullets)
        score += self._handle_bullet_armor_tank(armor_tanks, bullets)
        if power_tanks:
            score += self._handle_bullet_power_tank(power_tanks, bullets)
        if boss is not None:
            score += self._handle_bullet_boss(boss, bullets)
        eagle_destroyed, brick_score = self._handle_bullet_world(bullets, eagle)
        score += brick_score
        self._handle_bullet_bullet(bullets)
        bullets.purge()
        return CollisionResult(player_dead, eagle_destroyed, score)

    def _handle_bullet_world(self, bullets: BulletManager, eagle: Eagle) -> tuple[bool, int]:
        eagle_destroyed = False
        score = 0
        for bullet in bullets.iter_bullets():
            if not bullet.alive:
                continue
            tile_pos = self._bullet_tile(bullet)
            if tile_pos is None:
                continue

            tile = self.grid.get_tile(tile_pos)
            if tile == TileType.BRICK:
                self.grid.set_tile(tile_pos, TileType.EMPTY)
                bullet.alive = False
                self._spawn_tile_explosion(tile_pos)
                score += SCORE_BRICK
            elif tile == TileType.EAGLE:
                bullet.alive = False
                eagle.destroy()
                self.grid.set_tile(tile_pos, TileType.EMPTY)
                self._spawn_tile_explosion(tile_pos, big=True)
                eagle_destroyed = True
            elif tile in (TileType.STEEL, TileType.WATER):
                bullet.alive = False
                self._spawn_tile_explosion(tile_pos)

        return eagle_destroyed, score

    def _handle_bullet_tank(self, player: PlayerTank, bullets: BulletManager) -> bool:
        for bullet in bullets.iter_bullets():
            if not bullet.alive or bullet.owner == "player":
                continue
            if player.rect.collidepoint(bullet.pos.x, bullet.pos.y):
                bullet.alive = False
                self.effects.spawn(player.center)
                player_died = player.health.take_damage(1)
                return player_died and not player.health.is_alive()
        return False

    def _handle_bullet_basic_tank(self, basic_tanks: list[BasicTank], bullets: BulletManager) -> int:
        score = 0
        for bullet in bullets.iter_bullets():
            if not bullet.alive or bullet.owner != "player":
                continue
            for tank in basic_tanks:
                if not tank.is_alive():
                    continue
                was_alive = tank.is_alive()
                if tank.rect.collidepoint(bullet.pos.x, bullet.pos.y):
                    bullet.alive = False
                    self.effects.spawn(tank.center)
                    tank.health.take_damage(1)
                    if was_alive and not tank.is_alive():
                        score += SCORE_BASIC
                    break
        return score

    def _handle_bullet_fast_tank(self, fast_tanks: list[FastTank], bullets: BulletManager) -> int:
        score = 0
        for bullet in bullets.iter_bullets():
            if not bullet.alive or bullet.owner != "player":
                continue
            for tank in fast_tanks:
                if not tank.is_alive():
                    continue
                was_alive = tank.is_alive()
                if tank.rect.collidepoint(bullet.pos.x, bullet.pos.y):
                    bullet.alive = False
                    self.effects.spawn(tank.center)
                    tank.health.take_damage(1)
                    if was_alive and not tank.is_alive():
                        score += SCORE_BASIC
                    break
        return score

    def _handle_bullet_armor_tank(self, armor_tanks: list[ArmorTank], bullets: BulletManager) -> int:
        score = 0
        for bullet in bullets.iter_bullets():
            if not bullet.alive or bullet.owner != "player":
                continue
            for tank in armor_tanks:
                if not tank.is_alive():
                    continue
                if tank.rect.collidepoint(bullet.pos.x, bullet.pos.y):
                    bullet.alive = False
                    self.effects.spawn(tank.center)
                    died = tank.take_hit()
                    if died:
                        score += SCORE_ARMOR
                    break
        return score

    def _handle_bullet_power_tank(self, power_tanks: list[PowerTank], bullets: BulletManager) -> int:
        score = 0
        for bullet in bullets.iter_bullets():
            if not bullet.alive or bullet.owner != "player":
                continue
            for tank in power_tanks:
                if not tank.is_alive():
                    continue
                if tank.rect.collidepoint(bullet.pos.x, bullet.pos.y):
                    bullet.alive = False
                    self.effects.spawn(tank.center)
                    died = tank.take_hit()
                    if died:
                        score += SCORE_POWER
                    break
        return score

    def _handle_bullet_boss(self, boss: BossTank, bullets: BulletManager) -> int:
        score = 0
        for bullet in bullets.iter_bullets():
            if not bullet.alive or bullet.owner != "player":
                continue
            if boss.rect.collidepoint(bullet.pos.x, bullet.pos.y):
                bullet.alive = False
                self.effects.spawn(boss.center, max_radius=16)
                died = boss.take_hit()
                if died:
                    score += SCORE_BOSS
                break
        return score

    def _handle_bullet_bullet(self, bullets: BulletManager) -> None:
        bullet_list = [bullet for bullet in bullets.iter_bullets() if bullet.alive]
        buckets: dict[tuple[int, int], list[Bullet]] = {}
        for bullet in bullet_list:
            cell = (int(bullet.pos.x // TILE_SIZE), int(bullet.pos.y // TILE_SIZE))
            buckets.setdefault(cell, []).append(bullet)

        checked: set[tuple[int, int]] = set()
        for cell, cell_bullets in buckets.items():
            neighbors = [
                (cell[0] + dx, cell[1] + dy)
                for dx in (-1, 0, 1)
                for dy in (-1, 0, 1)
            ]
            for bullet in cell_bullets:
                for neighbor in neighbors:
                    for other in buckets.get(neighbor, []):
                        if bullet is other:
                            continue
                        key = tuple(sorted((id(bullet), id(other))))
                        if key in checked:
                            continue
                        checked.add(key)
                        if not bullet.alive or not other.alive:
                            continue
                        if self._bullets_collide(bullet, other):
                            bullet.alive = False
                            other.alive = False
                            mid = (bullet.pos + other.pos) / 2
                            self.effects.spawn(mid, max_radius=10)

    def _bullets_collide(self, a: Bullet, b: Bullet) -> bool:
        distance_sq = (a.pos - b.pos).length_squared()
        radius = a.radius + b.radius
        return distance_sq <= radius * radius

    def _bullet_tile(self, bullet: Bullet) -> Tuple[int, int] | None:
        tile_x = int(bullet.pos.x // TILE_SIZE)
        tile_y = int(bullet.pos.y // TILE_SIZE)
        if not self.grid.in_bounds((tile_x, tile_y)):
            return None
        return tile_x, tile_y

    def _spawn_tile_explosion(self, tile_pos: Tuple[int, int], big: bool = False) -> None:
        center = pygame.Vector2(
            tile_pos[0] * TILE_SIZE + TILE_SIZE / 2,
            tile_pos[1] * TILE_SIZE + TILE_SIZE / 2,
        )
        radius = 18 if big else 12
        self.effects.spawn(center, max_radius=radius)
