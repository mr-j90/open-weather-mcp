from unittest.mock import AsyncMock, patch

import httpx
import pytest

from open_weather_mcp.server import mcp


@pytest.fixture(autouse=True)
def set_api_key(monkeypatch):
    """Ensure a fake API key is set for all tests."""
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test_api_key_12345")


def make_mock_response(json_data, status_code=200):
    """Create a mock httpx.Response."""
    response = httpx.Response(
        status_code=status_code,
        json=json_data,
        request=httpx.Request("GET", "https://api.openweathermap.org/test"),
    )
    return response


@pytest.fixture
def mock_http():
    """Patch httpx.AsyncClient to return controlled responses.

    Usage:
        def test_something(mock_http):
            mock_http.return_value = make_mock_response({"key": "value"})
            # ... call tool ...
    """
    with patch("open_weather_mcp.client.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)
        yield mock_client.get


@pytest.fixture
def server():
    """Return the FastMCP server instance."""
    return mcp
