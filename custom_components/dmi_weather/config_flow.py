"""Config flow for DMI Weather integration."""
from __future__ import annotations

import logging

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME, CONF_SCAN_INTERVAL
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
)

from .const import (
    DOMAIN,
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    MAX_SCAN_INTERVAL,
    CONF_STATION_ID,
    STATION_ITEMS_ENDPOINT,
)

_LOGGER = logging.getLogger(__name__)


class DMIWeatherConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for DMI Weather."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}

        if user_input is not None:
            lat = user_input.get(CONF_LATITUDE) or self.hass.config.latitude
            lon = user_input.get(CONF_LONGITUDE) or self.hass.config.longitude
            station_id = user_input.get(CONF_STATION_ID, "").strip() or None

            # Validate station ID if provided
            if station_id:
                valid = await self._validate_station(station_id)
                if not valid:
                    errors[CONF_STATION_ID] = "invalid_station"

            if not errors:
                await self.async_set_unique_id(f"{lat}_{lon}_{station_id or 'auto'}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input.get(CONF_NAME, DEFAULT_NAME),
                    data={
                        CONF_NAME: user_input.get(CONF_NAME, DEFAULT_NAME),
                        CONF_LATITUDE: lat,
                        CONF_LONGITUDE: lon,
                        CONF_STATION_ID: station_id,
                        CONF_SCAN_INTERVAL: user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    },
                )

        schema = vol.Schema({
            vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
            vol.Optional(CONF_LATITUDE, default=self.hass.config.latitude): vol.Coerce(float),
            vol.Optional(CONF_LONGITUDE, default=self.hass.config.longitude): vol.Coerce(float),
            vol.Optional(CONF_STATION_ID, default=""): str,
            vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
                vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
            ),
        })

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "station_hint": "Leave blank for automatic nearest station",
            },
        )

    async def _validate_station(self, station_id: str) -> bool:
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                params = {"stationId": station_id, "status": "Active", "limit": 1}
                async with session.get(STATION_ITEMS_ENDPOINT, params=params) as resp:
                    if resp.status != 200:
                        return False
                    data = await resp.json()
                    return bool(data.get("features"))
        except Exception:
            return False

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return DMIWeatherOptionsFlow(config_entry)


class DMIWeatherOptionsFlow(config_entries.OptionsFlow):
    """Handle options for DMI Weather."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.data
        schema = vol.Schema({
            vol.Optional(
                CONF_SCAN_INTERVAL,
                default=current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            ): vol.All(
                vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
            ),
            vol.Optional(
                CONF_STATION_ID,
                default=current.get(CONF_STATION_ID, ""),
            ): str,
        })

        return self.async_show_form(step_id="init", data_schema=schema)
