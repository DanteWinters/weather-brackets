# Weather Brackets

A Home Assistant integration and dashboard card that turn any weather entity's forecast into short time brackets per day (6 hours by default): the most relevant condition, the high temperature, total rain and the strongest wind for each bracket.

```
Today 12. November
  22–00   🌙   29°            9
Friday 13. November
  00–06   🌙   24°           12
  06–12   ☀️   37°           12
  12–18   🌧   40°   1.8     14
  18–00   🌙   38°           13
```

## Requirements

- Home Assistant 2024.12 or newer.
- A weather entity that provides an hourly forecast (for example Met.no, which Home Assistant sets up as `weather.forecast_home`). Days past the end of the hourly forecast are filled in from the daily forecast as "All day" rows.

## Installation

### HACS

1. In HACS, open the menu (⋮) → **Custom repositories**.
2. Add `https://github.com/DanteWinters/weather-brackets` with the type **Integration**.
3. Find **Weather Brackets** in HACS, download it, and restart Home Assistant.

### Manual

Copy `custom_components/weather_brackets` into the `custom_components` folder of your Home Assistant config, then restart Home Assistant.

## Setup

**Settings → Devices & services → Add integration → Weather Brackets**, then pick a weather entity. Add it once per location.

Under **Configure** you can change:

| Option | Default | |
|---|---|---|
| Days to show | 10 | 1–10 days. |
| Bracket length | 6 hours | 3, 4, 6, 8 or 12 hours. |
| Refresh every | 30 min | The brackets also rebuild whenever the weather entity updates. |

## Sensor

Each location gets a sensor named after the weather entity, e.g. `weather.forecast_home` → `sensor.home_brackets`.

- **State:** the number of days in the forecast.
- **`days` attribute:** a list of days, each with a `label` and `rows` (`range`, `icon`, `color`, `temp`, `precip`, `wind`, and `low` on "All day" rows). This is what the card renders, and it can be used in templates. It is kept out of the recorder database.

The action `weather_brackets.refresh` re-fetches the forecasts for every location.

## Card

The card is loaded automatically by the integration, with no dashboard resource to add. Add it from **Add card → Weather Brackets Card** and configure it in the UI editor, or in YAML:

```yaml
type: custom:weather-brackets-card
entity: sensor.home_brackets
show: brackets   # all (default), brackets or days
count: 4         # how many brackets or days, when show isn't 'all'
tap_action:
  action: more-info
```

| Option | | |
|---|---|---|
| `entity` | required | A brackets sensor. |
| `show` | optional | `all` shows everything; `brackets` or `days` limits it to `count` of them. |
| `count` | optional | Default `2`. |
| `tap_action`, `hold_action`, `double_tap_action` | optional | Standard Home Assistant [actions](https://www.home-assistant.io/dashboards/actions/). |

## How a bracket is chosen

Each bracket shows the most frequent condition in it, unless it contains thunder or hail, or rain/snow adding up to at least 0.3 mm; then the most severe of those is shown. Clear and partly cloudy brackets at night use the night icons. Temperature and wind are the highest values in the bracket, and rain is the total.

## License

MIT, see [LICENSE](LICENSE).
