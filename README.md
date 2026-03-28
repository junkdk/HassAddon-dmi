# DMI Weather for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![GitHub release](https://img.shields.io/github/release/junkdk/HassAddon-dmi.svg)](https://git.oom.dk/junkdk/HassAddon-dmi/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A full-featured **Home Assistant custom integration** for weather data from **DMI** (Danmarks Meteorologiske Institut / Danish Meteorological Institute).

Get accurate, hyper-local Danish weather data powered by DMI's official [Open Data API](https://www.dmi.dk/friedata/) — completely **free, no API key required**.

---

## Features

- **Current conditions** from the nearest (or manually chosen) DMI observation station
- **Hourly forecast** up to 48 hours ahead — from the HARMONIE weather model
- **Daily forecast** up to 7 days ahead — aggregated from HARMONIE
- Full **weather entity** compatible with all HA weather cards and automations
- **14 sensor entities** for detailed observation data
- Automatic nearest-station detection based on your HA coordinates
- Configurable update interval (5–60 minutes)
- Supports **English** and **Danish** (Dansk) UI
- No API key, no account, no cost — 100% open data

---

## Supported Entities

### Weather Entity

The main `weather.dmi_weather` entity provides:

| Attribute | Description |
|---|---|
| State | Current weather condition (sunny, cloudy, rainy, snowy, etc.) |
| Temperature | Current temperature (°C) |
| Humidity | Relative humidity (%) |
| Pressure | Sea-level atmospheric pressure (hPa) |
| Wind speed | 10-minute mean wind speed (m/s) |
| Wind bearing | Wind direction (degrees) |
| Wind gust | Maximum 3-second wind gust (m/s) |
| Precipitation | 1-hour accumulated precipitation (mm) |
| Cloud coverage | Sky fraction covered by clouds (%) |
| Visibility | Horizontal visibility (km) |
| Hourly forecast | Up to 48-hour hourly forecast |
| Daily forecast | Up to 7-day daily forecast |

### Sensor Entities

| Sensor | Unit | Description |
|---|---|---|
| Temperature | °C | Air temperature at 2m |
| Dew Point | °C | Dew point temperature |
| Humidity | % | Relative humidity |
| Pressure | hPa | Sea-level atmospheric pressure |
| Wind Speed | m/s | 10-min mean wind speed |
| Wind Direction | ° | Wind direction (0–360°) |
| Wind Gust | m/s | Maximum 3-second gust |
| Precipitation | mm | 1-hour accumulated precipitation |
| Cloud Cover | % | Cloud coverage |
| Cloud Height | m | Height to lowest cloud layer |
| Visibility | m | Horizontal visibility |
| Solar Radiation | W/m² | Global solar radiation (1-hour mean) |
| Station ID | — | ID of the observation station in use |
| Station Name | — | Name of the observation station |

---

## Data Sources

This integration uses two DMI Open Data endpoints:

### 1. Meteorological Observation API
- **URL:** `https://opendataapi.dmi.dk/v2/metObs`
- **Purpose:** Current weather conditions from physical DMI observation stations
- **Coverage:** Denmark, Greenland, Faroe Islands, and surrounding seas
- **Update frequency:** Station observations are typically available every 10 minutes

### 2. HARMONIE Forecast EDR API
- **URL:** `https://opendataapi.dmi.dk/v1/forecastedr`
- **Purpose:** Short-range numerical weather prediction (NWP) model
- **Model:** HARMONIE-DINI (high-resolution limited-area model)
- **Coverage:** Denmark and northern Europe
- **Update frequency:** Multiple model runs per day; always uses the latest run

> Both APIs are completely free and do not require registration or API keys as of December 2025.

---

## Installation

### Option 1: HACS (Recommended)

1. Open **HACS** in your Home Assistant
2. Go to **Integrations**
3. Click the three dots menu (⋮) → **Custom repositories**
4. Add repository URL: `https://git.oom.dk/junkdk/HassAddon-dmi`
5. Category: **Integration**
6. Click **Add**
7. Search for **"DMI Weather"** and click **Download**
8. Restart Home Assistant

### Option 2: Manual Installation

1. Download the latest release from [Releases](https://git.oom.dk/junkdk/HassAddon-dmi/releases)
2. Copy the `custom_components/dmi_weather` folder into your HA `config/custom_components/` directory
3. Restart Home Assistant

---

## Configuration

After installation, add the integration through the UI:

1. Go to **Settings** → **Devices & Services**
2. Click **+ Add Integration**
3. Search for **"DMI Weather"**
4. Fill in the configuration form:

| Field | Required | Description |
|---|---|---|
| **Name** | No | Display name (default: "DMI Weather") |
| **Latitude** | No | Defaults to your HA location |
| **Longitude** | No | Defaults to your HA location |
| **Station ID** | No | Leave blank for automatic nearest station |
| **Update interval** | No | Minutes between data refreshes (default: 10) |

### Finding a Station ID

If you want to specify a particular observation station:

1. Visit the [DMI Station API](https://opendataapi.dmi.dk/v2/metObs/collections/station/items?status=Active&limit=300)
2. Find your preferred station in the response
3. Copy its `stationId` value (e.g., `06180` for Copenhagen / Kastrup)

**Common Danish stations:**

| Station ID | Location |
|---|---|
| 06180 | Copenhagen / Kastrup |
| 06186 | Roskilde |
| 06190 | Bornholm / Rønne |
| 06074 | Billund |
| 06030 | Skagen |
| 06041 | Thyborøn |
| 06060 | Aarhus |
| 06096 | Odense |
| 06156 | Anholt |
| 06193 | Gedser |

---

## Weather Conditions

The integration maps DMI/WMO weather codes and observation data to standard Home Assistant weather conditions:

| Condition | Description |
|---|---|
| `sunny` | Clear sky, few or no clouds |
| `partlycloudy` | Partly cloudy |
| `cloudy` | Mostly or fully overcast |
| `fog` | Fog or low visibility |
| `rainy` | Rain or drizzle |
| `snowy` | Snow |
| `snowy-rainy` | Sleet / mixed precipitation |
| `hail` | Hail |
| `lightning-rainy` | Thunderstorm |
| `windy` | Dust/sandstorm or strong wind event |

---

## Automation Examples

### Notify when it starts raining

```yaml
automation:
  - alias: "Alert: Rain starting"
    trigger:
      - platform: state
        entity_id: weather.dmi_weather
        to: "rainy"
    action:
      - service: notify.mobile_app
        data:
          message: "It's starting to rain! {{ states('sensor.dmi_weather_precipitation') }} mm/h"
```

### Close garden awning when wind is strong

```yaml
automation:
  - alias: "Awning: Auto-retract on high wind"
    trigger:
      - platform: numeric_state
        entity_id: sensor.dmi_weather_wind_gust
        above: 10
    action:
      - service: cover.close_cover
        target:
          entity_id: cover.garden_awning
```

### Daily weather briefing

```yaml
automation:
  - alias: "Morning weather briefing"
    trigger:
      - platform: time
        at: "07:30:00"
    action:
      - service: tts.speak
        data:
          message: >
            Good morning! Today's weather: {{ states('weather.dmi_weather') }}.
            Temperature {{ state_attr('weather.dmi_weather', 'temperature') }}°C,
            wind {{ state_attr('weather.dmi_weather', 'wind_speed') }} m/s.
```

---

## Lovelace Card Examples

### Weather Card

```yaml
type: weather-forecast
entity: weather.dmi_weather
forecast_type: daily
```

### Gauge Cards for Wind

```yaml
type: gauge
entity: sensor.dmi_weather_wind_speed
name: Wind Speed
unit: m/s
min: 0
max: 30
severity:
  green: 0
  yellow: 10
  red: 20
```

### Glance Card with Sensors

```yaml
type: glance
title: DMI Weather
entities:
  - entity: sensor.dmi_weather_temperature
    name: Temperature
  - entity: sensor.dmi_weather_humidity
    name: Humidity
  - entity: sensor.dmi_weather_wind_speed
    name: Wind
  - entity: sensor.dmi_weather_precipitation
    name: Rain
  - entity: sensor.dmi_weather_pressure
    name: Pressure
  - entity: sensor.dmi_weather_visibility
    name: Visibility
```

---

## Troubleshooting

### No data / sensors show "Unknown"

- Check your Home Assistant logs for errors under the `dmi_weather` domain
- Verify your internet connection can reach `opendataapi.dmi.dk`
- If you specified a Station ID, make sure it's a valid active station
- Some stations do not report all parameters — this is normal

### Forecast not showing

- HARMONIE forecast data is only available for Denmark and surrounding areas
- The forecast endpoint may briefly be unavailable during model transitions (new run being computed)
- Check logs: the integration will log a warning if the forecast fetch fails, but will still show current conditions

### Wrong nearest station

- Specify the correct station ID manually in the integration options
- You can find station IDs at: `https://opendataapi.dmi.dk/v2/metObs/collections/station/items?status=Active`

### Update interval too slow

- Go to **Settings** → **Devices & Services** → **DMI Weather** → **Configure**
- Lower the update interval (minimum is 5 minutes)
- Note: DMI station observations are typically updated every 10 minutes, so fetching more often won't give you more current data

---

## API Information

This integration uses the **DMI Open Data API** (`opendataapi.dmi.dk`):

- **Authentication:** None required
- **Rate limit:** 500 requests per 5 seconds
- **Availability:** 24/7, maintained by DMI
- **License:** [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Documentation:** [https://www.dmi.dk/friedata/](https://www.dmi.dk/friedata/)

> Note: The legacy endpoint `dmigw.govcloud.dk` (which required API keys) is **retiring June 30, 2026**. This integration uses the new endpoint exclusively.

---

## Contributing

Contributions are welcome! Feel free to:

- Open an issue for bugs or feature requests
- Submit a pull request with improvements
- Add more station presets or translations

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Credits

- Weather data: [DMI — Danmarks Meteorologiske Institut](https://www.dmi.dk)
- HARMONIE model: [HIRLAM Consortium](https://hirlam.org)
- Integration built for [Home Assistant](https://www.home-assistant.io)
