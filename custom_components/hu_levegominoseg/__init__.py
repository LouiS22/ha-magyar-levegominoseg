"""Hungarian air quality integration with a bundled dashboard card."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .const import (
    CARD_FILENAME,
    CARD_URL,
    CONF_ENTITIES,
    DOMAIN,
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
    """Register the card once."""
    card = Path(__file__).parent / "frontend" / CARD_FILENAME
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(card), True)]
    )
    # A tartalomból képzett azonosító miatt a böngésző mindig a friss kártyát tölti be.
    content = await hass.async_add_executor_job(card.read_bytes)
    add_extra_js_url(hass, f"{CARD_URL}?v={sha256(content).hexdigest()[:12]}")
    return True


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
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
