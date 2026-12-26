"""Alternative source: sensors that already exist in Home Assistant."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
import math
from typing import Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .api import AirQualityError, PollutantReading, StationData
from .const import DOMAIN, HISTORY_HOURS, POLLUTANTS, STATION_ID
from .index import MEAN_HOURS, hourly_levels

# A Unicode két µ jelét is elfogadjuk.
UNIT_FACTORS = {"µg/m³": 1.0, "μg/m³": 1.0, "mg/m³": 1000.0}


def validate(hass: HomeAssistant, entities: Mapping[str, str]) -> dict[str, str]:
    """Return an error key for each entity that can't be used."""
    if not entities:
        return {"base": "no_entities"}
    errors: dict[str, str] = {}
    registry = er.async_get(hass)
    for key, entity_id in entities.items():
        entry = registry.async_get(entity_id)
        state = hass.states.get(entity_id)
        if entry and entry.platform == DOMAIN:
            errors[key] = "own_entity"
        elif state is None:
            errors[key] = "entity_not_found"
        elif state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) not in UNIT_FACTORS:
            errors[key] = "wrong_unit"
    return errors


def _current(hass: HomeAssistant, entity_id: str) -> tuple[float | None, float]:
    """Return the present value in µg/m³ and the unit factor."""
    if (state := hass.states.get(entity_id)) is None:
        return None, 1.0
    factor = UNIT_FACTORS.get(state.attributes.get(ATTR_UNIT_OF_MEASUREMENT, ""))
    if factor is None:
        return None, 1.0
    try:
        value = float(state.state) * factor
    except ValueError:
        return None, factor
    return (value if math.isfinite(value) else None), factor


async def async_fetch(hass: HomeAssistant, entities: Mapping[str, str]) -> StationData:
    """Combine the present states with the hourly means of the recorder."""
    if not entities:
        raise AirQualityError("No sensors selected")
    hour = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
    slots = HISTORY_HOURS + MEAN_HOURS - 1
    start = hour - timedelta(hours=slots - 1)

    rows: Mapping[str, list[Any]] = {}
    if "recorder" in hass.config.components:
        rows = await get_instance(hass).async_add_executor_job(
            statistics_during_period,
            hass,
            start,
            None,
            set(entities.values()),
            "hour",
            None,
            {"mean"},
        )

    pollutants: dict[str, PollutantReading] = {}
    for key in POLLUTANTS:
        if (entity_id := entities.get(key)) is None:
            continue
        value, factor = _current(hass, entity_id)
        values: list[float | None] = [None] * slots
        for row in rows.get(entity_id, []):
            slot = round((row["start"] - start.timestamp()) / 3600)
            if 0 <= slot < slots and (mean := row.get("mean")) is not None:
                values[slot] = mean * factor
        # A folyó óráról még nincs átlag, ott a pillanatnyi érték áll.
        values[-1] = value
        history = hourly_levels(key, values, HISTORY_HOURS)
        pollutants[key] = PollutantReading(value, history[-1], history)
    return StationData(
        station_id=STATION_ID,
        name="",
        url=None,
        measured_at=hour,
        pollutants=pollutants,
    )
