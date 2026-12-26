"""Sensors of the Hungarian air quality integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTRIBUTIONS,
    DOMAIN,
    LEVELS,
    POLLUTANTS,
    SOURCE_ENTITIES,
    SOURCE_HUNGAROMET,
    SOURCE_OPEN_METEO,
    STATION_ID,
    STATION_NAME,
)
from .coordinator import AirQualityConfigEntry, AirQualityCoordinator

try:
    from homeassistant.const import UnitOfDensity

    MICROGRAMS_PER_CUBIC_METER = UnitOfDensity.MICROGRAMS_PER_CUBIC_METER
except ImportError:  # régebbi Home Assistant
    from homeassistant.const import (
        CONCENTRATION_MICROGRAMS_PER_CUBIC_METER as MICROGRAMS_PER_CUBIC_METER,
    )

PARALLEL_UPDATES = 0

_DEVICE_CLASSES: dict[str, SensorDeviceClass] = {
    "pm2_5": SensorDeviceClass.PM25,
    "pm10": SensorDeviceClass.PM10,
    "no2": SensorDeviceClass.NITROGEN_DIOXIDE,
    "o3": SensorDeviceClass.OZONE,
    "so2": SensorDeviceClass.SULPHUR_DIOXIDE,
    "co": SensorDeviceClass.CO,
}

INDEX = SensorEntityDescription(
    key="index",
    translation_key="index",
    device_class=SensorDeviceClass.ENUM,
    options=list(LEVELS),
)
MEASURED_AT = SensorEntityDescription(
    key="measured_at",
    translation_key="measured_at",
    device_class=SensorDeviceClass.TIMESTAMP,
    entity_category=EntityCategory.DIAGNOSTIC,
)


# forrás: (eszköz neve, gyártó, típus)
_DEVICES: dict[str, tuple[str, str | None, str]] = {
    SOURCE_HUNGAROMET: (STATION_NAME, "HungaroMet", "Automata mérőállomás"),
    SOURCE_OPEN_METEO: (STATION_NAME, "Open-Meteo", "CAMS levegőminőségi modell"),
    SOURCE_ENTITIES: ("Saját szenzorok", None, "Home Assistant szenzorok"),
}


def _level_name(level: int | None) -> str | None:
    return None if level is None else LEVELS[level - 1]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirQualityConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            IndexSensor(coordinator, INDEX),
            MeasuredAtSensor(coordinator, MEASURED_AT),
            *(
                PollutantSensor(coordinator, key)
                for key in POLLUTANTS
                if key in coordinator.data.pollutants
            ),
        ]
    )


class AirQualityEntity(CoordinatorEntity[AirQualityCoordinator], SensorEntity):
    """Common base."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: AirQualityCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{STATION_ID}_{description.key}"
        self._attr_attribution = ATTRIBUTIONS[coordinator.source]
        name, manufacturer, model = _DEVICES[coordinator.source]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(STATION_ID))},
            name=name,
            manufacturer=manufacturer,
            model=model,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=coordinator.data.url,
        )


class IndexSensor(AirQualityEntity):
    """Overall index; carries everything the card draws."""

    # A 72 órás sor csak a kártyának kell, az adatbázisba ne kerüljön.
    _unrecorded_attributes = frozenset({"pollutants", "measured_at", "url", "source"})

    @property
    def native_value(self) -> str | None:
        """Return the category."""
        return _level_name(self.coordinator.data.level)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the details used by the card."""
        data = self.coordinator.data
        return {
            "source": self.coordinator.source,
            "url": data.url,
            "level": data.level,
            "dominant_pollutant": data.dominant,
            "measured_at": data.measured_at.isoformat() if data.measured_at else None,
            "pollutants": {
                key: {
                    "value": reading.value,
                    "level": reading.level,
                    # Egy karakter egy óra, 0 = nincs adat.
                    "history": "".join(str(level or 0) for level in reading.history),
                }
                for key, reading in data.pollutants.items()
            },
        }


class MeasuredAtSensor(AirQualityEntity):
    """Time of the latest measurement."""

    @property
    def native_value(self) -> Any:
        """Return the timestamp."""
        return self.coordinator.data.measured_at


class PollutantSensor(AirQualityEntity):
    """Concentration of one pollutant."""

    def __init__(self, coordinator: AirQualityCoordinator, key: str) -> None:
        """Initialise the entity."""
        super().__init__(
            coordinator,
            SensorEntityDescription(
                key=key,
                translation_key=key,
                device_class=_DEVICE_CLASSES.get(key),
                native_unit_of_measurement=MICROGRAMS_PER_CUBIC_METER,
                state_class=SensorStateClass.MEASUREMENT,
                suggested_display_precision=0 if key in ("co", "pm10", "pm2_5") else 1,
            ),
        )

    @property
    def native_value(self) -> float | None:
        """Return the hourly mean."""
        reading = self.coordinator.data.pollutants.get(self.entity_description.key)
        return reading.value if reading else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the official category of this pollutant."""
        reading = self.coordinator.data.pollutants.get(self.entity_description.key)
        return {"category": _level_name(reading.level) if reading else None}
