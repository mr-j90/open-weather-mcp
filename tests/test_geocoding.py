import pytest

from tests.conftest import make_mock_response
from open_weather_mcp.tools.geocoding import geocode, reverse_geocode


LONDON_RESPONSE = [
    {
        "name": "London",
        "lat": 51.5074,
        "lon": -0.1278,
        "country": "GB",
        "state": "England",
    }
]

PORTLAND_OR_RESPONSE = [
    {
        "name": "Portland",
        "lat": 45.5152,
        "lon": -122.6784,
        "country": "US",
        "state": "Oregon",
    }
]

REVERSE_LONDON_RESPONSE = [
    {
        "name": "City of London",
        "lat": 51.5128,
        "lon": -0.0918,
        "country": "GB",
        "state": "England",
    }
]


# --- geocode tests ---


async def test_geocode_london(mock_http):
    """Criterion 11: geocode(city='London') returns results with expected fields."""
    mock_http.return_value = make_mock_response(LONDON_RESPONSE)

    results = await geocode(city="London")

    assert len(results) == 1
    loc = results[0]
    assert loc["name"] == "London"
    assert loc["lat"] == 51.5074
    assert loc["lon"] == -0.1278
    assert loc["country"] == "GB"
    assert "state" in loc


async def test_geocode_portland_or(mock_http):
    """Criterion 12: geocode with state/country filters to correct city."""
    mock_http.return_value = make_mock_response(PORTLAND_OR_RESPONSE)

    results = await geocode(city="Portland, OR, US")

    assert len(results) >= 1
    assert results[0]["state"] == "Oregon"
    assert results[0]["country"] == "US"


async def test_geocode_empty_city(mock_http):
    """Criterion 13: geocode(city='') raises a validation error."""
    with pytest.raises(ValueError, match="cannot be empty"):
        await geocode(city="")


async def test_geocode_whitespace_city(mock_http):
    """Criterion 13 edge case: whitespace-only city name."""
    with pytest.raises(ValueError, match="cannot be empty"):
        await geocode(city="   ")


async def test_geocode_nonexistent_city(mock_http):
    """Criterion 14: nonexistent city returns empty list."""
    mock_http.return_value = make_mock_response([])

    results = await geocode(city="Nonexistent_City_XYZ_12345")

    assert results == []


async def test_geocode_limit_default(mock_http):
    """Criterion 15: limit defaults to 5."""
    mock_http.return_value = make_mock_response(LONDON_RESPONSE)

    await geocode(city="London")

    call_args = mock_http.call_args
    params = call_args[1].get("params", call_args[0][1] if len(call_args[0]) > 1 else {})
    # The limit=5 should be in the request params
    assert params.get("limit") == 5


async def test_geocode_api_key_in_request(mock_http):
    """Criterion 20: API key is passed as appid parameter."""
    mock_http.return_value = make_mock_response(LONDON_RESPONSE)

    await geocode(city="London")

    call_args = mock_http.call_args
    params = call_args[1].get("params", {})
    assert params.get("appid") == "test_api_key_12345"


async def test_geocode_multiple_results(mock_http):
    """Multiple results are returned and formatted correctly."""
    multi_response = [
        {"name": "Portland", "lat": 45.5, "lon": -122.6, "country": "US", "state": "Oregon"},
        {"name": "Portland", "lat": 43.6, "lon": -70.2, "country": "US", "state": "Maine"},
    ]
    mock_http.return_value = make_mock_response(multi_response)

    results = await geocode(city="Portland")

    assert len(results) == 2
    states = {r["state"] for r in results}
    assert "Oregon" in states
    assert "Maine" in states


# --- reverse_geocode tests ---


async def test_reverse_geocode_london(mock_http):
    """Criterion 16: reverse_geocode for London coordinates."""
    mock_http.return_value = make_mock_response(REVERSE_LONDON_RESPONSE)

    results = await reverse_geocode(lat=51.5074, lon=-0.1278)

    assert len(results) >= 1
    loc = results[0]
    assert loc["country"] == "GB"
    assert loc["lat"] is not None
    assert loc["lon"] is not None


async def test_reverse_geocode_result_fields(mock_http):
    """Criterion 16: response includes name, lat, lon, country, state."""
    mock_http.return_value = make_mock_response(REVERSE_LONDON_RESPONSE)

    results = await reverse_geocode(lat=51.5074, lon=-0.1278)

    loc = results[0]
    for field in ("name", "lat", "lon", "country", "state"):
        assert field in loc


# --- API error handling tests ---


async def test_api_error_returns_runtime_error(mock_http):
    """Criterion 21: non-200 responses raise structured errors."""
    mock_http.return_value = make_mock_response(
        {"cod": 401, "message": "Invalid API key"},
        status_code=401,
    )

    with pytest.raises(RuntimeError, match="OpenWeather API error.*401.*Invalid API key"):
        await geocode(city="London")


# --- Config tests ---


async def test_missing_api_key_raises_clear_error(monkeypatch):
    """Criterion 9: missing API key gives a clear error message."""
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)

    with pytest.raises(ValueError, match="OPENWEATHER_API_KEY is not set"):
        await geocode(city="London")


# --- Server registration tests ---


async def test_server_has_geocode_tool(server):
    """Criterion 6: server declares geocode tool."""
    tools = await server.list_tools()
    tool_names = [t.name for t in tools]
    assert "geocode" in tool_names


async def test_server_has_reverse_geocode_tool(server):
    """Criterion 6: server declares reverse_geocode tool."""
    tools = await server.list_tools()
    tool_names = [t.name for t in tools]
    assert "reverse_geocode" in tool_names


async def test_server_name(server):
    """Criterion 7: server name is descriptive."""
    assert "OpenWeather" in server.name
