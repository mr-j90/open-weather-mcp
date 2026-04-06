from typing import Annotated

from pydantic import Field

from open_weather_mcp.client import openweather_request
from open_weather_mcp.tools.geocoding import geocode

AQI_LABELS = {
    1: "Good",
    2: "Fair",
    3: "Moderate",
    4: "Poor",
    5: "Very Poor",
}

AQI_ADVISORIES = {
    1: "Air quality is good. Safe for all outdoor activities.",
    2: "Air quality is fair. Generally safe for outdoor activities.",
    3: "Air quality is moderate. Sensitive groups should limit prolonged outdoor exertion.",
    4: "Air quality is poor. Limit outdoor activities, especially for sensitive groups.",
    5: "Air quality is very poor. Avoid outdoor activities.",
}


async def get_air_quality(
    city: Annotated[str, Field(description="City name, optionally with state and country code (e.g. 'London' or 'Portland, OR, US')")],
) -> dict:
    """Get current air quality data for a city.

    Returns the Air Quality Index (1-5), human-readable label, individual
    pollutant concentrations (PM2.5, PM10, O3, NO2, SO2, CO) in µg/m³,
    and a safety advisory.
    """
    if not city or not city.strip():
        raise ValueError("City name cannot be empty.")

    # Resolve city to coordinates via geocoding
    locations = await geocode(city=city.strip(), limit=1)
    if not locations:
        raise ValueError(f"City not found: '{city}'. Please check the city name and try again.")

    lat = locations[0]["lat"]
    lon = locations[0]["lon"]

    data = await openweather_request(
        "/data/2.5/air_pollution",
        params={"lat": lat, "lon": lon},
    )

    entry = data.get("list", [{}])[0]
    main = entry.get("main", {})
    components = entry.get("components", {})
    aqi = main.get("aqi", 0)

    return {
        "city": locations[0]["name"],
        "country": locations[0]["country"],
        "aqi": aqi,
        "aqi_label": AQI_LABELS.get(aqi, "Unknown"),
        "advisory": AQI_ADVISORIES.get(aqi, "No advisory available."),
        "pollutants": {
            "pm2_5": components.get("pm2_5"),
            "pm10": components.get("pm10"),
            "o3": components.get("o3"),
            "no2": components.get("no2"),
            "so2": components.get("so2"),
            "co": components.get("co"),
        },
        "pollutant_unit": "µg/m³",
    }
