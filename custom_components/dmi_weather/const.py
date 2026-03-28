"""Constants for the DMI Weather integration."""

DOMAIN = "dmi_weather"
PLATFORMS = ["weather", "sensor"]

# DMI Open Data API (no API key required)
DMI_BASE_URL = "https://opendataapi.dmi.dk"
DMI_OBS_URL = f"{DMI_BASE_URL}/v2/metObs/collections"
DMI_FORECAST_URL = f"{DMI_BASE_URL}/v1/forecastedr/collections"

OBS_ITEMS_ENDPOINT = f"{DMI_OBS_URL}/observation/items"
STATION_ITEMS_ENDPOINT = f"{DMI_OBS_URL}/station/items"
FORECAST_POSITION_ENDPOINT = f"{DMI_FORECAST_URL}/harmonie_dini_sf/position"

# Config keys
CONF_STATION_ID = "station_id"
CONF_LATITUDE = "latitude"
CONF_LONGITUDE = "longitude"
CONF_NAME = "name"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_NAME = "DMI Weather"
DEFAULT_SCAN_INTERVAL = 10  # minutes
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 60

# Observation parameter IDs
PARAM_TEMP = "temp_dry"
PARAM_TEMP_MEAN_1H = "temp_mean_past1h"
PARAM_TEMP_MAX_1H = "temp_max_past1h"
PARAM_TEMP_MIN_1H = "temp_min_past1h"
PARAM_DEW_POINT = "temp_dew"
PARAM_HUMIDITY = "humidity"
PARAM_PRESSURE = "pressure_at_sea"
PARAM_WIND_SPEED = "wind_speed"
PARAM_WIND_DIR = "wind_dir"
PARAM_WIND_GUST = "wind_max"
PARAM_WIND_GUST_1H = "wind_gust_always_past1h"
PARAM_PRECIP_1H = "precip_past1h"
PARAM_PRECIP_10MIN = "precip_past10min"
PARAM_VISIBILITY = "visib_mean_last10min"
PARAM_CLOUD_COVER = "cloud_cover"
PARAM_CLOUD_HEIGHT = "cloud_height"
PARAM_RADIATION = "radia_glob_past1h"
PARAM_WEATHER = "weather"

ALL_OBS_PARAMS = [
    PARAM_TEMP,
    PARAM_TEMP_MEAN_1H,
    PARAM_TEMP_MAX_1H,
    PARAM_TEMP_MIN_1H,
    PARAM_DEW_POINT,
    PARAM_HUMIDITY,
    PARAM_PRESSURE,
    PARAM_WIND_SPEED,
    PARAM_WIND_DIR,
    PARAM_WIND_GUST,
    PARAM_WIND_GUST_1H,
    PARAM_PRECIP_1H,
    PARAM_PRECIP_10MIN,
    PARAM_VISIBILITY,
    PARAM_CLOUD_COVER,
    PARAM_CLOUD_HEIGHT,
    PARAM_RADIATION,
    PARAM_WEATHER,
]

# HARMONIE forecast parameter names
FORECAST_PARAMS = [
    "temperature-0m",
    "wind-speed-10m",
    "wind-dir-10m",
    "relative-humidity-2m",
    "total-precipitation",
    "mean-sea-level-pressure",
    "cloud-fraction",
]

# WMO weather code → HA condition (DMI uses 100-199 offset for automated stations)
WEATHER_CODE_CONDITION_MAP = {
    # Clear / no significant weather
    (0, 3): "sunny",
    (4, 9): "fog",
    (10, 12): "fog",
    (13, 19): "partlycloudy",
    (20, 29): "partlycloudy",
    (30, 39): "windy",
    (40, 49): "fog",
    (50, 59): "rainy",   # drizzle
    (60, 69): "rainy",
    (70, 79): "snowy",
    (80, 84): "rainy",   # rain showers
    (85, 86): "snowy-rainy",
    (87, 90): "hail",
    (91, 99): "lightning-rainy",
}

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
    ("cloud_height", "Cloud Height", "m", "distance", "measurement", "mdi:cloud-arrow-up"),
    ("visibility", "Visibility", "m", "distance", "measurement", "mdi:eye"),
    ("solar_radiation", "Solar Radiation", "W/m²", "irradiance", "measurement", "mdi:weather-sunny"),
    ("station_id", "Station ID", None, None, None, "mdi:map-marker"),
    ("station_name", "Station Name", None, None, None, "mdi:map-marker-outline"),
]
