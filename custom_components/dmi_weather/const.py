"""Constants for the DMI Weather integration."""

DOMAIN = "dmi_weather"

# DMI Open Data API (no API key required as of Dec 2025)
DMI_BASE_URL = "https://opendataapi.dmi.dk"
FORECAST_POSITION_ENDPOINT = f"{DMI_BASE_URL}/v1/forecastedr/collections/harmonie_dini_sf/position"

# DAWA — Danmarks Adressers Web API (geocode Danish postal codes)
DAWA_POSTNR_URL = "https://api.dataforsyningen.dk/postnumre/{postnr}"

# Config keys
CONF_POSTAL_CODE = "postal_code"
CONF_LATITUDE = "latitude"
CONF_LONGITUDE = "longitude"
CONF_NAME = "name"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_LOCATION_TYPE = "location_type"

LOCATION_TYPE_COORDS = "coordinates"
LOCATION_TYPE_POSTAL = "postal_code"

DEFAULT_NAME = "DMI Weather"
DEFAULT_SCAN_INTERVAL = 10  # minutes
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 60

# HARMONIE forecast parameter names (verified against harmonie_dini_sf collection)
HARMONIE_PARAMS = [
    "temperature-2m",
    "dew-point-temperature-2m",
    "wind-speed-10m",
    "wind-dir-10m",
    "relative-humidity-2m",
    "total-precipitation",
    "pressure-sealevel",
    "fraction-of-cloud-cover",
    "gust-wind-speed-10m",
    "visibility",
]

# Sensor definitions: (key, name, unit, device_class, state_class, icon)
SENSOR_DESCRIPTIONS = [
    ("temperature", "Temperature", "°C", "temperature", "measurement", "mdi:thermometer"),
    ("dew_point", "Dew Point", "°C", "temperature", "measurement", "mdi:thermometer-water"),
    ("humidity", "Humidity", "%", "humidity", "measurement", "mdi:water-percent"),
    ("pressure", "Pressure", "hPa", "atmospheric_pressure", "measurement", "mdi:gauge"),
    ("wind_speed", "Wind Speed", "m/s", "wind_speed", "measurement", "mdi:weather-windy"),
    ("wind_direction", "Wind Direction", "°", None, "measurement", "mdi:compass-rose"),
    ("wind_gust", "Wind Gust", "m/s", "wind_speed", "measurement", "mdi:weather-windy-variant"),
    ("precipitation", "Precipitation", "mm", "precipitation", "measurement", "mdi:weather-rainy"),
    ("cloud_cover", "Cloud Cover", "%", None, "measurement", "mdi:weather-cloudy"),
    ("visibility", "Visibility", "km", "distance", "measurement", "mdi:eye"),
]
