"""Turn hourly + daily forecasts into fixed-length brackets (6 hours by default) per day."""
from __future__ import annotations

from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from homeassistant.util import dt as dt_util

from .const import CONF_BRACKET_HOURS, DEFAULT_OPTIONS, MAX_DAYS

RANK = {
    "lightning-rainy": 9, "lightning": 8, "hail": 8, "snowy-rainy": 7,
    "snowy": 7, "pouring": 6, "rainy": 5,
}
ICONS = {
    "sunny": "mdi:weather-sunny", "clear-night": "mdi:weather-night",
    "partlycloudy": "mdi:weather-partly-cloudy",
    "night-partly-cloudy": "mdi:weather-night-partly-cloudy",
    "cloudy": "mdi:weather-cloudy", "fog": "mdi:weather-fog",
    "rainy": "mdi:weather-rainy", "pouring": "mdi:weather-pouring",
    "lightning": "mdi:weather-lightning",
    "lightning-rainy": "mdi:weather-lightning-rainy",
    "hail": "mdi:weather-hail", "snowy": "mdi:weather-snowy",
    "snowy-rainy": "mdi:weather-snowy-rainy", "windy": "mdi:weather-windy",
    "windy-variant": "mdi:weather-windy-variant",
    "exceptional": "mdi:alert-outline",
}
COLORS = {
    "sunny": "#f5b942", "clear-night": "#d8cfa0", "partlycloudy": "#e0c070",
    "night-partly-cloudy": "#c9c2a0", "cloudy": "#b8c0cc", "fog": "#9aa5b1",
    "rainy": "#5aa0e6", "pouring": "#4a8fd6", "lightning": "#f0c040",
    "lightning-rainy": "#5aa0e6", "hail": "#8fb8e0", "snowy": "#dbe9f5",
    "snowy-rainy": "#c0d8ee",
}
DEFAULT_ICON = "mdi:weather-cloudy"
DEFAULT_COLOR = "#b8c0cc"


def _round(value: Any, places: int = 0) -> int | float | str:
    """Round half up (like Jinja's round); '' when missing."""
    if value is None:
        return ""
    try:
        quant = Decimal(1).scaleb(-places)
        result = Decimal(str(value)).quantize(quant, rounding=ROUND_HALF_UP)
    except (ArithmeticError, ValueError):
        return ""
    return int(result) if places == 0 else float(result)


def _num(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def _local(value: Any) -> datetime | None:
    if isinstance(value, str):
        value = dt_util.parse_datetime(value)
    if not isinstance(value, datetime):
        return None
    return dt_util.as_local(value)


def _label(day: datetime, today: date) -> str:
    text = f"{day.day}. {day.strftime('%B')}"
    return f"Today {text}" if day.date() == today else f"{day.strftime('%A')} {text}"


def _bracket_row(d0: datetime, items: list[dict], first: bool, size: int) -> dict:
    block = d0.hour // size
    total = 0.0
    worst, worst_cond = 0, ""
    tmax = tmin = wmax = None

    for it in items:
        total += _num(it.get("precipitation")) or 0.0
        rank = RANK.get(it.get("condition"), 0)
        if rank > worst:
            worst, worst_cond = rank, it.get("condition")
        temp = _num(it.get("temperature"))
        if temp is not None:
            tmax = temp if tmax is None else max(tmax, temp)
            tmin = temp if tmin is None else min(tmin, temp)
        wind = _num(it.get("wind_speed"))
        if wind is not None:
            wmax = wind if wmax is None else max(wmax, wind)

    # Most frequent non-precipitation condition (first one wins ties).
    conds = [it.get("condition") for it in items]
    mode_cond, mode_n = "", 0
    for cond in dict.fromkeys(conds):
        if cond and RANK.get(cond, 0) == 0:
            count = conds.count(cond)
            if count > mode_n:
                mode_cond, mode_n = cond, count

    if worst >= 8 or (worst >= 5 and total >= 0.3):
        cond = worst_cond
    else:
        cond = mode_cond or worst_cond or "cloudy"

    # Night when the middle of the bracket falls before 06:00 or from 18:00.
    mid = block * size + size / 2
    night = mid < 6 or mid >= 18
    if cond in ("sunny", "clear-night"):
        cond = "clear-night" if night else "sunny"
    elif cond == "partlycloudy" and night:
        cond = "night-partly-cloudy"

    start = d0.hour if first else block * size
    end = (block * size + size) % 24
    return {
        "range": f"{start:02d}–{end:02d}",
        "icon": ICONS.get(cond, DEFAULT_ICON),
        "color": COLORS.get(cond, DEFAULT_COLOR),
        "temp": _round(tmax),
        "precip": _round(total, 1),
        "wind": _round(wmax),
    }


def build_days(
    hourly: list[dict],
    daily: list[dict],
    now: datetime,
    bracket_hours: int = DEFAULT_OPTIONS[CONF_BRACKET_HOURS],
    max_days: int = MAX_DAYS,
) -> list[dict]:
    """Build the same 'days' structure the template sensor produced."""
    if 24 % bracket_hours:
        raise ValueError(f"bracket_hours must divide 24, got {bracket_hours}")
    today = dt_util.as_local(now).date()

    # Group consecutive hourly entries by (local date, bracket).
    groups: list[tuple[datetime, list[dict]]] = []
    key = None
    for it in hourly:
        local = _local(it.get("datetime"))
        if local is None:
            continue
        k = (local.date(), local.hour // bracket_hours)
        if k != key:
            groups.append((local, [it]))
            key = k
        else:
            groups[-1][1].append(it)

    days: list[dict] = []
    rows: list[dict] = []
    cur_date: date | None = None
    label = ""
    day_count = 0
    first = True

    for d0, items in groups:
        if d0.date() != cur_date:
            if rows and day_count <= max_days:
                days.append({"label": label, "rows": rows})
            rows = []
            cur_date = d0.date()
            day_count += 1
            label = _label(d0, today)
        if day_count > max_days:
            continue
        rows.append(_bracket_row(d0, items, first, bracket_hours))
        first = False

    if rows and day_count <= max_days:
        days.append({"label": label, "rows": rows})

    # Fill the remaining days from the daily forecast as "All day" rows.
    for it in daily:
        local = _local(it.get("datetime"))
        if local is None or len(days) >= max_days:
            continue
        if cur_date is not None and local.date() <= cur_date:
            continue
        cond = it.get("condition")
        days.append({
            "label": _label(local, today),
            "rows": [{
                "range": "All day",
                "icon": ICONS.get(cond, DEFAULT_ICON),
                "color": COLORS.get(cond, DEFAULT_COLOR),
                "temp": _round(it.get("temperature")),
                "low": _round(it.get("templow")),
                "precip": _round(_num(it.get("precipitation")) or 0.0, 1),
                "wind": _round(it.get("wind_speed")),
            }],
        })
        cur_date = local.date()

    return days
