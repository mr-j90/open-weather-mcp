import pytest

from tests.conftest import make_mock_response
from open_weather_mcp.tools.weather import get_current_weather


LONDON_WEATHER_RESPONSE = {
    "coord": {"lon": -0.1278, "lat": 51.5074},
    "weather": [{"id": 802, "main": "Clouds", "description": "scattered clouds", "icon": "03d"}],
    "main": {
        "temp": 15.2,
        "feels_like": 14.1,
        "temp_min": 13.0,
        "temp_max": 17.0,
        "pressure": 1013,
        "humidity": 72,
    },
    "wind": {"speed": 3.6, "deg": 220},
    "visibility": 10000,
    "dt": 1712400000,
    "sys": {"country": "GB", "sunrise": 1712380800, "sunset": 1712428800},
    "timezone": 3600,
    "name": "London",
}


def _make_weather_response(overrides=None, units="metric"):
    """Create a weather response with optional overrides."""
    data = {**LONDON_WEATHER_RESPONSE}
    if overrides:
        data.update(overrides)
    return make_mock_response(data)


# --- Criterion 1: Tool registration ---


async def test_server_has_weather_tool(server):
    """Criterion 1: get_current_weather is listed as an available tool."""
    tools = await server.list_tools()
    tool_names = [t.name for t in tools]
    assert "get_current_weather" in tool_names


# --- Criterion 2: Tool description ---


async def test_weather_tool_has_description(server):
    """Criterion 2: tool has a clear description."""
    tools = await server.list_tools()
    tool = next(t for t in tools if t.name == "get_current_weather")
    assert "weather" in tool.description.lower()
    assert len(tool.description) > 20


# --- Criterion 3: Basic fields ---


async def test_current_weather_returns_all_fields(mock_http):
    """Criterion 3: returns all expected weather fields."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London")

    expected_fields = [
        "temperature", "feels_like", "humidity", "wind_speed",
        "wind_direction", "pressure", "visibility", "description",
    ]
    for field in expected_fields:
        assert field in result, f"Missing field: {field}"


async def test_current_weather_field_values(mock_http):
    """Criterion 3: field values match API response."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London")

    assert result["temperature"] == 15.2
    assert result["feels_like"] == 14.1
    assert result["humidity"] == 72
    assert result["wind_speed"] == 3.6
    assert result["wind_direction"] == 220
    assert result["pressure"] == 1013
    assert result["visibility"] == 10000
    assert result["description"] == "scattered clouds"


# --- Criterion 4: Metric units ---


async def test_metric_units(mock_http):
    """Criterion 4: metric returns Celsius and m/s."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London", units="metric")

    assert result["units"]["temperature"] == "°C"
    assert result["units"]["wind_speed"] == "m/s"
    # Verify units param was sent to API
    call_params = mock_http.call_args[1].get("params", {})
    assert call_params.get("units") == "metric"


# --- Criterion 5: Imperial units ---


async def test_imperial_units(mock_http):
    """Criterion 5: imperial returns Fahrenheit and mph."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London", units="imperial")

    assert result["units"]["temperature"] == "°F"
    assert result["units"]["wind_speed"] == "mph"
    call_params = mock_http.call_args[1].get("params", {})
    assert call_params.get("units") == "imperial"


# --- Criterion 6: Standard units ---


async def test_standard_units(mock_http):
    """Criterion 6: standard returns Kelvin."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London", units="standard")

    assert result["units"]["temperature"] == "K"


# --- Criterion 7: Default units ---


async def test_default_units_is_metric(mock_http):
    """Criterion 7: units defaults to metric when not specified."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London")

    assert result["units"]["temperature"] == "°C"
    call_params = mock_http.call_args[1].get("params", {})
    assert call_params.get("units") == "metric"


# --- Criterion 8: Sunrise/sunset ---


async def test_sunrise_sunset_human_readable(mock_http):
    """Criterion 8: sunrise/sunset are human-readable strings, not unix timestamps."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London")

    assert isinstance(result["sunrise"], str)
    assert isinstance(result["sunset"], str)
    # Should be HH:MM format
    assert ":" in result["sunrise"]
    assert ":" in result["sunset"]
    # Should NOT be raw integers
    assert not result["sunrise"].isdigit()


# --- Criterion 9: Weather description ---


async def test_weather_description(mock_http):
    """Criterion 9: response includes plain-language weather description."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London")

    assert result["description"] == "scattered clouds"


# --- Criterion 10: City name and country ---


async def test_city_and_country_in_response(mock_http):
    """Criterion 10: response includes city name and country code."""
    mock_http.return_value = _make_weather_response()

    result = await get_current_weather(city="London")

    assert result["city"] == "London"
    assert result["country"] == "GB"


# --- Criterion 11: City name resolution ---


async def test_city_name_sent_as_q_param(mock_http):
    """Criterion 11: city name is passed to the weather API's q parameter."""
    mock_http.return_value = _make_weather_response()

    await get_current_weather(city="London")

    call_params = mock_http.call_args[1].get("params", {})
    assert call_params.get("q") == "London"


# --- Criterion 12: Portland disambiguation ---


async def test_portland_or_resolution(mock_http):
    """Criterion 12: Portland, OR, US is passed correctly."""
    portland_response = {**LONDON_WEATHER_RESPONSE, "name": "Portland"}
    portland_response["sys"] = {"country": "US", "sunrise": 1712380800, "sunset": 1712428800}
    mock_http.return_value = make_mock_response(portland_response)

    result = await get_current_weather(city="Portland, OR, US")

    call_params = mock_http.call_args[1].get("params", {})
    assert call_params.get("q") == "Portland, OR, US"
    assert result["city"] == "Portland"


# --- Criterion 13: Empty city ---


async def test_empty_city_raises_error(mock_http):
    """Criterion 13: empty city returns validation error."""
    with pytest.raises(ValueError, match="cannot be empty"):
        await get_current_weather(city="")


# --- Criterion 14: Invalid units ---


async def test_invalid_units_rejected(server):
    """Criterion 14: invalid units returns validation error via MCP call path."""
    try:
        await server.call_tool("get_current_weather", {"city": "London", "units": "invalid_unit"})
        pytest.fail("Should have raised a validation error")
    except Exception as e:
        assert "input should be" in str(e).lower() or "invalid" in str(e).lower()


# --- Criterion 15: API 404 ---


async def test_api_404_clear_error(mock_http):
    """Criterion 15: API 404 returns clear error message."""
    mock_http.return_value = make_mock_response(
        {"cod": "404", "message": "city not found"},
        status_code=404,
    )

    with pytest.raises(RuntimeError, match="city not found"):
        await get_current_weather(city="NonexistentCity12345")


# --- Criterion 16: Missing API key ---


async def test_missing_api_key(monkeypatch):
    """Criterion 16: missing API key returns config error."""
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)

    with pytest.raises(ValueError, match="OPENWEATHER_API_KEY is not set"):
        await get_current_weather(city="London")


# --- Criterion 20: No regressions ---


async def test_existing_geocode_tools_still_work(server):
    """Criterion 20: existing Cycle 1 tools still registered."""
    tools = await server.list_tools()
    tool_names = [t.name for t in tools]
    assert "geocode" in tool_names
    assert "reverse_geocode" in tool_names
