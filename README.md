# DMI Weather for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![GitHub release](https://img.shields.io/github/release/junkdk/HassAddon-dmi.svg)](https://git.oom.dk/junkdk/HassAddon-dmi/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A full-featured **Home Assistant custom integration** for weather data from **DMI** (Danmarks Meteorologiske Institut / Danish Meteorological Institute).

Get accurate, grid-based Danish weather data powered by the **HARMONIE numerical weather model** from DMI's official [Open Data API](https://www.dmi.dk/friedata/) — completely **free, no API key required**.

---

## Features

- **Current weather for any location** — no weather stations, no gaps in coverage
- **Hourly forecast** up to 48 hours ahead
- **Daily forecast** up to 7 days ahead
- **Set location by Danish postal code** (postnummer) — just type `2100` or `8000`
- **Or use coordinates** — works for Denmark, Greenland, Faroe Islands
- Full **weather entity** compatible with all HA weather cards and automations
- **9 sensor entities** for detailed model output
- Configurable update interval (5–60 minutes)
- Supports **English** and **Danish** (Dansk) UI
- No API key, no account, no cost — 100% open data

---

## How It Works

This integration uses the DMI **HARMONIE** numerical weather prediction (NWP) model. Instead of reading from a physical weather station — which may be far from your location and doesn't measure everything — HARMONIE computes weather data for every grid point in Denmark and surrounding areas.

This means:
- **Every location in Denmark gets weather data**, not just areas near a station
- All weather variables (temperature, wind, precipitation, pressure, cloud cover, visibility) are available everywhere
- The model is updated **every 3 hours** with fresh runs
- The first timestep in each model run represents **current conditions**

---

## Supported Entities

### Weather Entity

The main `weather.<name>` entity provides:

| Attribute | Description |
|---|---|
| State | Current weather condition |
| Temperature | Current 2m air temperature (°C) |
| Humidity | Relative humidity at 2m (%) |
| Pressure | Sea-level atmospheric pressure (hPa) |
| Wind speed | 10m wind speed (m/s) |
| Wind bearing | Wind direction (degrees) |
| Wind gust | Maximum wind gust speed (m/s) |
| Precipitation | Accumulated precipitation (mm) |
| Cloud coverage | Cloud fraction (%) |
| Visibility | Horizontal visibility (km) |
| Hourly forecast | Up to 48 hours |
| Daily forecast | Up to 7 days |

### Sensor Entities

| Sensor | Unit | Description |
|---|---|---|
| Temperature | °C | 2m air temperature |
| Humidity | % | Relative humidity |
| Pressure | hPa | Sea-level pressure |
| Wind Speed | m/s | 10m wind speed |
| Wind Direction | ° | Wind direction (0–360°) |
| Wind Gust | m/s | Max wind gust |
| Precipitation | mm | Accumulated precipitation |
| Cloud Cover | % | Cloud fraction |
| Visibility | km | Horizontal visibility |

---

## Data Source

This integration uses the DMI **HARMONIE Forecast EDR API**:

- **URL:** `https://opendataapi.dmi.dk/v1/forecastedr/collections/harmonie_dini_sf/position`
- **Model:** HARMONIE-DINI (limited-area NWP model, ~2.5 km grid)
- **Coverage:** Denmark, North Sea, Baltic Sea, northern Europe
- **Model runs:** Every 3 hours (00Z, 03Z, 06Z, 09Z, 12Z, 15Z, 18Z, 21Z UTC)
- **Forecast horizon:** ~60 hours per run
- **Authentication:** None required
- **Rate limit:** 500 requests per 5 seconds

Postal code geocoding uses the **DAWA API** (Danmarks Adressers Web API):
- **URL:** `https://api.dataforsyningen.dk/postnumre/{postnr}`
- Free, operated by Styrelsen for Dataforsyning og Infrastruktur

---

## Installation

### Option 1: HACS (Recommended)

1. Open **HACS** in your Home Assistant
2. Go to **Integrations**
3. Click the three dots menu (⋮) → **Custom repositories**
4. Add: `https://git.oom.dk/junkdk/HassAddon-dmi` — Category: **Integration**
5. Search for **"DMI Weather"** and click **Download**
6. Restart Home Assistant

### Option 2: Manual

1. Download the latest release
2. Copy `custom_components/dmi_weather/` into your HA `config/custom_components/` folder
3. Restart Home Assistant

---

## Configuration

1. Go to **Settings** → **Devices & Services** → **+ Add Integration**
2. Search for **"DMI Weather"**
3. Choose your location method:

### By postal code (recommended for Denmark)

Enter any Danish postal code:

| Postal code | Location |
|---|---|
| 1000–1799 | Copenhagen (Indre By) |
| 2100 | Copenhagen East (Østerbro) |
| 2200 | Copenhagen North (Nørrebro) |
| 5000 | Odense C |
| 6700 | Esbjerg |
| 7100 | Vejle |
| 8000 | Aarhus C |
| 9000 | Aalborg |
| 3700 | Rønne (Bornholm) |
| 3900 | Nuuk (Greenland) |
| 3800 | Tórshavn (Faroe Islands) |

The location name is automatically filled in from DAWA.

### By coordinates

Enter any latitude/longitude. Works anywhere in the HARMONIE model domain (Denmark + surrounding areas).

| Field | Default |
|---|---|
| Name | "DMI Weather" |
| Latitude | Your HA location |
| Longitude | Your HA location |
| Update interval | 10 minutes |

---

## Weather Conditions

| Condition | When |
|---|---|
| `sunny` | < 12% cloud cover, no precipitation |
| `partlycloudy` | 12–50% cloud cover, no precipitation |
| `cloudy` | > 50% cloud cover, no precipitation |
| `fog` | Visibility < 1 km |
| `rainy` | Precipitation, temperature > 2°C |
| `snowy-rainy` | Precipitation, temperature 0–2°C |
| `snowy` | Precipitation, temperature ≤ 0°C |

---

## Automation Examples

### Rain alert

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
          message: "It's raining! {{ states('sensor.dmi_weather_precipitation') }} mm"
```

### Retract awning on high wind

```yaml
automation:
  - alias: "Awning: Retract on high wind"
    trigger:
      - platform: numeric_state
        entity_id: sensor.dmi_weather_wind_gust
        above: 10
    action:
      - service: cover.close_cover
        target:
          entity_id: cover.garden_awning
```

### Morning weather briefing

```yaml
automation:
  - alias: "Morning weather"
    trigger:
      - platform: time
        at: "07:30:00"
    action:
      - service: tts.speak
        data:
          message: >
            Vejret i dag: {{ states('weather.dmi_weather') }}.
            {{ state_attr('weather.dmi_weather', 'temperature') }}°C,
            vind {{ state_attr('weather.dmi_weather', 'wind_speed') }} m/s.
```

---

## Lovelace Cards

### Weather forecast card

```yaml
type: weather-forecast
entity: weather.dmi_weather
forecast_type: daily
```

### Glance card

```yaml
type: glance
title: DMI Vejr
entities:
  - entity: sensor.dmi_weather_temperature
    name: Temp
  - entity: sensor.dmi_weather_humidity
    name: Luftfugt.
  - entity: sensor.dmi_weather_wind_speed
    name: Vind
  - entity: sensor.dmi_weather_precipitation
    name: Nedbør
  - entity: sensor.dmi_weather_pressure
    name: Tryk
  - entity: sensor.dmi_weather_visibility
    name: Sigtbarhed
```

### Wind gauge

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

---

## Troubleshooting

**No data / "Unknown" state**
- Check HA logs for errors under `custom_components.dmi_weather`
- Make sure `opendataapi.dmi.dk` is reachable from your HA instance
- The HARMONIE model has a ~1–2 hour lag after each run initialization — brief gaps are normal

**Forecast missing**
- HARMONIE covers Denmark, Greenland, Faroe Islands, and surrounding seas. Coordinates outside this area may not return data.

**Postal code not found**
- Only Danish postal codes (4-digit postnumre) are supported
- Greenlandic and Faroese postal codes may not be in DAWA — use coordinates instead

**Want a different update interval**
- Go to **Settings** → **Devices & Services** → **DMI Weather** → **Configure**
- The HARMONIE model updates every 3 hours, so fetching more often than every 30 minutes gives no extra benefit for forecasts

---

## API Information

| API | Base URL | Auth | Purpose |
|---|---|---|---|
| DMI HARMONIE EDR | `opendataapi.dmi.dk/v1/forecastedr` | None | Weather forecast model |
| DAWA | `api.dataforsyningen.dk` | None | Postal code geocoding |

Both APIs are free and require no registration.

**DMI Open Data license:** [Creative Commons Attribution 4.0 (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
**DMI documentation:** [https://www.dmi.dk/friedata/](https://www.dmi.dk/friedata/)

---

## Contributing

Issues and pull requests welcome at [git.oom.dk/junkdk/HassAddon-dmi](https://git.oom.dk/junkdk/HassAddon-dmi).

---

## License

MIT — see [LICENSE](LICENSE).

---

## Credits

- Weather model: [DMI — Danmarks Meteorologiske Institut](https://www.dmi.dk)
- HARMONIE model: [HIRLAM Consortium](https://hirlam.org)
- Postal code geocoding: [DAWA — Styrelsen for Dataforsyning og Infrastruktur](https://dawadocs.dataforsyningen.dk)
- Built for [Home Assistant](https://www.home-assistant.io)
