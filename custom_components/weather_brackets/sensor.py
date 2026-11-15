"""The brackets sensor."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import WeatherBracketsConfigEntry
from .const import location_name, location_slug
from .coordinator import WeatherBracketsCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WeatherBracketsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([WeatherBracketsSensor(entry.runtime_data, entry)])


class WeatherBracketsSensor(CoordinatorEntity[WeatherBracketsCoordinator], SensorEntity):
    """State = number of days; attribute 'days' = what the cards render."""

    _attr_icon = "mdi:weather-partly-cloudy"
    # Large attribute: keep it out of the recorder database.
    _unrecorded_attributes = frozenset({"days"})

    def __init__(self, coordinator: WeatherBracketsCoordinator, entry: WeatherBracketsConfigEntry) -> None:
        super().__init__(coordinator)
        weather_entity = coordinator.weather_entity
        self._attr_unique_id = entry.entry_id
        self._attr_name = f"{location_name(weather_entity)} brackets"
        # weather.forecast_home -> sensor.home_brackets
        self.entity_id = f"sensor.{location_slug(weather_entity)}_brackets"

    @property
    def native_value(self) -> int:
        return len(self.coordinator.data or [])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "weather_entity": self.coordinator.weather_entity,
            "days": self.coordinator.data or [],
        }
