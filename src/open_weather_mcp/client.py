import httpx

from open_weather_mcp.config import get_api_key

BASE_URL = "https://api.openweathermap.org"


async def openweather_request(path: str, params: dict | None = None) -> dict | list:
    """Make an authenticated request to the OpenWeather API.

    Returns the parsed JSON response. Raises an error with a clear
    message on non-200 responses.
    """
    api_key = get_api_key()
    request_params = {"appid": api_key}
    if params:
        request_params.update(params)

    async with httpx.AsyncClient() as http:
        response = await http.get(f"{BASE_URL}{path}", params=request_params)

    if response.status_code != 200:
        error_body = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
        message = error_body.get("message", response.text)
        raise RuntimeError(
            f"OpenWeather API error ({response.status_code}): {message}"
        )

    return response.json()
