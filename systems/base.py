"""Base (Eagle) system."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass
class Eagle:
    grid_pos: Tuple[int, int]
    alive: bool = True

    def destroy(self) -> None:
        self.alive = False
