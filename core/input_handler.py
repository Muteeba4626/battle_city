"""Input handling for core loop."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import pygame

from battle_city.constants import Direction, DOWN, LEFT, RIGHT, UP
from battle_city.core.state_manager import StateManager


@dataclass
class InputState:
    move_direction: Optional[Direction] = None
    shoot_pressed: bool = False

    def consume_shoot(self) -> bool:
        if self.shoot_pressed:
            self.shoot_pressed = False
            return True
        return False


class InputHandler:
    """Collects and applies input to game state."""

    def process_events(self, state: StateManager, input_state: InputState) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                state.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    state.running = False
                elif event.key == pygame.K_RETURN:
                    if state.game_over:
                        state.restart_requested = True
                    else:
                        state.start_requested = True
                elif event.key == pygame.K_g:
                    state.show_grid = not state.show_grid
                    state.show_tile_coords = state.show_grid
                elif event.key == pygame.K_p:
                    state.pause_requested = True
                elif event.key == pygame.K_b:
                    state.show_bfs_path = not state.show_bfs_path
                elif event.key == pygame.K_i:
                    state.show_ai_state = not state.show_ai_state
                elif event.key == pygame.K_r:
                    state.restart_requested = True
                elif event.key == pygame.K_F1:
                    state.show_bfs_path = not state.show_bfs_path
                elif event.key == pygame.K_F2:
                    state.show_astar_path = not state.show_astar_path
                elif event.key == pygame.K_F3:
                    state.show_greedy_heuristic = not state.show_greedy_heuristic
                elif event.key == pygame.K_F4:
                    state.show_minimax_stats = not state.show_minimax_stats
                elif event.key == pygame.K_F5:
                    state.show_collision_debug = not state.show_collision_debug
                elif event.key == pygame.K_SPACE:
                    input_state.shoot_pressed = True

        self._apply_continuous_input(input_state)

    def _apply_continuous_input(self, input_state: InputState) -> None:
        keys = pygame.key.get_pressed()
        direction: Optional[Direction] = None

        if keys[pygame.K_UP] or keys[pygame.K_w]:
            direction = UP
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            direction = DOWN
        elif keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction = LEFT
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction = RIGHT

        input_state.move_direction = direction
