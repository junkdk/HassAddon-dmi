"""Sensor platform for DMI Weather integration."""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SENSOR_DESCRIPTIONS
from .coordinator import DMIWeatherCoordinator

_DEVICE_CLASS = {
    "temperature": SensorDeviceClass.TEMPERATURE,
    "humidity": SensorDeviceClass.HUMIDITY,
    "atmospheric_pressure": SensorDeviceClass.ATMOSPHERIC_PRESSURE,
    "wind_speed": SensorDeviceClass.WIND_SPEED,
    "distance": SensorDeviceClass.DISTANCE,
    "irradiance": SensorDeviceClass.IRRADIANCE,
    "precipitation": SensorDeviceClass.PRECIPITATION,
}

_STATE_CLASS = {
    "measurement": SensorStateClass.MEASUREMENT,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: DMIWeatherCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [DMISensorEntity(coordinator, entry, *desc) for desc in SENSOR_DESCRIPTIONS],
        True,
    )


class DMISensorEntity(CoordinatorEntity, SensorEntity):
    """A single DMI weather sensor sourced from the HARMONIE model."""

    _attr_has_entity_name = True
    _attr_attribution = "Weather data by DMI (Danmarks Meteorologiske Institut) — HARMONIE model"

    def __init__(
        self,
        coordinator: DMIWeatherCoordinator,
        entry: ConfigEntry,
        key: str,
        name: str,
        unit: str | None,
        device_class: str | None,
        state_class: str | None,
        icon: str,
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = _DEVICE_CLASS.get(device_class) if device_class else None
        self._attr_state_class = _STATE_CLASS.get(state_class) if state_class else None
        self._attr_icon = icon
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.data.get(CONF_NAME, "DMI Weather"),
            "manufacturer": "DMI",
            "model": "HARMONIE Open Data",
            "entry_type": "service",
        }

    @property
    def native_value(self):
        return self.coordinator.data.get("current", {}).get(self._key)
