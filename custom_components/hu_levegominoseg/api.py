"""Client for the public map feed of the Hungarian air quality network."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import logging
import math
import re
from typing import Any
from zoneinfo import ZoneInfo

import aiohttp

from .const import API_URL, LEVEL_COLORS, NO_DATA_COLOR, POLLUTANTS

_LOGGER = logging.getLogger(__name__)

# A forrás UTC-ben közli az órát, de időzónát nem ír mellé.
LOCAL_TZ = ZoneInfo("Europe/Budapest")
_TIMEOUT = aiohttp.ClientTimeout(total=30)
# Az ezres tagolást (szóköz, nem törő szóköz) is elfogadja.
_NUMBER = re.compile(r"-?(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:[.,]\d+)?")
_HEX_COLOR = re.compile(r"#[0-9a-f]{6}")
# Ennél távolabbi színt már nem sorolunk be, inkább hiányzó adatnak vesszük.
_MAX_COLOR_DISTANCE = 60


class AirQualityError(Exception):
    """The feed could not be read."""


class StationNotFoundError(AirQualityError):
    """The station is no longer part of the network."""


@dataclass(slots=True, frozen=True)
class PollutantReading:
    """Latest value and hourly index history of one pollutant."""

    value: float | None
    level: int | None
    # Óránkénti fokozatok, a legrégebbitől a legfrissebbig; None = nincs adat.
    history: tuple[int | None, ...]


@dataclass(slots=True, frozen=True)
class StationData:
    """Everything known about one station."""

    station_id: int
    name: str
    url: str | None
    measured_at: datetime | None
    pollutants: dict[str, PollutantReading] = field(default_factory=dict)

    @property
    def level(self) -> int | None:
        """Return the overall index: the worst level of any pollutant."""
        levels = [p.level for p in self.pollutants.values() if p.level is not None]
        return max(levels, default=None)

    @property
    def dominant(self) -> str | None:
        """Return the pollutant that determines the overall index."""
        if (worst := self.level) is None:
            return None
        return next(
            key
            for key in POLLUTANTS
            if key in self.pollutants and self.pollutants[key].level == worst
        )


def color_to_level(color: Any) -> int | None:
    """Translate the colour used by the feed to an index level (1-6)."""
    if not isinstance(color, str):
        return None
    color = color.strip().lower()
    if color in LEVEL_COLORS:
        return LEVEL_COLORS[color]
    if color == NO_DATA_COLOR or not _HEX_COLOR.fullmatch(color):
        return None

    # Ha a szolgáltató egy árnyalaton finomít, a legközelebbi szín a helyes.
    def distance(other: str) -> float:
        return math.sqrt(
            sum(
                (int(color[i : i + 2], 16) - int(other[i : i + 2], 16)) ** 2
                for i in (1, 3, 5)
            )
        )

    nearest = min((*LEVEL_COLORS, NO_DATA_COLOR), key=distance)
    if distance(nearest) > _MAX_COLOR_DISTANCE:
        _LOGGER.debug("Unknown index colour: %s", color)
        return None
    return LEVEL_COLORS.get(nearest)


def parse_value(raw: Any) -> float | None:
    """Read '12.9 µg/m³' as 12.9 and 'N/A' as None."""
    if isinstance(raw, dict):
        raw = raw.get("value")
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw)
    if not isinstance(raw, str) or not (match := _NUMBER.match(raw.strip())):
        return None
    return float(re.sub(r"\s", "", match.group()).replace(",", "."))


def parse_measured_at(
    last_hour: Any, now: datetime | None = None
) -> datetime | None:
    """Combine the bare 'HH:MM' of the feed with the matching date."""
    if not isinstance(last_hour, str):
        return None
    match = re.fullmatch(r"\s*(\d{1,2}):(\d{2})(?::\d{2})?\s*", last_hour)
    if not match:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 24 or minute > 59 or (hour == 24 and minute):
        return None
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    latest = now + timedelta(minutes=5)
    candidate = now.replace(hour=hour % 24, minute=minute, second=0, microsecond=0)
    if candidate <= latest:
        return candidate
    # Éjfél után a forrás még az előző nap utolsó óráit adja.
    if candidate - now > timedelta(hours=3):
        return candidate - timedelta(days=1)
    # A mérés nem lehet a jövőben: ilyenkor az óra csak helyi idő lehet.
    offset = candidate.astimezone(LOCAL_TZ).utcoffset() or timedelta()
    return candidate - offset


def parse_station(payload: Any, now: datetime | None = None) -> StationData:
    """Parse the detail response of one station."""
    data = payload.get("data") if isinstance(payload, dict) else None
    if data == []:
        raise StationNotFoundError("Unknown station")
    if not isinstance(data, dict) or "stationId" not in data:
        raise AirQualityError("Unexpected station format")

    raw_values = data.get("lastHourValues")
    values = raw_values if isinstance(raw_values, dict) else {}
    pollutants: dict[str, PollutantReading] = {}
    for key in POLLUTANTS:
        colors = data.get(key)
        if not isinstance(colors, list) and key not in values:
            continue
        history = tuple(color_to_level(c) for c in colors or ())
        pollutants[key] = PollutantReading(
            value=parse_value(values.get(key)),
            level=history[-1] if history else None,
            history=history,
        )

    link = data.get("link")
    return StationData(
        station_id=int(data["stationId"]),
        name=str(data.get("stationName") or data["stationId"]).strip(),
        url=link.get("url") if isinstance(link, dict) else None,
        measured_at=parse_measured_at(data.get("lastHour"), now),
        pollutants=pollutants,
    )


async def fetch_json(
    session: aiohttp.ClientSession, url: str, params: dict[str, str] | None = None
) -> Any:
    """Read a JSON document, turning every failure into AirQualityError."""
    try:
        async with session.get(
            url,
            params=params,
            timeout=_TIMEOUT,
            headers={"Accept": "application/json"},
        ) as response:
            response.raise_for_status()
            return await response.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise AirQualityError(f"{type(err).__name__}: {err}") from err


class AirQualityClient:
    """Small async client for the feed."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        """Initialise the client."""
        self._session = session

    async def async_get_station(self, station_id: int) -> StationData:
        """Fetch one station."""
        return parse_station(
            await fetch_json(self._session, f"{API_URL}/{station_id}")
        )
