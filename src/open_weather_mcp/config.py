import os

from dotenv import load_dotenv

load_dotenv()


def get_api_key() -> str:
    """Return the OpenWeather API key or raise a clear error."""
    key = os.environ.get("OPENWEATHER_API_KEY", "")
    if not key:
        raise ValueError(
            "OPENWEATHER_API_KEY is not set. "
            "Add it to your .env file or export it as an environment variable."
        )
    return key
