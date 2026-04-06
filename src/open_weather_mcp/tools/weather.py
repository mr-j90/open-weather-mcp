from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import Field

from open_weather_mcp.client import openweather_request

Units = Literal["metric", "imperial", "standard"]

UNIT_LABELS = {
    "metric": {"temp": "°C", "wind": "m/s"},
    "imperial": {"temp": "°F", "wind": "mph"},
    "standard": {"temp": "K", "wind": "m/s"},
}


def _format_unix_time(ts: int, tz_offset: int) -> str:
    """Convert a Unix timestamp to a human-readable time string with UTC offset."""
    dt = datetime.fromtimestamp(ts + tz_offset, tz=UTC)
    return dt.strftime("%H:%M")


async def get_current_weather(
    city: Annotated[str, Field(description="City name, optionally with state and country code (e.g. 'London' or 'Portland, OR, US')")],
    units: Annotated[Units, Field(description="Unit system: 'metric' (Celsius, m/s), 'imperial' (Fahrenheit, mph), or 'standard' (Kelvin, m/s)")] = "metric",
) -> dict:
    """Get current weather conditions for a city.

    Returns temperature, feels-like, humidity, wind, pressure, visibility,
    weather description, and sunrise/sunset times.
    """
    if not city or not city.strip():
        raise ValueError("City name cannot be empty.")

    data = await openweather_request(
        "/data/2.5/weather",
        params={"q": city.strip(), "units": units},
    )

    main = data.get("main", {})
    wind = data.get("wind", {})
    sys = data.get("sys", {})
    weather = data.get("weather", [{}])[0]
    tz_offset = data.get("timezone", 0)
    labels = UNIT_LABELS[units]

    return {
        "city": data.get("name", ""),
        "country": sys.get("country", ""),
        "description": weather.get("description", ""),
        "temperature": main.get("temp"),
        "feels_like": main.get("feels_like"),
        "temp_min": main.get("temp_min"),
        "temp_max": main.get("temp_max"),
        "humidity": main.get("humidity"),
        "pressure": main.get("pressure"),
        "visibility": data.get("visibility"),
        "wind_speed": wind.get("speed"),
        "wind_direction": wind.get("deg"),
        "sunrise": _format_unix_time(sys["sunrise"], tz_offset) if "sunrise" in sys else None,
        "sunset": _format_unix_time(sys["sunset"], tz_offset) if "sunset" in sys else None,
        "units": {
            "temperature": labels["temp"],
            "wind_speed": labels["wind"],
        },
    }
