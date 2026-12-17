import requests

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
TIMEOUT = 15


class WeatherAPIError(Exception):
    """Raised when a weather data request fails."""


def _get_json(url, params):
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise WeatherAPIError("The data provider returned an unexpected response.")
        if "error" in data:
            raise WeatherAPIError(data.get("reason", "The data provider returned an error."))
        return data
    except requests.Timeout as exc:
        raise WeatherAPIError("The request timed out. Please try again.") from exc
    except requests.HTTPError as exc:
        raise WeatherAPIError(f"Weather provider returned HTTP {exc.response.status_code}.") from exc
    except requests.RequestException as exc:
        raise WeatherAPIError("Could not connect to the weather provider. Check your internet connection.") from exc
    except ValueError as exc:
        raise WeatherAPIError("The weather provider returned invalid JSON.") from exc


def search_city(city):
    if not isinstance(city, str) or not city.strip():
        raise WeatherAPIError("Please enter a city name.")
    data = _get_json(GEO_URL, {
        "name": city.strip(),
        "count": 5,
        "language": "en",
        "format": "json"
    })
    results = data.get("results", [])
    return [{
        "name": item.get("name", "Unknown"),
        "country": item.get("country", ""),
        "admin": item.get("admin1", ""),
        "latitude": item["latitude"],
        "longitude": item["longitude"],
        "timezone": item.get("timezone", "auto")
    } for item in results]


def get_weather(latitude, longitude, timezone="auto"):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "forecast_days": 7,
        "current": ",".join([
            "temperature_2m", "relative_humidity_2m",
            "apparent_temperature", "is_day", "precipitation",
            "weather_code", "wind_speed_10m", "wind_direction_10m"
        ]),
        "hourly": ",".join([
            "temperature_2m", "precipitation_probability",
            "relative_humidity_2m"
        ]),
        "daily": ",".join([
            "weather_code", "temperature_2m_max", "temperature_2m_min",
            "precipitation_probability_max", "wind_speed_10m_max",
            "sunrise", "sunset"
        ])
    }
    return _get_json(WEATHER_URL, params)


def get_air_quality(latitude, longitude, timezone="auto"):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "current": "us_aqi,pm2_5,pm10"
    }
    return _get_json(AIR_URL, params)


def get_weather_condition(code):
    conditions = {
        0: ("Clear sky", "☀️"),
        1: ("Mainly clear", "🌤️"),
        2: ("Partly cloudy", "⛅"),
        3: ("Overcast", "☁️"),
        45: ("Fog", "🌫️"),
        48: ("Depositing rime fog", "🌫️"),
        51: ("Light drizzle", "🌦️"),
        53: ("Moderate drizzle", "🌦️"),
        55: ("Dense drizzle", "🌧️"),
        56: ("Light freezing drizzle", "🌧️"),
        57: ("Dense freezing drizzle", "🌧️"),
        61: ("Slight rain", "🌧️"),
        63: ("Moderate rain", "🌧️"),
        65: ("Heavy rain", "🌧️"),
        66: ("Light freezing rain", "🌧️"),
        67: ("Heavy freezing rain", "🌧️"),
        71: ("Slight snow", "❄️"),
        73: ("Moderate snow", "❄️"),
        75: ("Heavy snow", "❄️"),
        77: ("Snow grains", "❄️"),
        80: ("Slight rain showers", "🌦️"),
        81: ("Moderate rain showers", "🌧️"),
        82: ("Violent rain showers", "⛈️"),
        85: ("Slight snow showers", "❄️"),
        86: ("Heavy snow showers", "❄️"),
        95: ("Thunderstorm", "⛈️"),
        96: ("Thunderstorm with hail", "⛈️"),
        99: ("Thunderstorm with heavy hail", "⛈️")
    }
    return conditions.get(code, ("Unknown conditions", "🌡️"))
