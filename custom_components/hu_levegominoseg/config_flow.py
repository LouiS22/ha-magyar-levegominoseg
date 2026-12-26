"""Config and options flow: language first, then the data source.

A Home Assistant a saját nyelvén keresi ki a szövegeket. Hogy a választott
nyelv ettől függetlenül érvényesüljön, minden lépésnek nyelvenként külön
azonosítója van, és mindkét fordítási fájl mindkét nyelvet tartalmazza.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryBaseFlow,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from . import entity_source
from .api import AirQualityError
from .const import (
    CONF_ENTITIES,
    CONF_LANGUAGE,
    CONF_SOURCE,
    DEFAULT_LANGUAGE,
    DOMAIN,
    LANGUAGES,
    POLLUTANTS,
    SOURCE_ENTITIES,
    SOURCE_HUNGAROMET,
    SOURCES,
    STATION_ID,
    STATION_NAME,
)
from .coordinator import async_fetch

ENTITIES_SCHEMA = vol.Schema(
    {
        vol.Optional(key): EntitySelector(EntitySelectorConfig(domain="sensor"))
        for key in POLLUTANTS
    }
)


def _language_schema(default: str) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_LANGUAGE, default=default): SelectSelector(
                SelectSelectorConfig(
                    options=[
                        SelectOptionDict(value=code, label=name)
                        for code, name in LANGUAGES.items()
                    ],
                    mode=SelectSelectorMode.LIST,
                )
            )
        }
    )


def _source_schema(default: str, language: str) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_SOURCE, default=default): SelectSelector(
                SelectSelectorConfig(
                    options=list(SOURCES),
                    mode=SelectSelectorMode.LIST,
                    translation_key=f"source_{language}",
                )
            )
        }
    )


class _Steps(ConfigEntryBaseFlow):
    """Steps shared by the first setup and the later changes."""

    _language = DEFAULT_LANGUAGE

    @property
    def _saved(self) -> dict[str, Any]:
        """Return the present options."""
        return {}

    async def _finish(self, options: dict[str, Any]) -> ConfigFlowResult:
        raise NotImplementedError

    async def _language_step(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._language = user_input[CONF_LANGUAGE]
            return await self._source_step()
        return self.async_show_form(
            step_id=step_id,
            data_schema=_language_schema(
                self._saved.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)
            ),
        )

    async def _source_step(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        source = self._saved.get(CONF_SOURCE, SOURCE_HUNGAROMET)
        if user_input is not None:
            source = user_input[CONF_SOURCE]
            if source == SOURCE_ENTITIES:
                return await self._entities_step()
            try:
                await async_fetch(self.hass, user_input)
            except AirQualityError:
                errors["base"] = f"cannot_connect_{self._language}"
            else:
                options = {CONF_LANGUAGE: self._language, CONF_SOURCE: source}
                # A korábban kiválasztott szenzorok váltás után is megmaradnak.
                if entities := self._saved.get(CONF_ENTITIES):
                    options[CONF_ENTITIES] = entities
                return await self._finish(options)
        return self.async_show_form(
            step_id=f"source_{self._language}",
            data_schema=_source_schema(source, self._language),
            errors=errors,
        )

    async def _entities_step(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = {
                field: f"{error}_{self._language}"
                for field, error in entity_source.validate(
                    self.hass, user_input
                ).items()
            }
            if not errors:
                return await self._finish(
                    {
                        CONF_LANGUAGE: self._language,
                        CONF_SOURCE: SOURCE_ENTITIES,
                        CONF_ENTITIES: user_input,
                    }
                )
        suggested = (
            user_input if user_input is not None else self._saved.get(CONF_ENTITIES)
        )
        return self.async_show_form(
            step_id=f"entities_{self._language}",
            data_schema=self.add_suggested_values_to_schema(ENTITIES_SCHEMA, suggested),
            errors=errors,
        )

    async def async_step_source_hu(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the source, in Hungarian."""
        return await self._source_step(user_input)

    async def async_step_source_en(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the source, in English."""
        return await self._source_step(user_input)

    async def async_step_entities_hu(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the sensors, in Hungarian."""
        return await self._entities_step(user_input)

    async def async_step_entities_en(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the sensors, in English."""
        return await self._entities_step(user_input)


class AirQualityConfigFlow(_Steps, ConfigFlow, domain=DOMAIN):
    """Handle the first setup."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AirQualityOptionsFlow:
        """Return the flow behind the gear icon."""
        return AirQualityOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the language."""
        return await self._language_step("user", user_input)

    async def _finish(self, options: dict[str, Any]) -> ConfigFlowResult:
        await self.async_set_unique_id(str(STATION_ID))
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=STATION_NAME,
            # A nyitott oldalak csak újratöltés után ismerik meg a kártyát.
            description=f"reload_{self._language}",
            data={},
            options=options,
        )


class AirQualityOptionsFlow(_Steps, OptionsFlowWithReload):
    """Change the language or the source later."""

    @property
    def _saved(self) -> dict[str, Any]:
        return dict(self.config_entry.options)

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the language."""
        return await self._language_step("init", user_input)

    async def _finish(self, options: dict[str, Any]) -> ConfigFlowResult:
        return self.async_create_entry(data=options)
