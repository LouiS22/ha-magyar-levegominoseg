"""Parsing tests."""

from datetime import datetime, timezone

import pytest

from custom_components.hu_levegominoseg.api import (
    AirQualityError,
    StationNotFoundError,
    color_to_level,
    parse_measured_at,
    parse_station,
    parse_value,
)

from .conftest import load


@pytest.mark.parametrize(
    ("color", "level"),
    [
        ("#50f0e6", 1),
        ("#50CCAA", 2),
        ("#f0e641", 3),
        ("#ff5050", 4),
        ("#960032", 5),
        ("#7d2181", 6),
        ("#ff5555", 4),
        ("#6f6f6f", None),
        ("#707070", None),
        ("#0000ff", None),
        ("piros", None),
        (None, None),
    ],
)
def test_color_to_level(color, level) -> None:
    assert color_to_level(color) == level


@pytest.mark.parametrize(
    ("raw", "value"),
    [
        ("12.9 µg/m³", 12.9),
        ("1 204,5 µg/m³", 1204.5),
        ("0.0 µg/m³", 0.0),
        ("8,9 µg/m³", 8.9),
        ({"name": "CO", "value": "215 µg/m³"}, 215.0),
        ("N/A", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_value(raw, value) -> None:
    assert parse_value(raw) == value


def test_station() -> None:
    data = parse_station(load("station_88.json"))
    assert data.name == "Budapest Teleki tér"
    assert data.level == 2
    assert data.dominant == "pm2_5"
    assert data.pollutants["pm2_5"].value == 20
    assert data.pollutants["pm2_5"].history[5:10] == (2, 3, 3, 3, 2)
    # A PM10-mérő adata a mintavételkor hiányzott.
    assert data.pollutants["pm10"].value is None
    assert data.pollutants["pm10"].level is None
    assert set(data.pollutants) == {"pm2_5", "pm10", "no2"}


def test_unknown_station_and_garbage() -> None:
    with pytest.raises(StationNotFoundError):
        parse_station({"data": []})
    for bad in (None, [], {"data": "x"}, {"error": 1}):
        with pytest.raises(AirQualityError):
            parse_station(bad)


@pytest.mark.parametrize(
    ("last_hour", "now", "expected"),
    [
        # télen és nyáron is UTC
        ("09:00", (2026, 12, 26, 9, 17), (2026, 12, 26, 9, 0)),
        ("09:00", (2026, 7, 1, 9, 17), (2026, 7, 1, 9, 0)),
        # éjfél után az előző nap utolsó órája
        ("23:00", (2026, 12, 27, 0, 10), (2026, 12, 26, 23, 0)),
        ("24:00", (2026, 12, 27, 0, 10), (2026, 12, 27, 0, 0)),
        ("22:00", (2027, 1, 1, 0, 40), (2026, 12, 31, 22, 0)),
        # jövőbeli óra csak helyi idő lehet
        ("10:00", (2026, 12, 26, 9, 17), (2026, 12, 26, 9, 0)),
        ("11:00", (2026, 7, 1, 9, 17), (2026, 7, 1, 9, 0)),
    ],
)
def test_measured_at(last_hour, now, expected) -> None:
    result = parse_measured_at(last_hour, datetime(*now, tzinfo=timezone.utc))
    assert result == datetime(*expected, tzinfo=timezone.utc)


@pytest.mark.parametrize("raw", [None, "", "N/A", "25:00", "24:30", "9", 9])
def test_measured_at_garbage(raw) -> None:
    assert parse_measured_at(raw) is None
