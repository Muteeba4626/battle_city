"""Entry point for the Battle City game."""
from __future__ import annotations

import os
import sys


def _ensure_package_path() -> None:
    """Allow running this file directly from inside the battle_city folder."""
    if __package__:
        return
    parent = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    if parent not in sys.path:
        sys.path.insert(0, parent)


def main() -> None:
    _ensure_package_path()
    from battle_city.game import Game

    game = Game()
    game.run()


if __name__ == "__main__":
    main()
