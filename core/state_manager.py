"""Centralized game state flags."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StateManager:
    running: bool = True
    paused: bool = False
    show_grid: bool = True
    game_over: bool = False
    win: bool = False
    show_bfs_path: bool = True
    show_astar_path: bool = True
    show_greedy_heuristic: bool = False
    show_minimax_stats: bool = True
    show_collision_debug: bool = False
    show_tile_coords: bool = False
    show_ai_state: bool = True
    show_performance: bool = True
    perf_fps: float = 0.0
    perf_update_ms: float = 0.0
    perf_render_ms: float = 0.0
    mode: str = "menu"
    start_requested: bool = False
    restart_requested: bool = False
    pause_requested: bool = False
    transition_timer: float = 0.0
    transition_text: str = ""

    def is_playing(self) -> bool:
        return self.mode == "playing"

    def is_menu(self) -> bool:
        return self.mode == "menu"

    def is_paused(self) -> bool:
        return self.mode == "paused"

    def is_transition(self) -> bool:
        return self.mode == "transition"
