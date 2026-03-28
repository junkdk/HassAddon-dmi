"""Weather platform for DMI Weather integration."""
from __future__ import annotations

from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_NAME,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import DMIWeatherCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up DMI weather entity."""
    coordinator: DMIWeatherCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DMIWeatherEntity(coordinator, entry)], True)


class DMIWeatherEntity(CoordinatorEntity, WeatherEntity):
    """Representation of DMI weather."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.METERS_PER_SECOND
    _attr_supported_features = (
        WeatherEntityFeature.FORECAST_HOURLY | WeatherEntityFeature.FORECAST_DAILY
    )
    _attr_attribution = "Data provided by DMI (Danmarks Meteorologiske Institut)"

    def __init__(self, coordinator: DMIWeatherCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_weather"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.data.get(CONF_NAME, "DMI Weather"),
            "manufacturer": "DMI",
            "model": "Open Data API",
            "entry_type": "service",
        }

    @property
    def name(self) -> str:
        return self._entry.data.get(CONF_NAME, "DMI Weather")

    @property
    def _current(self) -> dict:
        return self.coordinator.data.get("current", {})

    @property
    def condition(self) -> str | None:
        return self._current.get("condition")

    @property
    def native_temperature(self) -> float | None:
        return self._current.get("temperature")

    @property
    def native_apparent_temperature(self) -> float | None:
        return self._current.get("dew_point")

    @property
    def humidity(self) -> float | None:
        return self._current.get("humidity")

    @property
    def native_pressure(self) -> float | None:
        return self._current.get("pressure")

    @property
    def native_wind_speed(self) -> float | None:
        return self._current.get("wind_speed")

    @property
    def wind_bearing(self) -> float | None:
        return self._current.get("wind_direction")

    @property
    def native_wind_gust_speed(self) -> float | None:
        return self._current.get("wind_gust")

    @property
    def native_precipitation(self) -> float | None:
        return self._current.get("precipitation")

    @property
    def cloud_coverage(self) -> float | None:
        return self._current.get("cloud_cover")

    @property
    def native_visibility(self) -> float | None:
        vis = self._current.get("visibility")
        if vis is not None:
            return round(vis / 1000, 2)  # m → km
        return None

    async def async_forecast_hourly(self) -> list[Forecast] | None:
        hourly = self.coordinator.data.get("forecast_hourly", [])
        if not hourly:
            return None
        return [
            Forecast(
                datetime=h["datetime"],
                condition=h.get("condition"),
                native_temperature=h.get("temperature"),
                native_precipitation=h.get("precipitation"),
                native_wind_speed=h.get("wind_speed"),
                wind_bearing=h.get("wind_bearing"),
                humidity=h.get("humidity"),
                cloud_coverage=h.get("cloud_coverage"),
            )
            for h in hourly
        ]

    async def async_forecast_daily(self) -> list[Forecast] | None:
        daily = self.coordinator.data.get("forecast_daily", [])
        if not daily:
            return None
        return [
            Forecast(
                datetime=d["datetime"],
                condition=d.get("condition"),
                native_temperature=d.get("temperature"),
                native_templow=d.get("templow"),
                native_precipitation=d.get("precipitation"),
                native_wind_speed=d.get("wind_speed"),
                wind_bearing=d.get("wind_bearing"),
                humidity=d.get("humidity"),
            )
            for d in daily
        ]

    @property
    def extra_state_attributes(self) -> dict:
        station = self.coordinator.data.get("station", {})
        return {
            "station_id": station.get("id"),
            "station_name": station.get("name"),
            "station_latitude": station.get("lat"),
            "station_longitude": station.get("lon"),
        }
