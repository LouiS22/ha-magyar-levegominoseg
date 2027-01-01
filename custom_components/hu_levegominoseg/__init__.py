"""Hungarian air quality integration with a bundled dashboard card."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CARD_URL,
    CONF_ENTITIES,
    DOMAIN,
    FRONTEND_DIR,
    FRONTEND_URL,
    POLLUTANTS,
    SOURCE_ENTITIES,
    SOURCE_POLLUTANTS,
    STATION_ID,
    STATION_NAME,
)
from .coordinator import AirQualityConfigEntry, AirQualityCoordinator, language_of

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the folder of the card; a static path can't be removed later."""
    path = str(Path(__file__).parent / FRONTEND_DIR)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, path, False)]
    )
    return True


async def _async_card_url(hass: HomeAssistant) -> str:
    """Return the script URL; the version makes browsers load the new file."""
    integration = await async_get_integration(hass, DOMAIN)
    return f"{CARD_URL}?v={integration.version}"


def _remove_unused_entities(hass: HomeAssistant, entry: AirQualityConfigEntry) -> None:
    """Drop the sensors that the present source does not offer."""
    source = entry.runtime_data.source
    offered = SOURCE_POLLUTANTS.get(source, entry.options.get(CONF_ENTITIES, {}))
    registry = er.async_get(hass)
    for key in POLLUTANTS:
        if key in offered or key in entry.runtime_data.data.pollutants:
            continue
        if entity_id := registry.async_get_entity_id(
            Platform.SENSOR, DOMAIN, f"{STATION_ID}_{key}"
        ):
            registry.async_remove(entity_id)


async def async_setup_entry(hass: HomeAssistant, entry: AirQualityConfigEntry) -> bool:
    """Set up the station."""
    # Egy korai, nem publikus változatban más állomást is fel lehetett venni.
    if entry.unique_id != str(STATION_ID):
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key=f"other_station_{language_of(entry.options)}",
            translation_placeholders={"station": STATION_NAME},
        )
    # Az első lekérdezés előtt: a kártya akkor is betöltődik, ha a forrás
    # éppen nem érhető el, és ki tudja írni, hogy nincs adat.
    add_extra_js_url(hass, await _async_card_url(hass))

    coordinator = AirQualityCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    _remove_unused_entities(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if coordinator.source == SOURCE_ENTITIES:
        entry.async_on_unload(coordinator.async_watch_entities())
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AirQualityConfigEntry) -> bool:
    """Unload the station."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        remove_extra_js_url(hass, await _async_card_url(hass))
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: AirQualityConfigEntry) -> None:
    """Stop loading the card; a failed setup is never unloaded."""
    remove_extra_js_url(hass, await _async_card_url(hass))
