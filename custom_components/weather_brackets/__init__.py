"""Weather Brackets: fixed-length forecast brackets for any weather entity."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import CONF_ENTITY_ID, Platform
from homeassistant.core import Event, HomeAssistant, ServiceCall, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.typing import ConfigType

from .const import CARD_URL, DOMAIN, SERVICE_REFRESH, VERSION
from .coordinator import WeatherBracketsCoordinator

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type WeatherBracketsConfigEntry = ConfigEntry[WeatherBracketsCoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the refresh service and the dashboard card."""

    async def _refresh(call: ServiceCall) -> None:
        for entry in hass.config_entries.async_entries(DOMAIN):
            if entry.state is ConfigEntryState.LOADED:
                await entry.runtime_data.async_request_refresh()

    hass.services.async_register(DOMAIN, SERVICE_REFRESH, _refresh)

    # Serve and auto-load the Lovelace card (no manual resource needed).
    card_file = Path(__file__).parent / "www" / "weather-brackets-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(card_file), True)]
    )
    add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: WeatherBracketsConfigEntry) -> bool:
    coordinator = WeatherBracketsCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    # Rebuild soon after the weather entity itself updates (debounced).
    @callback
    def _weather_changed(event: Event) -> None:
        hass.async_create_task(coordinator.async_request_refresh())

    entry.async_on_unload(
        async_track_state_change_event(hass, [entry.data[CONF_ENTITY_ID]], _weather_changed)
    )

    # Options changed in the UI: rebuild the coordinator with the new settings.
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: WeatherBracketsConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: WeatherBracketsConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
