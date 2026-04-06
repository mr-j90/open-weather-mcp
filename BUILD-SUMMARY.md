# Build Summary — OpenWeather MCP Server

## What was built

An MCP server that exposes OpenWeather API data as 5 tools for AI assistants. Built with FastMCP 3.2, Python, httpx, and uv.

### Tools

| Tool | Description |
|------|-------------|
| `geocode` | City name → lat/lon coordinates |
| `reverse_geocode` | Lat/lon → place names |
| `get_current_weather` | Current conditions with temp, humidity, wind, sunrise/sunset |
| `get_forecast` | 1–5 day forecast with daily high/low, precipitation, conditions |
| `get_air_quality` | AQI (1–5), pollutant levels, safety advisory |

### Key features
- **Unit selection**: metric/imperial/standard on weather and forecast tools
- **Day-grouped forecasts**: 3-hour API data aggregated into daily summaries
- **AQI advisories**: Human-readable safety guidance per air quality level
- **City name resolution**: All tools accept city names (with optional state/country)
- **Consistent error handling**: Clear messages for bad input, missing API key, API failures

## How to run

```bash
# 1. Install
uv sync

# 2. Configure
cp .env.example .env
# Edit .env and add your OpenWeather API key

# 3. Run the server
uv run fastmcp run

# 4. Run tests
uv run pytest tests/ -v
```

### Add to Claude Code
Add to your Claude Code MCP settings:
```json
{
  "mcpServers": {
    "openweather": {
      "command": "uv",
      "args": ["run", "fastmcp", "run"],
      "cwd": "/path/to/open-weather-mcp",
      "env": {
        "OPENWEATHER_API_KEY": "your_key_here"
      }
    }
  }
}
```

## What works well
- All 5 tools tested with 73 pytest tests (100% pass)
- Mocked HTTP throughout — no API calls during testing
- Consistent patterns across all tools (validation, error handling, response shape)
- FastMCP 3.x integration with proper Pydantic validation on tool parameters

## Known limitations
- No connection pooling (new httpx client per request) — fine for MCP tool call volume
- Air quality tool makes 2 API calls (geocode + air pollution) — could cache geocoding results
- Forecast day grouping uses UTC dates, which may not match the local timezone of the queried city

## Project structure
```
src/open_weather_mcp/
├── __init__.py          # Package entry
├── server.py            # FastMCP server with all tools registered
├── config.py            # .env loading, API key retrieval
├── client.py            # Shared async HTTP client
└── tools/
    ├── geocoding.py     # geocode, reverse_geocode
    ├── weather.py       # get_current_weather
    ├── forecast.py      # get_forecast
    └── air_quality.py   # get_air_quality

tests/
├── conftest.py          # Shared fixtures (mock HTTP, fake API key)
├── test_geocoding.py    # 15 tests
├── test_weather.py      # 18 tests
├── test_forecast.py     # 21 tests
└── test_air_quality.py  # 19 tests
```
