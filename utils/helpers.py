"""Small helper utilities."""
from __future__ import annotations


def clamp(value: int, min_value: int, max_value: int) -> int:
    return max(min_value, min(value, max_value))
