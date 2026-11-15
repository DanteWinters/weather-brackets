"""Config flow: pick a weather entity. Options flow: days, bracket length, refresh rate."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_ENTITY_ID
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    BRACKET_CHOICES,
    CONF_BRACKET_HOURS,
    CONF_FORECAST_DAYS,
    CONF_UPDATE_MINUTES,
    DEFAULT_OPTIONS,
    DOMAIN,
    MAX_DAYS,
    location_name,
)

OPTIONS_SCHEMA = vol.Schema({
    vol.Required(CONF_FORECAST_DAYS): selector.NumberSelector(
        selector.NumberSelectorConfig(min=1, max=MAX_DAYS, step=1, mode=selector.NumberSelectorMode.SLIDER)
    ),
    vol.Required(CONF_BRACKET_HOURS): selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[selector.SelectOptionDict(value=str(h), label=f"{h} hours") for h in BRACKET_CHOICES],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    ),
    vol.Required(CONF_UPDATE_MINUTES): selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=5, max=180, step=5, unit_of_measurement="min", mode=selector.NumberSelectorMode.BOX
        )
    ),
})


def clean_options(user_input: dict[str, Any]) -> dict[str, int]:
    """Selectors return floats and strings; store plain ints."""
    return {key: int(float(user_input[key])) for key in DEFAULT_OPTIONS}


class WeatherBracketsConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> WeatherBracketsOptionsFlow:
        return WeatherBracketsOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            entity_id = user_input[CONF_ENTITY_ID]
            await self.async_set_unique_id(entity_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=location_name(entity_id),
                data={CONF_ENTITY_ID: entity_id},
                options=dict(DEFAULT_OPTIONS),
            )

        schema = vol.Schema({
            vol.Required(CONF_ENTITY_ID): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="weather")
            )
        })
        return self.async_show_form(step_id="user", data_schema=schema)


class WeatherBracketsOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=clean_options(user_input))

        current = {**DEFAULT_OPTIONS, **self.config_entry.options}
        current[CONF_BRACKET_HOURS] = str(current[CONF_BRACKET_HOURS])
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(OPTIONS_SCHEMA, current),
        )
