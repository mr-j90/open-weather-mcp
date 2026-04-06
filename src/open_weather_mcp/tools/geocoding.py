from typing import Annotated

from pydantic import Field

from open_weather_mcp.client import openweather_request


async def geocode(
    city: Annotated[str, Field(description="City name, optionally with state and country code (e.g. 'London' or 'Portland, OR, US')")],
    limit: Annotated[int, Field(description="Maximum number of results (1-5)", ge=1, le=5)] = 5,
) -> list[dict]:
    """Convert a city name to geographic coordinates (latitude/longitude).

    Returns a list of matching locations with name, lat, lon, country, and state fields.
    """
    if not city or not city.strip():
        raise ValueError("City name cannot be empty.")

    results = await openweather_request(
        "/geo/1.0/direct",
        params={"q": city.strip(), "limit": limit},
    )

    return [
        {
            "name": loc.get("name"),
            "lat": loc.get("lat"),
            "lon": loc.get("lon"),
            "country": loc.get("country"),
            "state": loc.get("state", ""),
        }
        for loc in results
    ]


async def reverse_geocode(
    lat: Annotated[float, Field(description="Latitude (-90 to 90)", ge=-90, le=90)],
    lon: Annotated[float, Field(description="Longitude (-180 to 180)", ge=-180, le=180)],
    limit: Annotated[int, Field(description="Maximum number of results (1-5)", ge=1, le=5)] = 5,
) -> list[dict]:
    """Convert geographic coordinates to location names.

    Returns a list of matching locations near the given coordinates.
    """
    results = await openweather_request(
        "/geo/1.0/reverse",
        params={"lat": lat, "lon": lon, "limit": limit},
    )

    return [
        {
            "name": loc.get("name"),
            "lat": loc.get("lat"),
            "lon": loc.get("lon"),
            "country": loc.get("country"),
            "state": loc.get("state", ""),
        }
        for loc in results
    ]
