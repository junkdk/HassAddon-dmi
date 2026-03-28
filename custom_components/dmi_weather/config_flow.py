"""Config flow for DMI Weather — supports coordinates or Danish postal code."""
from __future__ import annotations

import logging

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME, CONF_SCAN_INTERVAL
from homeassistant.core import callback

from .const import (
    CONF_LOCATION_TYPE,
    CONF_POSTAL_CODE,
    CONF_SCAN_INTERVAL,
    DAWA_POSTNR_URL,
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    LOCATION_TYPE_COORDS,
    LOCATION_TYPE_POSTAL,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


async def _geocode_postal_code(postnr: str) -> tuple[float, float, str] | None:
    """Return (lat, lon, place_name) for a Danish postal code via DAWA, or None."""
    url = DAWA_POSTNR_URL.format(postnr=postnr.strip().zfill(4))
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                coords = data.get("visueltcenter") or data.get("bbox")
                name = data.get("navn", postnr)
                if coords and len(coords) >= 2:
                    lon, lat = float(coords[0]), float(coords[1])
                    return lat, lon, name
    except Exception as err:
        _LOGGER.debug("DAWA geocode failed for %s: %s", postnr, err)
    return None


class DMIWeatherConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Two-step config flow: choose input method → enter details."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Step 1 — pick location input method."""
        if user_input is not None:
            if user_input[CONF_LOCATION_TYPE] == LOCATION_TYPE_POSTAL:
                return await self.async_step_postal()
            return await self.async_step_coords()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_LOCATION_TYPE, default=LOCATION_TYPE_POSTAL): vol.In({
                    LOCATION_TYPE_POSTAL: "Danish postal code (postnummer)",
                    LOCATION_TYPE_COORDS: "Latitude / Longitude coordinates",
                }),
            }),
        )

    async def async_step_postal(self, user_input=None):
        """Step 2a — enter a Danish postal code."""
        errors = {}
        if user_input is not None:
            result = await _geocode_postal_code(user_input[CONF_POSTAL_CODE])
            if result is None:
                errors[CONF_POSTAL_CODE] = "invalid_postal_code"
            else:
                lat, lon, place = result
                name = user_input.get(CONF_NAME) or f"DMI {place}"
                await self.async_set_unique_id(f"dmi_{lat:.4f}_{lon:.4f}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_NAME: name,
                        CONF_LATITUDE: lat,
                        CONF_LONGITUDE: lon,
                        CONF_POSTAL_CODE: user_input[CONF_POSTAL_CODE].strip(),
                        CONF_SCAN_INTERVAL: user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    },
                )

        return self.async_show_form(
            step_id="postal",
            data_schema=vol.Schema({
                vol.Required(CONF_POSTAL_CODE): str,
                vol.Optional(CONF_NAME, default=""): str,
                vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
                ),
            }),
            errors=errors,
        )

    async def async_step_coords(self, user_input=None):
        """Step 2b — enter latitude/longitude manually."""
        errors = {}
        if user_input is not None:
            lat = user_input[CONF_LATITUDE]
            lon = user_input[CONF_LONGITUDE]
            name = user_input.get(CONF_NAME) or DEFAULT_NAME
            await self.async_set_unique_id(f"dmi_{lat:.4f}_{lon:.4f}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=name,
                data={
                    CONF_NAME: name,
                    CONF_LATITUDE: lat,
                    CONF_LONGITUDE: lon,
                    CONF_SCAN_INTERVAL: user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                },
            )

        return self.async_show_form(
            step_id="coords",
            data_schema=vol.Schema({
                vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_LATITUDE, default=self.hass.config.latitude): vol.Coerce(float),
                vol.Required(CONF_LONGITUDE, default=self.hass.config.longitude): vol.Coerce(float),
                vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
                ),
            }),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return DMIWeatherOptionsFlow(config_entry)


class DMIWeatherOptionsFlow(config_entries.OptionsFlow):
    """Allow changing update interval after setup."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.All(
                    vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
                ),
            }),
        )
