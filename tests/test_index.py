"""The six categories must match the official table."""

from datetime import datetime, timezone

import pytest

from custom_components.hu_levegominoseg.api import AirQualityError
from custom_components.hu_levegominoseg.index import (
    THRESHOLDS,
    hourly_levels,
    value_to_level,
)
from custom_components.hu_levegominoseg.open_meteo import parse

from .conftest import load

NOW = datetime(2026, 12, 26, 10, 26, tzinfo=timezone.utc)


@pytest.mark.parametrize("pollutant", THRESHOLDS)
def test_every_band(pollutant) -> None:
    limits = THRESHOLDS[pollutant]
    assert len(limits) == 6
    assert value_to_level(pollutant, 0) == 1
    for level, limit in enumerate(limits, start=1):
        assert value_to_level(pollutant, limit) == level
        assert value_to_level(pollutant, limit - 0.1) == level
        # A legfelső határ fölött a mérés hibásnak számít.
        assert value_to_level(pollutant, limit + 0.1) == (level + 1 if level < 6 else None)
    assert value_to_level(pollutant, None) is None
    assert value_to_level(pollutant, -1) is None


def test_hourly_pollutant_uses_the_value_itself() -> None:
    assert hourly_levels("no2", [10, 100, None, 400], 72) == (1, 3, None, 6)


def test_particles_use_the_24_hour_mean() -> None:
    # 24 órányi 10-es érték után egyetlen kiugró óra még nem ront két fokozatot.
    assert hourly_levels("pm2_5", [10] * 24 + [100], 2) == (1, 2)


def test_mean_needs_18_hours() -> None:
    assert hourly_levels("pm10", [30] * 17, 72)[-1] is None
    assert hourly_levels("pm10", [30] * 18, 72)[-1] == 2
    gaps = [None] * 6 + [30] * 18
    assert hourly_levels("pm10", gaps, 1) == (2,)
    # A hibás, tartományon kívüli óra nem számít bele.
    assert hourly_levels("pm10", [30] * 18 + [5000], 1) == (2,)


def test_open_meteo() -> None:
    data = parse(load("open_meteo.json"), NOW)
    assert data.measured_at == datetime(2026, 12, 26, 10, tzinfo=timezone.utc)
    assert set(data.pollutants) == {"pm2_5", "pm10", "no2", "o3", "so2", "co"}
    assert all(len(p.history) == 72 for p in data.pollutants.values())
    assert None not in data.pollutants["pm2_5"].history
    pm25 = data.pollutants["pm2_5"]
    assert pm25.value == 25.7
    # A 24 óra átlaga 27,9: ez már a negyedik fokozat.
    raw = load("open_meteo.json")["hourly"]["pm2_5"][83:107]
    assert round(sum(raw) / 24, 1) == 27.9
    assert pm25.level == 4
    assert data.level == 4
    assert data.dominant == "pm2_5"


def test_open_meteo_garbage() -> None:
    for bad in (None, [], {}, {"hourly": {"time": "x"}}, {"hourly": {"time": []}}):
        with pytest.raises(AirQualityError):
            parse(bad, NOW)
