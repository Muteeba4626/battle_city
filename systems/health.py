"""Health and lives management."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Health:
    max_hp: int
    lives: int
    hp: int | None = None

    def __post_init__(self) -> None:
        if self.hp is None:
            self.hp = self.max_hp

    def take_damage(self, amount: int = 1) -> bool:
        self.hp = max(0, self.hp - amount)
        if self.hp > 0:
            return False

        if self.lives > 0:
            self.lives -= 1
            self.hp = self.max_hp
            return True

        return True

    def is_alive(self) -> bool:
        return self.lives > 0 or self.hp > 0
