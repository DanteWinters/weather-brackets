"""Fetches forecasts from the chosen weather entity."""
from __future__ import annotations

from datetime import timedelta

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .brackets import build_days
from .const import (
    CONF_BRACKET_HOURS,
    CONF_FORECAST_DAYS,
    CONF_UPDATE_MINUTES,
    DEFAULT_OPTIONS,
    DOMAIN,
    LOGGER,
)


class WeatherBracketsCoordinator(DataUpdateCoordinator[list[dict]]):
    """Polls weather.get_forecasts and builds the brackets."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.options = {**DEFAULT_OPTIONS, **entry.options}
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=timedelta(minutes=self.options[CONF_UPDATE_MINUTES]),
        )
        self.weather_entity: str = entry.data[CONF_ENTITY_ID]

    async def _fetch(self, kind: str) -> list[dict] | None:
        """Return the forecast list, or None if this type isn't available."""
        try:
            response = await self.hass.services.async_call(
                "weather",
                "get_forecasts",
                {"entity_id": self.weather_entity, "type": kind},
                blocking=True,
                return_response=True,
            )
        except (HomeAssistantError, vol.Invalid) as err:
            LOGGER.debug("No %s forecast from %s: %s", kind, self.weather_entity, err)
            return None
        return ((response or {}).get(self.weather_entity) or {}).get("forecast") or []

    async def _async_update_data(self) -> list[dict]:
        hourly = await self._fetch("hourly")
        daily = await self._fetch("daily")
        if hourly is None and daily is None:
            raise UpdateFailed(f"Could not get any forecast from {self.weather_entity}")
        return build_days(
            hourly or [],
            daily or [],
            dt_util.now(),
            bracket_hours=self.options[CONF_BRACKET_HOURS],
            max_days=self.options[CONF_FORECAST_DAYS],
        )
