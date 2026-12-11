import httpx

try:
    from .exceptions import CityNotFoundError, ExternalAPIError
except ImportError:
    from exceptions import CityNotFoundError, ExternalAPIError


async def aget_weather_data(city: str, client: httpx.AsyncClient) -> dict:
    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1"
        geo_response = await client.get(geo_url)
        geo_data = geo_response.json()
    except httpx.RequestError as e:
        raise ExternalAPIError(f"Could not reach geocoding service: {e}") from e

    if "results" not in geo_data or len(geo_data["results"]) == 0:
        raise CityNotFoundError(city)

    latitude = geo_data["results"][0]["latitude"]
    longitude = geo_data["results"][0]["longitude"]

    try:
        weather_url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={latitude}&longitude={longitude}&current_weather=true"
        )
        weather_response = await client.get(weather_url)
        weather_data = weather_response.json()
    except httpx.RequestError as e:
        raise ExternalAPIError(f"Could not reach weather service: {e}") from e

    current = weather_data["current_weather"]

    return {
        "city": city,
        "temperature": current["temperature"],
        "windspeed": current["windspeed"],
    }
