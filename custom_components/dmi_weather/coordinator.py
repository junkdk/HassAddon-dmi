"""Data coordinator for DMI Weather — location-based HARMONIE forecast."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    DOMAIN,
    FORECAST_POSITION_ENDPOINT,
    HARMONIE_PARAMS,
)

_LOGGER = logging.getLogger(__name__)

# Retry on these transient HTTP status codes
_TRANSIENT_ERRORS = {429, 502, 503, 504}
_RETRY_DELAYS = [10, 30, 60]  # seconds between attempts


def _cloud_to_condition(cloud_pct: float | None, precip_mm: float | None, temp_c: float | None, vis_m: float | None) -> str:
    if vis_m is not None and vis_m < 1000:
        return "fog"
    if precip_mm is not None and precip_mm > 0.05:
        if temp_c is not None and temp_c <= 0:
            return "snowy"
        if temp_c is not None and temp_c < 2:
            return "snowy-rainy"
        return "rainy"
    if cloud_pct is None:
        return "partlycloudy"
    if cloud_pct < 12:
        return "sunny"
    if cloud_pct < 50:
        return "partlycloudy"
    return "cloudy"


def _most_severe_condition(conditions: list[str]) -> str:
    priority = [
        "lightning-rainy", "hail", "snowy-rainy", "snowy", "rainy",
        "fog", "windy", "cloudy", "partlycloudy", "sunny",
    ]
    for p in priority:
        if p in conditions:
            return p
    return "partlycloudy"


class DMIWeatherCoordinator(DataUpdateCoordinator):
    """Fetches DMI HARMONIE forecast data for a geographic point."""

    def __init__(
        self,
        hass: HomeAssistant,
        latitude: float,
        longitude: float,
        location_name: str,
        update_interval: int,
    ) -> None:
        self.latitude = latitude
        self.longitude = longitude
        self.location_name = location_name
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
            raw = await self._fetch_with_retry(session)
            return self._parse(raw)
        except UpdateFailed as err:
            if self.data:
                _LOGGER.warning("DMI API unavailable (%s) — using cached data", err)
                return self.data
            raise
        except Exception as err:
            if self.data:
                _LOGGER.warning("DMI update failed (%s) — using cached data", err)
                return self.data
            raise UpdateFailed(f"DMI data processing failed: {err}") from err

    async def _fetch_with_retry(self, session: aiohttp.ClientSession) -> dict:
        """Fetch HARMONIE data, retrying on transient server errors."""
        last_err: Exception | None = None

        for attempt, delay in enumerate([0] + _RETRY_DELAYS):
            if delay:
                _LOGGER.debug("DMI retry %d/%d in %ds", attempt, len(_RETRY_DELAYS), delay)
                await asyncio.sleep(delay)
            try:
                return await self._fetch_harmonie(session)
            except UpdateFailed as err:
                # Only retry on transient errors
                status = getattr(err, "_status", None)
                if status not in _TRANSIENT_ERRORS:
                    raise
                last_err = err
                _LOGGER.debug("DMI HTTP %s — will retry", status)
            except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                last_err = err

        raise UpdateFailed(f"DMI HARMONIE unavailable after {len(_RETRY_DELAYS)+1} attempts: {last_err}")

    async def _fetch_harmonie(self, session: aiohttp.ClientSession) -> dict:
        params = {
            "coords": f"POINT({self.longitude} {self.latitude})",
            "crs": "crs84",
            "parameter-name": ",".join(HARMONIE_PARAMS),
            "f": "CoverageJSON",
        }
        async with session.get(FORECAST_POSITION_ENDPOINT, params=params) as resp:
            if resp.status == 200:
                return await resp.json(content_type=None)
            body = await resp.text()
            err = UpdateFailed(f"DMI HARMONIE returned HTTP {resp.status}: {body[:200]}")
            err._status = resp.status
            raise err

    def _parse(self, data: dict) -> dict:
        axes = data["domain"]["axes"]
        times: list[str] = axes["t"]["values"]
        ranges: dict = data.get("ranges", {})

        def get_series(keyword: str) -> list:
            for key, val in ranges.items():
                if keyword in key:
                    return val.get("values", [])
            return []

        temps_k   = get_series("temperature-2m")
        dew_k     = get_series("dew-point-temperature-2m")
        winds     = get_series("wind-speed-10m")
        wind_dirs = get_series("wind-dir-10m")
        humids    = get_series("relative-humidity-2m")
        precips   = get_series("total-precipitation")
        pressures = get_series("pressure-sealevel")
        clouds    = get_series("fraction-of-cloud-cover")
        gusts     = get_series("gust-wind-speed-10m")
        visib     = get_series("visibility")

        def v(lst: list, i: int):
            return lst[i] if i < len(lst) else None

        def k_to_c(k):
            return round(k - 273.15, 1) if k is not None else None

        def pa_to_hpa(pa):
            return round(pa / 100.0, 1) if pa is not None else None

        def m_to_km(m):
            return round(m / 1000.0, 1) if m is not None else None

        hourly = []
        for i, t in enumerate(times):
            temp_c = k_to_c(v(temps_k, i))
            precip = round(v(precips, i), 2) if v(precips, i) is not None else None
            cloud  = round(v(clouds, i) * 100.0) if v(clouds, i) is not None else None
            vis_m  = v(visib, i)

            hourly.append({
                "datetime":       t,
                "temperature":    temp_c,
                "dew_point":      k_to_c(v(dew_k, i)),
                "wind_speed":     round(v(winds, i), 1)     if v(winds, i)     is not None else None,
                "wind_direction": round(v(wind_dirs, i), 0) if v(wind_dirs, i) is not None else None,
                "wind_gust":      round(v(gusts, i), 1)     if v(gusts, i)     is not None else None,
                "humidity":       round(v(humids, i), 0)    if v(humids, i)    is not None else None,
                "precipitation":  precip,
                "pressure":       pa_to_hpa(v(pressures, i)),
                "cloud_cover":    cloud,
                "visibility":     m_to_km(vis_m),
                "condition":      _cloud_to_condition(cloud, precip, temp_c, vis_m),
            })

        current = dict(hourly[0]) if hourly else {}

        daily_map: dict[str, list] = {}
        for h in hourly:
            daily_map.setdefault(h["datetime"][:10], []).append(h)

        daily = []
        for day, hours in sorted(daily_map.items()):
            temps      = [h["temperature"] for h in hours if h["temperature"] is not None]
            precip_sum = sum(h["precipitation"] for h in hours if h["precipitation"] is not None)
            winds_day  = [h["wind_speed"]   for h in hours if h["wind_speed"]   is not None]
            humids_day = [h["humidity"]     for h in hours if h["humidity"]     is not None]

            daily.append({
                "datetime":       f"{day}T12:00:00+00:00",
                "condition":      _most_severe_condition([h["condition"] for h in hours]),
                "temperature":    max(temps)  if temps else None,
                "templow":        min(temps)  if temps else None,
                "precipitation":  round(precip_sum, 1),
                "wind_speed":     round(sum(winds_day) / len(winds_day), 1) if winds_day else None,
                "wind_direction": hours[len(hours) // 2].get("wind_direction"),
                "humidity":       round(sum(humids_day) / len(humids_day)) if humids_day else None,
            })

        return {
            "location": {
                "name": self.location_name,
                "latitude": self.latitude,
                "longitude": self.longitude,
            },
            "current":         current,
            "forecast_hourly": hourly[:48],
            "forecast_daily":  daily[:7],
        }

    async def async_shutdown(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
