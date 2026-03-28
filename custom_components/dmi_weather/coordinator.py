"""Data coordinator for DMI Weather integration."""
from __future__ import annotations

import logging
import math
from datetime import datetime, timedelta, timezone

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    DOMAIN,
    ALL_OBS_PARAMS,
    FORECAST_PARAMS,
    FORECAST_POSITION_ENDPOINT,
    OBS_ITEMS_ENDPOINT,
    STATION_ITEMS_ENDPOINT,
    PARAM_TEMP,
    PARAM_TEMP_MEAN_1H,
    PARAM_DEW_POINT,
    PARAM_HUMIDITY,
    PARAM_PRESSURE,
    PARAM_WIND_SPEED,
    PARAM_WIND_DIR,
    PARAM_WIND_GUST,
    PARAM_WIND_GUST_1H,
    PARAM_PRECIP_1H,
    PARAM_CLOUD_COVER,
    PARAM_CLOUD_HEIGHT,
    PARAM_VISIBILITY,
    PARAM_RADIATION,
    PARAM_WEATHER,
)

_LOGGER = logging.getLogger(__name__)

CONDITION_MAP = {
    range(0, 4): "sunny",
    range(4, 10): "fog",
    range(10, 13): "fog",
    range(13, 20): "partlycloudy",
    range(20, 30): "partlycloudy",
    range(30, 40): "windy",
    range(40, 50): "fog",
    range(50, 60): "rainy",
    range(60, 70): "rainy",
    range(70, 80): "snowy",
    range(80, 85): "rainy",
    range(85, 87): "snowy-rainy",
    range(87, 91): "hail",
    range(91, 100): "lightning-rainy",
}


def _wmo_to_condition(code: int | None) -> str:
    if code is None:
        return "partlycloudy"
    ww = code % 100 if code >= 100 else code
    for code_range, condition in CONDITION_MAP.items():
        if ww in code_range:
            return condition
    return "partlycloudy"


def _cloud_to_condition(cloud_pct: float | None, precip: float | None, temp: float | None, vis: float | None) -> str:
    if vis is not None and vis < 1000:
        return "fog"
    if precip is not None and precip > 0.1:
        if temp is not None and temp <= 0:
            return "snowy"
        if temp is not None and temp < 2:
            return "snowy-rainy"
        return "rainy"
    if cloud_pct is None:
        return "partlycloudy"
    if cloud_pct < 12:
        return "sunny"
    if cloud_pct < 50:
        return "partlycloudy"
    return "cloudy"


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return distance in km between two lat/lon points."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class DMIWeatherCoordinator(DataUpdateCoordinator):
    """Coordinator that fetches DMI weather data."""

    def __init__(
        self,
        hass: HomeAssistant,
        latitude: float,
        longitude: float,
        station_id: str | None,
        update_interval: int,
    ) -> None:
        self.latitude = latitude
        self.longitude = longitude
        self.station_id = station_id
        self._session: aiohttp.ClientSession | None = None

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(minutes=update_interval),
        )

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={"Accept": "application/json"},
                timeout=aiohttp.ClientTimeout(total=30),
            )
        return self._session

    async def _async_update_data(self) -> dict:
        try:
            session = await self._get_session()
            station = await self._find_station(session)
            current = await self._fetch_observations(session, station["id"])
            forecast = await self._fetch_forecast(session)
            return {
                "station": station,
                "current": current,
                "forecast_hourly": forecast.get("hourly", []),
                "forecast_daily": forecast.get("daily", []),
            }
        except aiohttp.ClientError as err:
            raise UpdateFailed(f"DMI API request failed: {err}") from err
        except Exception as err:
            raise UpdateFailed(f"DMI data processing failed: {err}") from err

    async def _find_station(self, session: aiohttp.ClientSession) -> dict:
        if self.station_id:
            params = {
                "stationId": self.station_id,
                "status": "Active",
                "limit": 1,
            }
            async with session.get(STATION_ITEMS_ENDPOINT, params=params) as resp:
                resp.raise_for_status()
                data = await resp.json()
            features = data.get("features", [])
            if features:
                props = features[0].get("properties", {})
                coords = features[0].get("geometry", {}).get("coordinates", [0, 0])
                return {
                    "id": self.station_id,
                    "name": props.get("name", self.station_id),
                    "lat": coords[1],
                    "lon": coords[0],
                }

        # Find nearest active station to configured lat/lon
        params = {
            "status": "Active",
            "limit": 300,
        }
        async with session.get(STATION_ITEMS_ENDPOINT, params=params) as resp:
            resp.raise_for_status()
            data = await resp.json()

        best = None
        best_dist = float("inf")
        for feature in data.get("features", []):
            coords = feature.get("geometry", {}).get("coordinates")
            if not coords or len(coords) < 2:
                continue
            dist = _haversine_km(self.latitude, self.longitude, coords[1], coords[0])
            if dist < best_dist:
                best_dist = dist
                props = feature.get("properties", {})
                best = {
                    "id": props.get("stationId", ""),
                    "name": props.get("name", ""),
                    "lat": coords[1],
                    "lon": coords[0],
                }

        if best is None:
            raise UpdateFailed("No active DMI stations found")

        self.station_id = best["id"]
        _LOGGER.debug("Nearest DMI station: %s (%s), %.1f km away", best["id"], best["name"], best_dist)
        return best

    async def _fetch_observations(self, session: aiohttp.ClientSession, station_id: str) -> dict:
        """Fetch latest observations from a station."""
        obs = {}
        for param in ALL_OBS_PARAMS:
            params = {
                "stationId": station_id,
                "parameterId": param,
                "period": "latest-hour",
                "limit": 1,
                "sortorder": "observed,DESC",
            }
            try:
                async with session.get(OBS_ITEMS_ENDPOINT, params=params) as resp:
                    if resp.status != 200:
                        continue
                    data = await resp.json()
                features = data.get("features", [])
                if features:
                    value = features[0].get("properties", {}).get("value")
                    if value is not None:
                        obs[param] = float(value)
            except Exception:
                continue

        temp = obs.get(PARAM_TEMP_MEAN_1H) or obs.get(PARAM_TEMP)
        cloud = obs.get(PARAM_CLOUD_COVER)
        precip = obs.get(PARAM_PRECIP_1H)
        vis = obs.get(PARAM_VISIBILITY)
        weather_code = obs.get(PARAM_WEATHER)

        if weather_code is not None:
            condition = _wmo_to_condition(int(weather_code))
        else:
            condition = _cloud_to_condition(cloud, precip, temp, vis)

        return {
            "temperature": temp,
            "dew_point": obs.get(PARAM_DEW_POINT),
            "humidity": obs.get(PARAM_HUMIDITY),
            "pressure": obs.get(PARAM_PRESSURE),
            "wind_speed": obs.get(PARAM_WIND_SPEED),
            "wind_direction": obs.get(PARAM_WIND_DIR),
            "wind_gust": obs.get(PARAM_WIND_GUST) or obs.get(PARAM_WIND_GUST_1H),
            "precipitation": precip,
            "cloud_cover": cloud,
            "cloud_height": obs.get(PARAM_CLOUD_HEIGHT),
            "visibility": vis,
            "solar_radiation": obs.get(PARAM_RADIATION),
            "weather_code": weather_code,
            "condition": condition,
        }

    async def _fetch_forecast(self, session: aiohttp.ClientSession) -> dict:
        """Fetch HARMONIE forecast for the configured location."""
        params = {
            "coords": f"POINT({self.longitude} {self.latitude})",
            "crs": "crs84",
            "parameter-name": ",".join(FORECAST_PARAMS),
            "f": "CoverageJSON",
        }
        try:
            async with session.get(FORECAST_POSITION_ENDPOINT, params=params) as resp:
                if resp.status != 200:
                    _LOGGER.warning("DMI forecast API returned %s", resp.status)
                    return {"hourly": [], "daily": {}}
                data = await resp.json()
        except Exception as err:
            _LOGGER.warning("Failed to fetch DMI forecast: %s", err)
            return {"hourly": [], "daily": {}}

        return self._parse_coverage_json(data)

    def _parse_coverage_json(self, data: dict) -> dict:
        """Parse CoverageJSON from HARMONIE EDR API into hourly + daily forecasts."""
        try:
            axes = data["domain"]["axes"]
            times = axes["t"]["values"]
            ranges = data.get("ranges", {})

            def get_values(param: str) -> list:
                for key in ranges:
                    if param in key:
                        return ranges[key].get("values", [])
                return []

            temps_k = get_values("temperature")
            wind_speeds = get_values("wind-speed")
            wind_dirs = get_values("wind-dir")
            humidities = get_values("relative-humidity")
            precips = get_values("precipitation")
            pressures = get_values("mean-sea-level-pressure")
            clouds = get_values("cloud-fraction")

            def k_to_c(k):
                return round(k - 273.15, 1) if k is not None else None

            def pa_to_hpa(pa):
                return round(pa / 100, 1) if pa is not None else None

            hourly = []
            for i, t in enumerate(times):
                def v(lst):
                    return lst[i] if i < len(lst) and lst[i] is not None else None

                temp_c = k_to_c(v(temps_k))
                precip_mm = round(v(precips) * 3600, 2) if v(precips) is not None else None  # kg/m²/s → mm/h
                cloud_pct = round(v(clouds) * 100, 0) if v(clouds) is not None else None
                pressure_hpa = pa_to_hpa(v(pressures))

                condition = _cloud_to_condition(cloud_pct, precip_mm, temp_c, None)

                hourly.append({
                    "datetime": t,
                    "temperature": temp_c,
                    "wind_speed": round(v(wind_speeds), 1) if v(wind_speeds) is not None else None,
                    "wind_bearing": round(v(wind_dirs), 0) if v(wind_dirs) is not None else None,
                    "humidity": round(v(humidities), 0) if v(humidities) is not None else None,
                    "precipitation": precip_mm,
                    "pressure": pressure_hpa,
                    "cloud_coverage": cloud_pct,
                    "condition": condition,
                })

            # Aggregate hourly → daily
            daily_map: dict[str, list] = {}
            for h in hourly:
                day = h["datetime"][:10]
                daily_map.setdefault(day, []).append(h)

            daily = []
            for day, hours in sorted(daily_map.items()):
                temps = [h["temperature"] for h in hours if h["temperature"] is not None]
                precips_day = [h["precipitation"] for h in hours if h["precipitation"] is not None]
                conditions = [h["condition"] for h in hours]

                # Pick most "severe" condition
                priority = ["lightning-rainy", "hail", "snowy-rainy", "snowy", "rainy", "fog", "windy", "cloudy", "partlycloudy", "sunny"]
                condition_day = "partlycloudy"
                for p in priority:
                    if p in conditions:
                        condition_day = p
                        break

                daily.append({
                    "datetime": f"{day}T12:00:00+00:00",
                    "temperature": max(temps) if temps else None,
                    "templow": min(temps) if temps else None,
                    "precipitation": round(sum(precips_day), 1) if precips_day else None,
                    "condition": condition_day,
                    "wind_speed": round(sum(h["wind_speed"] for h in hours if h["wind_speed"] is not None) / max(len(hours), 1), 1),
                    "wind_bearing": hours[len(hours) // 2].get("wind_bearing"),
                    "humidity": round(sum(h["humidity"] for h in hours if h["humidity"] is not None) / max(len(hours), 1), 0),
                })

            return {"hourly": hourly[:48], "daily": daily[:7]}

        except (KeyError, IndexError, TypeError) as err:
            _LOGGER.warning("Failed to parse DMI forecast data: %s", err)
            return {"hourly": [], "daily": []}

    async def async_shutdown(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
