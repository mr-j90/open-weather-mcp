import pytest

from tests.conftest import make_mock_response
from open_weather_mcp.tools.forecast import get_forecast


def _make_forecast_entry(dt, temp, humidity, wind_speed, pop, description):
    """Helper to build a single 3-hour forecast entry."""
    return {
        "dt": dt,
        "main": {
            "temp": temp,
            "feels_like": temp - 1,
            "temp_min": temp - 2,
            "temp_max": temp + 2,
            "pressure": 1013,
            "humidity": humidity,
        },
        "weather": [{"id": 800, "main": "Clouds", "description": description, "icon": "03d"}],
        "wind": {"speed": wind_speed, "deg": 220},
        "visibility": 10000,
        "pop": pop,
    }


# 5 days of forecast data, 8 entries per day (3-hour intervals)
# Day 1: 2024-04-07 (timestamps 1712448000 to 1712473200)
# Day 2: 2024-04-08
# Day 3: 2024-04-09
# Day 4: 2024-04-10
# Day 5: 2024-04-11

def _build_forecast_response():
    """Build a realistic 5-day forecast API response."""
    entries = []
    base_ts = 1712448000  # 2024-04-07 00:00 UTC

    for day in range(5):
        day_base = base_ts + (day * 86400)
        for hour_idx in range(8):
            ts = day_base + (hour_idx * 10800)  # 3-hour intervals
            temp = 10 + day + (hour_idx % 4)  # Varying temps
            entries.append(_make_forecast_entry(
                dt=ts,
                temp=temp,
                humidity=60 + (hour_idx * 2),
                wind_speed=3.0 + (hour_idx * 0.5),
                pop=0.1 * hour_idx,
                description="scattered clouds" if hour_idx < 5 else "light rain",
            ))

    return {
        "list": entries,
        "city": {
            "name": "London",
            "country": "GB",
            "coord": {"lat": 51.5074, "lon": -0.1278},
        },
    }


FORECAST_RESPONSE = _build_forecast_response()


# --- Criterion 1: Tool registration ---


async def test_server_has_forecast_tool(server):
    """Criterion 1: get_forecast is listed as an available tool."""
    tools = await server.list_tools()
    tool_names = [t.name for t in tools]
    assert "get_forecast" in tool_names


# --- Criterion 2: Tool description ---


async def test_forecast_tool_has_description(server):
    """Criterion 2: tool has a clear description."""
    tools = await server.list_tools()
    tool = next(t for t in tools if t.name == "get_forecast")
    assert "forecast" in tool.description.lower()


# --- Criterion 3: Returns daily summaries ---


async def test_forecast_returns_daily_summaries(mock_http):
    """Criterion 3: returns a list of daily forecast summaries."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London")

    assert "days" in result
    assert isinstance(result["days"], list)
    assert len(result["days"]) == 5


# --- Criterion 4: Daily summary fields ---


async def test_daily_summary_fields(mock_http):
    """Criterion 4: each daily summary has required fields."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London")

    day = result["days"][0]
    expected_fields = [
        "date", "temp_min", "temp_max", "humidity",
        "wind_speed", "precipitation_probability", "description",
    ]
    for field in expected_fields:
        assert field in day, f"Missing field: {field}"


# --- Criterion 5: days=3 returns 3 days ---


async def test_forecast_3_days(mock_http):
    """Criterion 5: days=3 returns exactly 3 days."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London", days=3)

    assert len(result["days"]) == 3


# --- Criterion 6: days=1 returns 1 day ---


async def test_forecast_1_day(mock_http):
    """Criterion 6: days=1 returns exactly 1 day."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London", days=1)

    assert len(result["days"]) == 1


# --- Criterion 7: days defaults to 5 ---


async def test_forecast_default_days(mock_http):
    """Criterion 7: days defaults to 5."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London")

    assert len(result["days"]) == 5


# --- Criterion 8: Unit selection ---


async def test_forecast_metric_units(mock_http):
    """Criterion 8: metric units passed to API."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    await get_forecast(city="London", units="metric")

    call_params = mock_http.call_args[1].get("params", {})
    assert call_params.get("units") == "metric"


async def test_forecast_imperial_units(mock_http):
    """Criterion 8: imperial units passed to API."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    await get_forecast(city="London", units="imperial")

    call_params = mock_http.call_args[1].get("params", {})
    assert call_params.get("units") == "imperial"


# --- Criterion 9: Unit labels ---


async def test_forecast_unit_labels_metric(mock_http):
    """Criterion 9: response includes unit labels matching weather tool."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London", units="metric")

    assert result["units"]["temperature"] == "°C"
    assert result["units"]["wind_speed"] == "m/s"


async def test_forecast_unit_labels_imperial(mock_http):
    """Criterion 9: imperial unit labels."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London", units="imperial")

    assert result["units"]["temperature"] == "°F"
    assert result["units"]["wind_speed"] == "mph"


# --- Criterion 10: Grouped by calendar day ---


async def test_forecast_grouped_by_day(mock_http):
    """Criterion 10: entries are grouped by calendar day."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London")

    dates = [day["date"] for day in result["days"]]
    # All dates should be unique
    assert len(dates) == len(set(dates))
    # Dates should be in YYYY-MM-DD format
    for date in dates:
        assert len(date) == 10
        assert date[4] == "-"


# --- Criterion 11: temp_min is lowest ---


async def test_temp_min_is_lowest(mock_http):
    """Criterion 11: temp_min is the lowest temp across intervals."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London")

    day = result["days"][0]
    # Day 0: temps are 10 + 0 + (hour_idx % 4) = 10, 11, 12, 13, 10, 11, 12, 13
    assert day["temp_min"] == 10


# --- Criterion 12: temp_max is highest ---


async def test_temp_max_is_highest(mock_http):
    """Criterion 12: temp_max is the highest temp across intervals."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London")

    day = result["days"][0]
    assert day["temp_max"] == 13


# --- Criterion 13: precipitation_probability is max ---


async def test_precipitation_probability_is_max(mock_http):
    """Criterion 13: precipitation_probability is the max across intervals."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London")

    day = result["days"][0]
    # pop values: 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7
    assert day["precipitation_probability"] == 0.7


# --- Criterion 14: description is most common ---


async def test_description_most_common(mock_http):
    """Criterion 14: description is the most common across intervals."""
    mock_http.return_value = make_mock_response(FORECAST_RESPONSE)

    result = await get_forecast(city="London")

    day = result["days"][0]
    # 5 "scattered clouds" vs 3 "light rain"
    assert day["description"] == "scattered clouds"


# --- Criterion 15: Empty city ---


async def test_forecast_empty_city(mock_http):
    """Criterion 15: empty city returns validation error."""
    with pytest.raises(ValueError, match="cannot be empty"):
        await get_forecast(city="")


# --- Criterion 16: days=0 rejected ---


async def test_forecast_days_zero_rejected(server):
    """Criterion 16: days=0 returns validation error."""
    try:
        await server.call_tool("get_forecast", {"city": "London", "days": 0})
        pytest.fail("Should have raised a validation error")
    except Exception as e:
        assert "greater than or equal to 1" in str(e)


# --- Criterion 17: days=6 rejected ---


async def test_forecast_days_six_rejected(server):
    """Criterion 17: days=6 returns validation error."""
    try:
        await server.call_tool("get_forecast", {"city": "London", "days": 6})
        pytest.fail("Should have raised a validation error")
    except Exception as e:
        assert "less than or equal to 5" in str(e)


# --- Criterion 18: API errors ---


async def test_forecast_api_error(mock_http):
    """Criterion 18: API errors return clear messages."""
    mock_http.return_value = make_mock_response(
        {"cod": "404", "message": "city not found"},
        status_code=404,
    )

    with pytest.raises(RuntimeError, match="city not found"):
        await get_forecast(city="NonexistentCity12345")


# --- Criterion 22: No regressions ---


async def test_no_regressions(server):
    """Criterion 22: all prior tools still registered."""
    tools = await server.list_tools()
    tool_names = [t.name for t in tools]
    assert "geocode" in tool_names
    assert "reverse_geocode" in tool_names
    assert "get_current_weather" in tool_names
    assert "get_forecast" in tool_names
