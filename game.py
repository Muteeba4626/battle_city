"""Main game orchestration and loop skeleton."""
from __future__ import annotations

import time
import pygame

from battle_city.constants import TileType
from battle_city.core.collision import CollisionSystem
from battle_city.core.input_handler import InputHandler, InputState
from battle_city.core.renderer import Renderer
from battle_city.core.state_manager import StateManager
from battle_city.level_manager import LevelManager
from battle_city.settings import (
    ARMOR_TANK_SPAWN,
    ARMOR_TANK_SPEED_TILES,
    BASIC_TANK_SPAWN,
    BASIC_TANK_SPEED_TILES,
    BOSS_MAX_HP,
    BOSS_MODE,
    BOSS_SPAWN,
    BOSS_SPEED_TILES,
    CAPTION,
    FPS,
    FAST_TANK_SPEED_TILES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHOW_FPS_IN_TITLE,
    TRANSITION_DURATION,
)
from battle_city.systems.bullets import BulletManager
from battle_city.systems.effects import ExplosionManager
from battle_city.systems.health import Health
from battle_city.systems.spawning import EnemySpawner, PlayerSpawner, WaveConfig
from battle_city.tanks.boss_tank import BossTank
from battle_city.tanks.armor_tank import ArmorTank
from battle_city.tanks.basic_tank import BasicTank
from battle_city.tanks.fast_tank import FastTank
from battle_city.tanks.player_tank import PlayerTank
from battle_city.ui.hud import HUDData


class Game:
    """High-level game controller (Phase 3 core loop)."""

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(CAPTION)

        self.clock = pygame.time.Clock()
        self.state = StateManager()
        self.input_handler = InputHandler()
        self.input_state = InputState()

        self.level_index = 0
        self.score = 0
        self.wave_index = 0
        self.waves = self._build_waves()
        self.spawner = EnemySpawner([])

        self._set_ui_defaults()
        self._load_normal_level()
        self._reset_systems()
        self.state.mode = "menu"

    def run(self) -> None:
        """Primary game loop with the required phase order."""
        while self.state.running:
            dt = self.clock.tick(FPS) / 1000.0
            frame_start = time.perf_counter()

            # 1. Input
            self.handle_input()

            # 2. State requests (start/pause/restart/transition)
            self._handle_state_requests(dt)

            if self.state.is_playing():
                # 3. AI decisions
                self.run_ai(dt)

                # 4. Tank movement
                self.update_movement(dt)

                # 5. Shooting
                self.handle_shooting(dt)

                # 6. Bullet updates
                self.update_bullets(dt)

                # 7. Collision detection
                self.handle_collisions()

                # 8. State updates
                self.update_state(dt)

                # 9. Enemy spawning
                self.spawn_enemies(dt)

            update_end = time.perf_counter()
            self.state.perf_update_ms = (update_end - frame_start) * 1000

            # 10. Rendering
            render_start = time.perf_counter()
            self.render()
            render_end = time.perf_counter()
            self.state.perf_render_ms = (render_end - render_start) * 1000
            self.state.perf_fps = self.clock.get_fps()

            # 11. Win/Lose checks
            if self.state.is_playing():
                self.check_win_lose()

        pygame.quit()

    def handle_input(self) -> None:
        """Read input and update state toggles."""
        self.input_handler.process_events(self.state, self.input_state)

    def run_ai(self, _dt: float) -> None:
        """Run AI decisions for each enemy."""
        for tank in self.basic_tanks:
            tank.update_ai(_dt, self.grid, self.eagle.grid_pos, self.player, self.bullets)
        for tank in self.fast_tanks:
            tank.update_ai(_dt, self.grid, self.eagle.grid_pos, self.bullets)
        for tank in self.armor_tanks:
            tank.update_ai(_dt, self.grid, self.eagle.grid_pos, self.bullets)
        if self.boss is not None:
            self.boss.update_ai(_dt, self.grid, self.player)

    def update_movement(self, _dt: float) -> None:
        """Move the player and active enemies."""
        self.player.update_movement(_dt, self.grid, self.input_state.move_direction)
        for tank in self.basic_tanks:
            tank.update_movement(_dt, self.grid, tank.next_direction)
        for tank in self.fast_tanks:
            tank.update_movement(_dt, self.grid, tank.next_direction)
        for tank in self.armor_tanks:
            tank.update_movement(_dt, self.grid, tank.next_direction)
        if self.boss is not None:
            self.boss.update_movement(_dt, self.grid, self.boss.next_direction)

    def handle_shooting(self, _dt: float) -> None:
        """Handle player and enemy shooting."""
        if self.input_state.consume_shoot():
            self.player.try_shoot(self.bullets)
        if self.boss is not None and self.boss.request_shot:
            self.boss.try_shoot(self.bullets)
            self.boss.request_shot = False

    def update_bullets(self, _dt: float) -> None:
        """Update bullet positions."""
        self.bullets.update(_dt, self.grid)

    def handle_collisions(self) -> None:
        """Resolve collisions and update score."""
        result = self.collisions.resolve(
            self.player,
            self.bullets,
            self.eagle,
            self.basic_tanks,
            self.armor_tanks,
            self.fast_tanks,
            self.boss,
        )
        self.score += result.score
        
        # Trigger screen shake on significant events
        if result.score > 0:  # Explosion or hit occurred
            self.renderer.shake(min(result.score / 100.0, 2.0))
        
        if result.eagle_destroyed:
            self.renderer.shake(4.0)
            self._trigger_game_over(False)
        if result.player_dead and not self.player.health.is_alive():
            self.renderer.shake(3.0)
            self._trigger_game_over(False)

    def update_state(self, _dt: float) -> None:
        """General state updates (pause logic, timers, etc.)."""
        if not self.state.is_playing():
            return
        self.player.update_timers(_dt)
        self.player.update_recoil(_dt)
        self.effects.update(_dt)
        self.renderer.update_shake(_dt)
        self.basic_tanks = [tank for tank in self.basic_tanks if tank.is_alive()]
        self.armor_tanks = [tank for tank in self.armor_tanks if tank.is_alive()]
        self.fast_tanks = [tank for tank in self.fast_tanks if tank.is_alive()]
        for tank in self.basic_tanks:
            tank.update_recoil(_dt)
        for tank in self.armor_tanks:
            tank.update_recoil(_dt)
        for tank in self.fast_tanks:
            tank.update_recoil(_dt)
        if self.boss is not None and not self.boss.is_alive():
            self.boss = None
        if self.boss is not None:
            self.boss.update_recoil(_dt)

    def spawn_enemies(self, _dt: float) -> None:
        """Spawn enemies in waves for arcade pacing."""
        if self.boss_battle:
            return

        alive = self._alive_enemy_count()
        if not self.spawner.is_active() and alive == 0:
            if self.wave_index < len(self.waves):
                self._start_next_wave()
            else:
                self._enter_boss_battle()
                return

        for spawn in self.spawner.update(_dt, alive, self.grid):
            self._spawn_enemy(spawn.kind, spawn.pos)

    def render(self) -> None:
        """Draw the world each frame."""
        self.renderer.draw(
            self.player,
            self.bullets,
            self.eagle,
            self.effects,
            self.basic_tanks,
            self.armor_tanks,
            self.fast_tanks,
            self.boss,
            self._build_hud_data(),
        )
        if SHOW_FPS_IN_TITLE:
            fps = self.clock.get_fps()
            pygame.display.set_caption(f"{CAPTION}  |  FPS: {fps:0.1f}")

    def check_win_lose(self) -> None:
        """Check for victory after the boss fight."""
        if self.state.game_over:
            return
        if self.boss_battle and self.boss is None:
            self._trigger_game_over(True)

    def _has_bricks_remaining(self) -> bool:
        """Used for quick debugging (not main win condition)."""
        for _, tile in self.grid.iter_tiles():
            if tile == TileType.BRICK:
                return True
        return False

    def _spawn_basic_tanks(self) -> list[BasicTank]:
        """Phase 4 spawns a single BFS enemy."""
        health = Health(max_hp=1, lives=0)
        tank = BasicTank(grid_pos=BASIC_TANK_SPAWN, speed_tiles=BASIC_TANK_SPEED_TILES, health=health)
        tank.plan_path(self.grid, self.eagle.grid_pos)
        return [tank]

    def _spawn_armor_tanks(self) -> list[ArmorTank]:
        """Phase 6 spawns a single A* enemy."""
        health = Health(max_hp=6, lives=0)
        tank = ArmorTank(grid_pos=ARMOR_TANK_SPAWN, speed_tiles=ARMOR_TANK_SPEED_TILES, health=health)
        tank.plan_path(self.grid, self.eagle.grid_pos)
        return [tank]

    def _spawn_boss(self) -> BossTank:
        """Phase 8 spawns the boss tank."""
        health = Health(max_hp=BOSS_MAX_HP, lives=0)
        return BossTank(grid_pos=BOSS_SPAWN, speed_tiles=BOSS_SPEED_TILES, health=health)

    def _set_ui_defaults(self) -> None:
        """Keep the default presentation clean and player-friendly."""
        self.state.show_grid = False
        self.state.show_tile_coords = False
        self.state.show_ai_state = False
        self.state.show_performance = False
        self.state.show_bfs_path = True
        self.state.show_astar_path = True
        self.state.show_greedy_heuristic = False

    def _load_normal_level(self) -> None:
        self.level_manager = LevelManager(use_random_maps=True, boss_arena=False)
        self.grid, self.eagle = self.level_manager.load_level(level_index=self.level_index)
        self.renderer = Renderer(self.screen, self.grid, self.state)
        self.boss_battle = False

    def _load_boss_arena(self) -> None:
        self.level_manager = LevelManager(use_random_maps=False, boss_arena=True)
        self.grid, self.eagle = self.level_manager.load_level(level_index=self.level_index)
        self.renderer = Renderer(self.screen, self.grid, self.state)
        self.boss_battle = True

    def _reset_systems(self) -> None:
        """Reset player, enemies, bullets, and effects."""
        self.player = PlayerSpawner().spawn(self.level_manager.player_spawn)
        self.bullets = BulletManager()
        self.effects = ExplosionManager()
        self.collisions = CollisionSystem(self.grid, self.effects)
        self.basic_tanks = []
        self.fast_tanks = []
        self.armor_tanks = []
        self.boss = None
        self.spawner = EnemySpawner(self.level_manager.enemy_spawns or [])

    def _handle_state_requests(self, dt: float) -> None:
        """Handle menu, pause, restart, and transition logic."""
        if self.state.start_requested:
            self.state.start_requested = False
            self._start_new_game()

        if self.state.restart_requested:
            self.state.restart_requested = False
            self._start_new_game()

        if self.state.pause_requested:
            self.state.pause_requested = False
            if self.state.is_playing():
                self.state.mode = "paused"
                self.state.paused = True
            elif self.state.is_paused():
                self.state.mode = "playing"
                self.state.paused = False

        if self.state.is_transition():
            self.state.transition_timer = max(0.0, self.state.transition_timer - dt)
            if self.state.transition_timer == 0:
                self.state.mode = "playing"
                self.state.paused = False

    def _start_new_game(self) -> None:
        self.score = 0
        self.wave_index = 0
        self.state.game_over = False
        self.state.win = False
        self._load_normal_level()
        self._reset_systems()
        self._start_transition("LEVEL 1")

    def _start_transition(self, text: str) -> None:
        self.state.transition_text = text
        self.state.transition_timer = TRANSITION_DURATION
        self.state.mode = "transition"
        self.state.paused = True

    def _start_next_wave(self) -> None:
        config = self.waves[self.wave_index]
        self.spawner.start_wave(config)
        self.wave_index += 1

    def _enter_boss_battle(self) -> None:
        self._load_boss_arena()
        self._reset_systems()
        self.boss = self._spawn_boss()
        self._start_transition("BOSS BATTLE")

    def _spawn_enemy(self, kind: str, pos: tuple[int, int]) -> None:
        if kind == "basic":
            health = Health(max_hp=1, lives=0)
            tank = BasicTank(grid_pos=pos, speed_tiles=BASIC_TANK_SPEED_TILES, health=health)
            tank.plan_path(self.grid, self.eagle.grid_pos)
            self.basic_tanks.append(tank)
        elif kind == "fast":
            health = Health(max_hp=1, lives=0)
            tank = FastTank(grid_pos=pos, speed_tiles=FAST_TANK_SPEED_TILES, health=health)
            self.fast_tanks.append(tank)
        elif kind == "armor":
            health = Health(max_hp=3, lives=0)
            tank = ArmorTank(grid_pos=pos, speed_tiles=ARMOR_TANK_SPEED_TILES, health=health)
            tank.plan_path(self.grid, self.eagle.grid_pos)
            self.armor_tanks.append(tank)

    def _alive_enemy_count(self) -> int:
        return len(self.basic_tanks) + len(self.fast_tanks) + len(self.armor_tanks)

    def _build_hud_data(self) -> HUDData:
        if self.spawner.is_active():
            wave_label = self.spawner.label()
        else:
            wave_label = f"Wave {max(1, self.wave_index)}"
        remaining = self.spawner.remaining() + self._alive_enemy_count()
        return HUDData(
            score=self.score,
            wave_label=wave_label,
            remaining_enemies=remaining,
            level=self.level_index + 1,
            enemy_count=self._alive_enemy_count(),
        )

    def _trigger_game_over(self, win: bool) -> None:
        self.state.game_over = True
        self.state.win = win
        self.state.mode = "gameover"
        self.state.paused = True

    def _build_waves(self) -> list[WaveConfig]:
        return [
            WaveConfig(label="Wave 1", basic=4, fast=1, armor=0, spawn_delay=1.2, max_alive=4),
            WaveConfig(label="Wave 2", basic=4, fast=2, armor=1, spawn_delay=1.0, max_alive=5),
            WaveConfig(label="Wave 3", basic=4, fast=3, armor=2, spawn_delay=0.9, max_alive=6),
        ]
