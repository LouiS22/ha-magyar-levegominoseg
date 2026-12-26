"""Config and options flow: choose where the values come from."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from . import entity_source
from .api import AirQualityError
from .const import (
    CONF_ENTITIES,
    CONF_SOURCE,
    DOMAIN,
    POLLUTANTS,
    SOURCE_ENTITIES,
    SOURCES,
    STATION_ID,
    STATION_NAME,
)
from .coordinator import async_fetch, source_of


def _source_schema(default: str) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_SOURCE, default=default): SelectSelector(
                SelectSelectorConfig(
                    options=list(SOURCES),
                    mode=SelectSelectorMode.LIST,
                    translation_key="source",
                )
            )
        }
    )


ENTITIES_SCHEMA = vol.Schema(
    {
        vol.Optional(key): EntitySelector(EntitySelectorConfig(domain="sensor"))
        for key in POLLUTANTS
    }
)


async def _check(hass: HomeAssistant, options: dict[str, Any]) -> dict[str, str]:
    """Try the source before saving it."""
    try:
        await async_fetch(hass, options)
    except AirQualityError:
        return {"base": "cannot_connect"}
    return {}


class AirQualityConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the first setup."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AirQualityOptionsFlow:
        """Return the flow behind the gear icon."""
        return AirQualityOptionsFlow()

    async def _create(self, options: dict[str, Any]) -> ConfigFlowResult:
        await self.async_set_unique_id(str(STATION_ID))
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=STATION_NAME,
            # A nyitott oldalak csak újratöltés után ismerik meg a kártyát.
            description="reload",
            data={},
            options=options,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the source."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_SOURCE] == SOURCE_ENTITIES:
                return await self.async_step_entities()
            if not (errors := await _check(self.hass, user_input)):
                return await self._create(user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=_source_schema((user_input or {}).get(CONF_SOURCE, SOURCES[0])),
            errors=errors,
        )

    async def async_step_entities(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the sensors."""
        errors: dict[str, str] = {}
        if user_input is not None and not (
            errors := entity_source.validate(self.hass, user_input)
        ):
            return await self._create(
                {CONF_SOURCE: SOURCE_ENTITIES, CONF_ENTITIES: user_input}
            )
        return self.async_show_form(
            step_id="entities",
            data_schema=self.add_suggested_values_to_schema(
                ENTITIES_SCHEMA, user_input
            ),
            errors=errors,
        )


class AirQualityOptionsFlow(OptionsFlowWithReload):
    """Switch the source later."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the source."""
        errors: dict[str, str] = {}
        # A korábban kiválasztott szenzorok váltás után is megmaradnak.
        saved = self.config_entry.options.get(CONF_ENTITIES, {})
        if user_input is not None:
            if user_input[CONF_SOURCE] == SOURCE_ENTITIES:
                return await self.async_step_entities()
            if not (errors := await _check(self.hass, user_input)):
                return self.async_create_entry(
                    data={**user_input, **({CONF_ENTITIES: saved} if saved else {})}
                )
        current = (user_input or {}).get(
            CONF_SOURCE, source_of(self.config_entry.options)
        )
        return self.async_show_form(
            step_id="init", data_schema=_source_schema(current), errors=errors
        )

    async def async_step_entities(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the sensors."""
        errors: dict[str, str] = {}
        if user_input is not None and not (
            errors := entity_source.validate(self.hass, user_input)
        ):
            return self.async_create_entry(
                data={CONF_SOURCE: SOURCE_ENTITIES, CONF_ENTITIES: user_input}
            )
        suggested = (
            user_input
            if user_input is not None
            else self.config_entry.options.get(CONF_ENTITIES, {})
        )
        return self.async_show_form(
            step_id="entities",
            data_schema=self.add_suggested_values_to_schema(ENTITIES_SCHEMA, suggested),
            errors=errors,
        )
