"""Data update coordinator."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import entity_source, open_meteo
from .api import AirQualityClient, AirQualityError, StationData, StationNotFoundError
from .const import (
    CONF_ENTITIES,
    CONF_LANGUAGE,
    CONF_SOURCE,
    DEFAULT_LANGUAGE,
    DOMAIN,
    SOURCE_ENTITIES,
    SOURCE_HUNGAROMET,
    SOURCE_OPEN_METEO,
    STATION_ID,
    UPDATE_INTERVALS,
)

_LOGGER = logging.getLogger(__name__)

type AirQualityConfigEntry = ConfigEntry[AirQualityCoordinator]


def source_of(options: Mapping[str, Any]) -> str:
    """Return the chosen source; entries made before 2.2 have none."""
    return str(options.get(CONF_SOURCE, SOURCE_HUNGAROMET))


def language_of(options: Mapping[str, Any]) -> str:
    """Return the chosen language; entries made before 2.3 have none."""
    return str(options.get(CONF_LANGUAGE, DEFAULT_LANGUAGE))


async def async_fetch(hass: HomeAssistant, options: Mapping[str, Any]) -> StationData:
    """Read the chosen source."""
    source = source_of(options)
    if source == SOURCE_ENTITIES:
        return await entity_source.async_fetch(hass, options.get(CONF_ENTITIES, {}))
    session = async_get_clientsession(hass)
    if source == SOURCE_OPEN_METEO:
        return await open_meteo.async_fetch(session)
    return await AirQualityClient(session).async_get_station(STATION_ID)


class AirQualityCoordinator(DataUpdateCoordinator[StationData]):
    """Poll the chosen source."""

    config_entry: AirQualityConfigEntry

    def __init__(self, hass: HomeAssistant, entry: AirQualityConfigEntry) -> None:
        """Initialise the coordinator."""
        self.source = source_of(entry.options)
        self.language = language_of(entry.options)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {self.source}",
            update_interval=UPDATE_INTERVALS[self.source],
        )

    def async_watch_entities(self) -> CALLBACK_TYPE:
        """Refresh at once when a selected sensor comes back.

        Indításkor a kiválasztott szenzorok gyakran később érkeznek meg.
        """
        missing = (None, STATE_UNAVAILABLE, STATE_UNKNOWN)

        @callback
        def changed(event: Event[EventStateChangedData]) -> None:
            old, new = event.data["old_state"], event.data["new_state"]
            if (old and old.state) in missing and (new and new.state) not in missing:
                self.hass.async_create_task(self.async_request_refresh())

        entities = self.config_entry.options.get(CONF_ENTITIES, {})
        return async_track_state_change_event(
            self.hass, list(entities.values()), changed
        )

    async def _async_update_data(self) -> StationData:
        try:
            return await async_fetch(self.hass, self.config_entry.options)
        except StationNotFoundError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key=f"station_not_found_{self.language}",
            ) from err
        except AirQualityError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key=f"cannot_connect_{self.language}",
                translation_placeholders={"error": str(err)},
            ) from err
