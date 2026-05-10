"""Main game orchestration and loop."""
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
    POWER_TANK_SPEED_TILES,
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
from battle_city.tanks.power_tank import PowerTank
from battle_city.ui.hud import HUDData

# Kill threshold in Level 1 before Fast Tanks are released into the spawn queue.
_LEVEL1_FAST_UNLOCK_KILLS = 10

# Total enemies per level (spec requirement: 20 per level).
_ENEMIES_PER_LEVEL = 20


class Game:
    """High-level game controller."""

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(CAPTION)

        self.clock = pygame.time.Clock()
        self.state = StateManager()
        self.input_handler = InputHandler()
        self.input_state = InputState()

        self.level_index = 0          # 0 = Level 1, 1 = Level 2
        self.score = 0
        self.level_kills = 0          # enemies killed this level (for fast-unlock gating)
        self.fast_unlocked = False    # whether fast tanks have been released this level

        self.spawner = EnemySpawner([])

        self._set_ui_defaults()
        self._load_normal_level()
        self._reset_systems()
        self.state.mode = "menu"

    # ------------------------------------------------------------------
    # Primary game loop
    # ------------------------------------------------------------------

    def run(self) -> None:
        """Primary game loop — follows the spec's 11-step tick order."""
        while self.state.running:
            dt = self.clock.tick(FPS) / 1000.0
            frame_start = time.perf_counter()

            # 1. Input
            self.handle_input()

            # 2. State requests (start / pause / restart / transition)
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

            # 11. Win / Lose checks
            if self.state.is_playing():
                self.check_win_lose()

        pygame.quit()

    # ------------------------------------------------------------------
    # Step handlers
    # ------------------------------------------------------------------

    def handle_input(self) -> None:
        self.input_handler.process_events(self.state, self.input_state)

    def run_ai(self, dt: float) -> None:
        """Run AI decisions for every active enemy."""
        for tank in self.basic_tanks:
            tank.update_ai(dt, self.grid, self.eagle.grid_pos, self.player, self.bullets)
        for tank in self.fast_tanks:
            tank.update_ai(dt, self.grid, self.eagle.grid_pos, self.bullets)
        for tank in self.armor_tanks:
            tank.update_ai(dt, self.grid, self.eagle.grid_pos, self.bullets)
        for tank in self.power_tanks:
            tank.update_ai(dt, self.grid, self.eagle.grid_pos, self.player, self.bullets)
        if self.boss is not None:
            self.boss.update_ai(dt, self.grid, self.player)

    def update_movement(self, dt: float) -> None:
        """Move the player and all active enemies."""
        self.player.update_movement(dt, self.grid, self.input_state.move_direction)
        for tank in self.basic_tanks:
            tank.update_movement(dt, self.grid, tank.next_direction)
        for tank in self.fast_tanks:
            tank.update_movement(dt, self.grid, tank.next_direction)
        for tank in self.armor_tanks:
            tank.update_movement(dt, self.grid, tank.next_direction)
        for tank in self.power_tanks:
            tank.update_movement(dt, self.grid, tank.next_direction)
        if self.boss is not None:
            self.boss.update_movement(dt, self.grid, self.boss.next_direction)

    def handle_shooting(self, dt: float) -> None:
        if self.input_state.consume_shoot():
            self.player.try_shoot(self.bullets)
        if self.boss is not None and self.boss.request_shot:
            self.boss.try_shoot(self.bullets)
            self.boss.request_shot = False

    def update_bullets(self, dt: float) -> None:
        self.bullets.update(dt, self.grid)

    def handle_collisions(self) -> None:
        """Resolve collisions, update score, and count kills per level."""
        result = self.collisions.resolve(
            self.player,
            self.bullets,
            self.eagle,
            self.basic_tanks,
            self.armor_tanks,
            self.fast_tanks,
            self.boss,
            power_tanks=self.power_tanks,
        )

        # Track kills for fast-tank unlock gating (Level 1 mechanic).
        kills_this_frame = self._count_newly_dead()
        if kills_this_frame > 0:
            self.level_kills += kills_this_frame
            # Level 1: Fast tanks unlock after 10 kills.
            if (
                self.level_index == 0
                and not self.fast_unlocked
                and self.level_kills >= _LEVEL1_FAST_UNLOCK_KILLS
            ):
                self.spawner.unlock_fast_tanks()
                self.fast_unlocked = True

        self.score += result.score

        # Screen shake on impacts.
        if result.score > 0:
            self.renderer.shake(min(result.score / 100.0, 2.0))

        if result.eagle_destroyed:
            self.renderer.shake(4.0)
            self._trigger_game_over(False)
        if result.player_dead and not self.player.health.is_alive():
            self.renderer.shake(3.0)
            self._trigger_game_over(False)

    def update_state(self, dt: float) -> None:
        if not self.state.is_playing():
            return
        self.player.update_timers(dt)
        self.player.update_recoil(dt)
        self.effects.update(dt)
        self.renderer.update_shake(dt)

        # Prune dead enemies.
        self.basic_tanks  = [t for t in self.basic_tanks  if t.is_alive()]
        self.armor_tanks  = [t for t in self.armor_tanks  if t.is_alive()]
        self.fast_tanks   = [t for t in self.fast_tanks   if t.is_alive()]
        self.power_tanks  = [t for t in self.power_tanks  if t.is_alive()]

        for t in self.basic_tanks:
            t.update_recoil(dt)
        for t in self.armor_tanks:
            t.update_recoil(dt)
        for t in self.fast_tanks:
            t.update_recoil(dt)
        for t in self.power_tanks:
            t.update_recoil(dt)

        if self.boss is not None and not self.boss.is_alive():
            self.boss = None
        if self.boss is not None:
            self.boss.update_recoil(dt)

    def spawn_enemies(self, dt: float) -> None:
        """Spawn enemies according to the current level pool.

        Level 1 (level_index=0): 20 enemies (12 Basic + 8 Fast).
          Fast tanks are held back until the player scores 10 kills.
        Level 2 (level_index=1): 20 enemies (8 Fast + 6 Armor + 6 Power).
        After Level 2: Boss Battle.
        """
        if self.boss_battle:
            return

        alive = self._alive_enemy_count()

        # When the current wave pool is exhausted and no enemies remain alive,
        # decide whether to go to the next level or the boss.
        if not self.spawner.is_active() and alive == 0:
            if self.level_index < 1:
                # Advance to Level 2.
                self._advance_to_next_level()
                return
            else:
                # Level 2 done → Boss Battle.
                self._enter_boss_battle()
                return

        # Spawn the next enemy from the queue, enforcing player-proximity fairness.
        for spawn in self.spawner.update(dt, alive, self.grid, self.player.grid_pos):
            self._spawn_enemy(spawn.kind, spawn.pos)

    def render(self) -> None:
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
            power_tanks=self.power_tanks,
        )
        if SHOW_FPS_IN_TITLE:
            fps = self.clock.get_fps()
            pygame.display.set_caption(f"{CAPTION}  |  FPS: {fps:0.1f}")

    def check_win_lose(self) -> None:
        """Victory is declared only after the boss is defeated."""
        if self.state.game_over:
            return
        if self.boss_battle and self.boss is None:
            self._trigger_game_over(True)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _count_newly_dead(self) -> int:
        """Count enemies that are now dead (HP=0) but were alive last frame.

        We compare the living list before update_state() runs. Since
        handle_collisions() runs before update_state()→prune, newly-killed
        enemies still exist in the list but have hp=0.
        """
        count = 0
        for t in self.basic_tanks:
            if not t.is_alive():
                count += 1
        for t in self.fast_tanks:
            if not t.is_alive():
                count += 1
        for t in self.armor_tanks:
            if not t.is_alive():
                count += 1
        for t in self.power_tanks:
            if not t.is_alive():
                count += 1
        return count

    def _has_bricks_remaining(self) -> bool:
        for _, tile in self.grid.iter_tiles():
            if tile == TileType.BRICK:
                return True
        return False

    # ------------------------------------------------------------------
    # Spawn helpers
    # ------------------------------------------------------------------

    def _spawn_basic_tanks(self) -> list[BasicTank]:
        health = Health(max_hp=1, lives=0)
        tank = BasicTank(grid_pos=BASIC_TANK_SPAWN, speed_tiles=BASIC_TANK_SPEED_TILES, health=health)
        tank.plan_path(self.grid, self.eagle.grid_pos)
        return [tank]

    def _spawn_armor_tanks(self) -> list[ArmorTank]:
        health = Health(max_hp=4, lives=0)   # Spec: 4 hits to destroy
        tank = ArmorTank(grid_pos=ARMOR_TANK_SPAWN, speed_tiles=ARMOR_TANK_SPEED_TILES, health=health)
        tank.plan_path(self.grid, self.eagle.grid_pos)
        return [tank]

    def _spawn_boss(self) -> BossTank:
        health = Health(max_hp=BOSS_MAX_HP, lives=0)
        return BossTank(grid_pos=BOSS_SPAWN, speed_tiles=BOSS_SPEED_TILES, health=health)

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
            health = Health(max_hp=4, lives=0)   # Spec: 4 hits to destroy
            tank = ArmorTank(grid_pos=pos, speed_tiles=ARMOR_TANK_SPEED_TILES, health=health)
            tank.plan_path(self.grid, self.eagle.grid_pos)
            self.armor_tanks.append(tank)

        elif kind == "power":
            health = Health(max_hp=2, lives=0)
            tank = PowerTank(grid_pos=pos, speed_tiles=POWER_TANK_SPEED_TILES, health=health)
            self.power_tanks.append(tank)

    def _alive_enemy_count(self) -> int:
        return (
            len(self.basic_tanks)
            + len(self.fast_tanks)
            + len(self.armor_tanks)
            + len(self.power_tanks)
        )

    # ------------------------------------------------------------------
    # Level / wave configuration
    # ------------------------------------------------------------------

    def _wave_for_level(self, level_index: int) -> WaveConfig:
        """Return the 20-enemy pool for the given level.

        Level 0 (Level 1 — Brick Maze):
          12 Basic + 8 Fast, 3 max alive simultaneously.
          Fast Tanks are held back until 10 kills (kill-count gating).

        Level 1 (Level 2 — Steel Fortress):
          8 Fast + 6 Armor + 6 Power = 20 enemies, 4 max alive.
        """
        if level_index == 0:
            return WaveConfig(
                label="Level 1 — Brick Maze",
                basic=12,
                fast=8,
                armor=0,
                power=0,
                spawn_delay=1.2,
                max_alive=3,
                fast_unlock_after_kills=_LEVEL1_FAST_UNLOCK_KILLS,
            )
        else:
            return WaveConfig(
                label="Level 2 — Steel Fortress",
                basic=0,
                fast=8,
                armor=6,
                power=6,
                spawn_delay=1.0,
                max_alive=4,
                fast_unlock_after_kills=0,  # no gating in Level 2
            )

    # ------------------------------------------------------------------
    # State-transition helpers
    # ------------------------------------------------------------------

    def _set_ui_defaults(self) -> None:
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
        """Reset player, enemies, bullets, and effects for a fresh start."""
        self.player      = PlayerSpawner().spawn(self.level_manager.player_spawn)
        self.bullets     = BulletManager()
        self.effects     = ExplosionManager()
        self.collisions  = CollisionSystem(self.grid, self.effects)
        self.basic_tanks : list[BasicTank]  = []
        self.fast_tanks  : list[FastTank]   = []
        self.armor_tanks : list[ArmorTank]  = []
        self.power_tanks : list[PowerTank]  = []
        self.boss        : BossTank | None  = None

        # Initialise the spawner with spawn points from the level.
        self.spawner = EnemySpawner(self.level_manager.enemy_spawns or [])
        # Start the wave for the current level immediately.
        self.spawner.start_wave(self._wave_for_level(self.level_index))

        # Reset per-level kill tracking.
        self.level_kills   = 0
        self.fast_unlocked = False

    def _handle_state_requests(self, dt: float) -> None:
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
        self.score       = 0
        self.level_index = 0
        self.state.game_over = False
        self.state.win = False
        self._load_normal_level()
        self._reset_systems()
        self._start_transition("LEVEL 1")

    def _advance_to_next_level(self) -> None:
        """Move from Level 1 to Level 2."""
        self.level_index = 1
        self._load_normal_level()
        self._reset_systems()
        self._start_transition("LEVEL 2")

    def _enter_boss_battle(self) -> None:
        self._load_boss_arena()
        self._reset_systems()
        self.boss = self._spawn_boss()
        self._start_transition("BOSS BATTLE")

    def _start_transition(self, text: str) -> None:
        self.state.transition_text  = text
        self.state.transition_timer = TRANSITION_DURATION
        self.state.mode   = "transition"
        self.state.paused = True

    def _trigger_game_over(self, win: bool) -> None:
        self.state.game_over = True
        self.state.win  = win
        self.state.mode = "gameover"
        self.state.paused = True

    # ------------------------------------------------------------------
    # HUD data
    # ------------------------------------------------------------------

    def _build_hud_data(self) -> HUDData:
        wave_label = self.spawner.label() if self.spawner.is_active() else f"Level {self.level_index + 1}"
        remaining  = self.spawner.remaining() + self._alive_enemy_count()
        return HUDData(
            score=self.score,
            wave_label=wave_label,
            remaining_enemies=remaining,
            level=self.level_index + 1,
            enemy_count=self._alive_enemy_count(),
        )
