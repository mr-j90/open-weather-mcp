from fastmcp import FastMCP

from open_weather_mcp.tools.geocoding import geocode, reverse_geocode
from open_weather_mcp.tools.air_quality import get_air_quality
from open_weather_mcp.tools.forecast import get_forecast
from open_weather_mcp.tools.weather import get_current_weather

mcp = FastMCP(name="OpenWeather MCP")

mcp.tool(geocode)
mcp.tool(reverse_geocode)
mcp.tool(get_current_weather)
mcp.tool(get_forecast)
mcp.tool(get_air_quality)
