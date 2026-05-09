"""Simple explosion effects for impacts."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

import pygame

from battle_city.settings import EXPLOSION_DURATION, EXPLOSION_RADIUS


@dataclass
class Explosion:
    pos: pygame.Vector2
    duration: float = EXPLOSION_DURATION
    max_radius: int = EXPLOSION_RADIUS
    time_left: float = EXPLOSION_DURATION

    def update(self, dt: float) -> None:
        self.time_left = max(0.0, self.time_left - dt)

    @property
    def alive(self) -> bool:
        return self.time_left > 0

    @property
    def progress(self) -> float:
        return 1.0 - (self.time_left / self.duration if self.duration > 0 else 1.0)


class ExplosionManager:
    """Tracks active explosion animations."""

    def __init__(self) -> None:
        self._explosions: List[Explosion] = []

    def spawn(self, position: pygame.Vector2, max_radius: int | None = None) -> None:
        radius = max_radius if max_radius is not None else EXPLOSION_RADIUS
        self._explosions.append(Explosion(pos=position, max_radius=radius))

    def update(self, dt: float) -> None:
        for explosion in self._explosions:
            explosion.update(dt)
        self._explosions = [explosion for explosion in self._explosions if explosion.alive]

    def iter_explosions(self) -> Iterable[Explosion]:
        return list(self._explosions)
