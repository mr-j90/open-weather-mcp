import pytest

from tests.conftest import make_mock_response
from open_weather_mcp.tools.air_quality import get_air_quality


GEOCODE_LONDON_RESPONSE = [
    {
        "name": "London",
        "lat": 51.5074,
        "lon": -0.1278,
        "country": "GB",
        "state": "England",
    }
]

GEOCODE_PORTLAND_RESPONSE = [
    {
        "name": "Portland",
        "lat": 45.5152,
        "lon": -122.6784,
        "country": "US",
        "state": "Oregon",
    }
]

AIR_QUALITY_RESPONSE = {
    "coord": {"lon": -0.1278, "lat": 51.5074},
    "list": [
        {
            "dt": 1712400000,
            "main": {"aqi": 2},
            "components": {
                "co": 230.31,
                "no": 0.55,
                "no2": 15.18,
                "o3": 68.72,
                "so2": 3.58,
                "pm2_5": 8.42,
                "pm10": 12.37,
                "nh3": 1.21,
            },
        }
    ],
}

AIR_QUALITY_POOR_RESPONSE = {
    "coord": {"lon": -0.1278, "lat": 51.5074},
    "list": [
        {
            "dt": 1712400000,
            "main": {"aqi": 4},
            "components": {
                "co": 550.0,
                "no": 5.0,
                "no2": 45.0,
                "o3": 120.0,
                "so2": 20.0,
                "pm2_5": 55.0,
                "pm10": 80.0,
                "nh3": 10.0,
            },
        }
    ],
}


def _setup_air_quality_mock(mock_http, geocode_response, air_response):
    """Set up mock to return geocode response first, then air quality response."""
    mock_http.side_effect = [
        make_mock_response(geocode_response),
        make_mock_response(air_response),
    ]


# --- Criterion 1: Tool registration ---


async def test_server_has_air_quality_tool(server):
    """Criterion 1: get_air_quality is listed as an available tool."""
    tools = await server.list_tools()
    tool_names = [t.name for t in tools]
    assert "get_air_quality" in tool_names


# --- Criterion 2: Tool description ---


async def test_air_quality_tool_has_description(server):
    """Criterion 2: tool has a clear description."""
    tools = await server.list_tools()
    tool = next(t for t in tools if t.name == "get_air_quality")
    assert "air quality" in tool.description.lower()


# --- Criterion 3: Returns expected fields ---


async def test_air_quality_returns_fields(mock_http):
    """Criterion 3: returns aqi, aqi_label, and pollutants fields."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    result = await get_air_quality(city="London")

    assert "aqi" in result
    assert "aqi_label" in result
    assert "pollutants" in result
    assert "advisory" in result


# --- Criterion 4: AQI is integer 1-5 ---


async def test_aqi_is_integer(mock_http):
    """Criterion 4: aqi is an integer."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    result = await get_air_quality(city="London")

    assert isinstance(result["aqi"], int)
    assert 1 <= result["aqi"] <= 5


# --- Criterion 5: AQI label mapping ---


async def test_aqi_label_good(mock_http):
    """Criterion 5: AQI 2 maps to 'Fair'."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    result = await get_air_quality(city="London")

    assert result["aqi"] == 2
    assert result["aqi_label"] == "Fair"


async def test_aqi_label_poor(mock_http):
    """Criterion 5: AQI 4 maps to 'Poor'."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_POOR_RESPONSE)

    result = await get_air_quality(city="London")

    assert result["aqi"] == 4
    assert result["aqi_label"] == "Poor"


# --- Criterion 6: Pollutant fields ---


async def test_pollutant_fields(mock_http):
    """Criterion 6: pollutants includes pm2_5, pm10, o3, no2, so2, co."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    result = await get_air_quality(city="London")

    pollutants = result["pollutants"]
    expected = ["pm2_5", "pm10", "o3", "no2", "so2", "co"]
    for p in expected:
        assert p in pollutants, f"Missing pollutant: {p}"
        assert isinstance(pollutants[p], (int, float)), f"Pollutant {p} should be numeric"


async def test_pollutant_values(mock_http):
    """Criterion 6: pollutant values match API response."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    result = await get_air_quality(city="London")

    assert result["pollutants"]["pm2_5"] == 8.42
    assert result["pollutants"]["pm10"] == 12.37
    assert result["pollutants"]["o3"] == 68.72
    assert result["pollutants"]["co"] == 230.31


# --- Criterion 7: Unit is µg/m³ ---


async def test_pollutant_unit(mock_http):
    """Criterion 7: pollutant unit is µg/m³."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    result = await get_air_quality(city="London")

    assert result["pollutant_unit"] == "µg/m³"


# --- Criterion 8: Safety advisory ---


async def test_advisory_fair(mock_http):
    """Criterion 8: fair AQI includes appropriate advisory."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    result = await get_air_quality(city="London")

    assert "safe" in result["advisory"].lower() or "fair" in result["advisory"].lower()


async def test_advisory_poor(mock_http):
    """Criterion 8: poor AQI warns about outdoor activities."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_POOR_RESPONSE)

    result = await get_air_quality(city="London")

    assert "limit" in result["advisory"].lower() or "avoid" in result["advisory"].lower()


# --- Criterion 9: Geocoding integration ---


async def test_geocoding_called_first(mock_http):
    """Criterion 9: tool resolves city to lat/lon via geocoding."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    await get_air_quality(city="London")

    # First call should be geocoding
    first_call = mock_http.call_args_list[0]
    assert "/geo/1.0/direct" in first_call[0][0]


# --- Criterion 10: Lat/lon passed to air pollution API ---


async def test_lat_lon_passed_to_api(mock_http):
    """Criterion 10: lat/lon from geocoding passed to air pollution API."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    await get_air_quality(city="London")

    # Second call should be air pollution with lat/lon
    second_call = mock_http.call_args_list[1]
    params = second_call[1].get("params", {})
    assert params.get("lat") == 51.5074
    assert params.get("lon") == -0.1278


# --- Criterion 11: Portland disambiguation ---


async def test_portland_or_resolution(mock_http):
    """Criterion 11: Portland, OR, US resolves correctly."""
    _setup_air_quality_mock(mock_http, GEOCODE_PORTLAND_RESPONSE, AIR_QUALITY_RESPONSE)

    result = await get_air_quality(city="Portland, OR, US")

    assert result["city"] == "Portland"
    assert result["country"] == "US"


# --- Criterion 12: Empty city ---


async def test_empty_city_raises_error(mock_http):
    """Criterion 12: empty city returns validation error."""
    with pytest.raises(ValueError, match="cannot be empty"):
        await get_air_quality(city="")


# --- Criterion 13: City not found ---


async def test_city_not_found(mock_http):
    """Criterion 13: nonexistent city returns clear error."""
    mock_http.return_value = make_mock_response([])  # Empty geocode response

    with pytest.raises(ValueError, match="City not found"):
        await get_air_quality(city="Nonexistent_City_XYZ")


# --- Criterion 14: API error ---


async def test_api_error(mock_http):
    """Criterion 14: API errors return clear messages."""
    mock_http.side_effect = [
        make_mock_response(GEOCODE_LONDON_RESPONSE),
        make_mock_response({"message": "server error"}, status_code=500),
    ]

    with pytest.raises(RuntimeError, match="server error"):
        await get_air_quality(city="London")


# --- Criterion 17: Both APIs mocked ---


async def test_two_api_calls_made(mock_http):
    """Criterion 17: both geocoding and air pollution APIs are called."""
    _setup_air_quality_mock(mock_http, GEOCODE_LONDON_RESPONSE, AIR_QUALITY_RESPONSE)

    await get_air_quality(city="London")

    assert mock_http.call_count == 2


# --- Criterion 18: No regressions ---


async def test_no_regressions(server):
    """Criterion 18: all prior tools still registered."""
    tools = await server.list_tools()
    tool_names = [t.name for t in tools]
    assert "geocode" in tool_names
    assert "reverse_geocode" in tool_names
    assert "get_current_weather" in tool_names
    assert "get_forecast" in tool_names
    assert "get_air_quality" in tool_names
