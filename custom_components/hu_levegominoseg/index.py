"""The Hungarian air quality index, computed from hourly concentrations.

Határértékek: HungaroMet AQ index tájékoztató
https://legszennyezettseg.met.hu/levegominoseg/informacio/aq-index-tajekoztato
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Sequence
from typing import Final

# A hat fokozat felső határa µg/m³-ben. Az utolsó fölötti érték mérési hiba.
THRESHOLDS: Final[dict[str, tuple[float, ...]]] = {
    "pm2_5": (10, 20, 25, 50, 75, 800),
    "pm10": (20, 40, 50, 100, 150, 1200),
    "no2": (40, 90, 120, 230, 340, 1000),
    "o3": (50, 100, 130, 240, 380, 800),
    "so2": (100, 200, 350, 500, 750, 1250),
    "co": (4000, 8000, 10000, 20000, 30000, 50000),
    "benzol": (4, 8, 10, 20, 30, 50),
}
# Ezeknél 24 órás futó átlag számít, legalább 18 órányi adatból.
DAILY_MEAN: Final = frozenset({"pm2_5", "pm10", "benzol"})
MEAN_HOURS: Final = 24
MEAN_MINIMUM: Final = 18


def value_to_level(pollutant: str, value: float | None) -> int | None:
    """Return the category (1-6) of one concentration."""
    limits = THRESHOLDS[pollutant]
    if value is None or not 0 <= value <= limits[-1]:
        return None
    return bisect_left(limits, value) + 1


def hourly_levels(
    pollutant: str, values: Sequence[float | None], hours: int
) -> tuple[int | None, ...]:
    """Return the category of the last hours; values are hourly, oldest first."""
    first = max(0, len(values) - hours)
    if pollutant not in DAILY_MEAN:
        return tuple(value_to_level(pollutant, v) for v in values[first:])
    maximum = THRESHOLDS[pollutant][-1]
    levels: list[int | None] = []
    for end in range(first + 1, len(values) + 1):
        window = [
            v
            for v in values[max(0, end - MEAN_HOURS) : end]
            if v is not None and 0 <= v <= maximum
        ]
        levels.append(
            value_to_level(pollutant, sum(window) / len(window))
            if len(window) >= MEAN_MINIMUM
            else None
        )
    return tuple(levels)
