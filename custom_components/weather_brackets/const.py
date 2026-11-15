"""Constants for Weather Brackets."""
from __future__ import annotations

import logging

DOMAIN = "weather_brackets"
LOGGER = logging.getLogger(__package__)

SERVICE_REFRESH = "refresh"

# Options (Settings > Devices & services > Weather Brackets > Configure).
CONF_FORECAST_DAYS = "forecast_days"
CONF_BRACKET_HOURS = "bracket_hours"
CONF_UPDATE_MINUTES = "update_minutes"

MAX_DAYS = 10
BRACKET_CHOICES = (3, 4, 6, 8, 12)  # must divide 24
DEFAULT_OPTIONS = {
    CONF_FORECAST_DAYS: MAX_DAYS,
    CONF_BRACKET_HOURS: 6,
    CONF_UPDATE_MINUTES: 30,
}

VERSION = "1.3.1"
CARD_URL = "/weather_brackets/weather-brackets-card.js"


def location_slug(weather_entity_id: str) -> str:
    """weather.forecast_home -> 'home', weather.farm -> 'farm'."""
    object_id = weather_entity_id.split(".", 1)[-1]
    return object_id.removeprefix("forecast_") or object_id


def location_name(weather_entity_id: str) -> str:
    """weather.forecast_home -> 'Home'."""
    return location_slug(weather_entity_id).replace("_", " ").title()
