"""Diagnostics."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import AirQualityConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: AirQualityConfigEntry
) -> dict[str, Any]:
    """Return diagnostics; the data is public, nothing to redact."""
    coordinator = entry.runtime_data
    return {
        "source": coordinator.source,
        "language": coordinator.language,
        "last_update_success": coordinator.last_update_success,
        "data": asdict(coordinator.data),
    }
