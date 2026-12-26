"""Alternative source: CAMS model values for Teleki tér from Open-Meteo."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import aiohttp

from .api import AirQualityError, PollutantReading, StationData, fetch_json
from .const import HISTORY_HOURS, LATITUDE, LONGITUDE, STATION_ID, STATION_NAME
from .index import MEAN_HOURS, hourly_levels

API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
INFO_URL = "https://open-meteo.com/en/docs/air-quality-api"
VARIABLES = {
    "pm2_5": "pm2_5",
    "pm10": "pm10",
    "no2": "nitrogen_dioxide",
    "o3": "ozone",
    "so2": "sulphur_dioxide",
    "co": "carbon_monoxide",
}
PARAMS = {
    "latitude": str(LATITUDE),
    "longitude": str(LONGITUDE),
    "hourly": ",".join(VARIABLES.values()),
    # 72 óra idősor és az első órájához is 24 óra átlagolási idő
    "past_days": "4",
    "forecast_days": "1",
    "timeformat": "unixtime",
    "timezone": "GMT",
    "domains": "cams_europe",
}


def parse(payload: Any, now: datetime | None = None) -> StationData:
    """Turn the response into the common format, on the Hungarian index."""
    hourly = payload.get("hourly") if isinstance(payload, dict) else None
    times = hourly.get("time") if isinstance(hourly, dict) else None
    if not isinstance(times, list):
        raise AirQualityError("Unexpected Open-Meteo format")
    limit = (now or datetime.now(timezone.utc)).timestamp()
    # A válaszban a mai nap hátralévő órái is benne vannak, az előrejelzés.
    count = sum(1 for t in times if t <= limit)
    if not count:
        raise AirQualityError("No current Open-Meteo data")
    start = max(0, count - HISTORY_HOURS - MEAN_HOURS + 1)

    pollutants: dict[str, PollutantReading] = {}
    for key, variable in VARIABLES.items():
        series = hourly.get(variable)
        if not isinstance(series, list) or len(series) < count:
            continue
        values = [
            float(v) if isinstance(v, (int, float)) else None
            for v in series[start:count]
        ]
        history = hourly_levels(key, values, HISTORY_HOURS)
        pollutants[key] = PollutantReading(values[-1], history[-1], history)
    if all(p.value is None for p in pollutants.values()):
        raise AirQualityError("No current Open-Meteo data")
    return StationData(
        station_id=STATION_ID,
        name=STATION_NAME,
        url=INFO_URL,
        measured_at=datetime.fromtimestamp(times[count - 1], timezone.utc),
        pollutants=pollutants,
    )


async def async_fetch(session: aiohttp.ClientSession) -> StationData:
    """Fetch the model values."""
    return parse(await fetch_json(session, API_URL, PARAMS))
