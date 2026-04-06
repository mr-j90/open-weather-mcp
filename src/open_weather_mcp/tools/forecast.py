from collections import Counter
from datetime import UTC, datetime
from itertools import groupby
from typing import Annotated, Literal

from pydantic import Field

from open_weather_mcp.client import openweather_request
from open_weather_mcp.tools.weather import UNIT_LABELS

Units = Literal["metric", "imperial", "standard"]


def _date_key(entry: dict) -> str:
    """Extract the date string from a forecast entry's timestamp."""
    dt = datetime.fromtimestamp(entry["dt"], tz=UTC)
    return dt.strftime("%Y-%m-%d")


def _summarize_day(date: str, entries: list[dict]) -> dict:
    """Aggregate 3-hour forecast entries into a daily summary."""
    temps = [e["main"]["temp"] for e in entries]
    humidities = [e["main"]["humidity"] for e in entries]
    wind_speeds = [e["wind"]["speed"] for e in entries]
    pops = [e.get("pop", 0) for e in entries]
    descriptions = [e["weather"][0]["description"] for e in entries if e.get("weather")]

    # Most common description for the day
    most_common_desc = Counter(descriptions).most_common(1)
    description = most_common_desc[0][0] if most_common_desc else ""

    return {
        "date": date,
        "temp_min": min(temps),
        "temp_max": max(temps),
        "humidity": round(sum(humidities) / len(humidities)),
        "wind_speed": round(max(wind_speeds), 1),
        "precipitation_probability": round(max(pops), 2),
        "description": description,
    }


async def get_forecast(
    city: Annotated[str, Field(description="City name, optionally with state and country code (e.g. 'London' or 'Portland, OR, US')")],
    days: Annotated[int, Field(description="Number of forecast days (1-5)", ge=1, le=5)] = 5,
    units: Annotated[Units, Field(description="Unit system: 'metric' (Celsius, m/s), 'imperial' (Fahrenheit, mph), or 'standard' (Kelvin, m/s)")] = "metric",
) -> dict:
    """Get a multi-day weather forecast for a city.

    Returns daily summaries with high/low temperatures, humidity, wind speed,
    precipitation probability, and weather description for each day.
    """
    if not city or not city.strip():
        raise ValueError("City name cannot be empty.")

    data = await openweather_request(
        "/data/2.5/forecast",
        params={"q": city.strip(), "units": units},
    )

    entries = data.get("list", [])
    city_info = data.get("city", {})

    # Group entries by date
    daily_groups: list[tuple[str, list[dict]]] = []
    for date, group in groupby(entries, key=_date_key):
        daily_groups.append((date, list(group)))

    # Summarize each day, limited to requested number of days
    daily_summaries = [
        _summarize_day(date, group_entries)
        for date, group_entries in daily_groups[:days]
    ]

    labels = UNIT_LABELS[units]

    return {
        "city": city_info.get("name", ""),
        "country": city_info.get("country", ""),
        "days": daily_summaries,
        "units": {
            "temperature": labels["temp"],
            "wind_speed": labels["wind"],
        },
    }
