"""
Open-Meteo client (https://open-meteo.com): free weather data, no API key.

1. Geocoding: city name -> latitude/longitude.
2. Forecast: real forecast for dates within the next ~16 days.
    Later dates: "typical weather" = the same dates last year (historical archive).

fetch_weather() never raises: on any problem it returns {"error": ...}, so callers
(like the AI's get_weather tool) can carry on without weather instead of crashing.
Weather data by Open-Meteo.com (free for non-commercial use, attribution required).
"""

import datetime as dt

import httpx

from .http import make_client

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_DAYS_AHEAD = 15  # Open-Meteo forecasts up to 16 days ahead

# WMO weather codes -> plain words (https://open-meteo.com/en/docs)
WEATHER_CODES = {
    0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 48: "fog",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 56: "freezing drizzle", 57: "freezing drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain", 66: "freezing rain", 67: "freezing rain",
    71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains",
    80: "rain showers", 81: "rain showers", 82: "heavy rain showers",
    85: "snow showers", 86: "heavy snow showers",
    95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with hail",
}


def fetch_weather(city: str, start_date: str, days: int, today: dt.date | None = None) -> dict:
    """Daily weather for `days` days starting at `start_date` (YYYY-MM-DD) in `city`."""
    try:
        start = dt.date.fromisoformat(start_date)
    except ValueError:
        return {"error": f"start_date must be YYYY-MM-DD, got {start_date!r}"}
    days = max(1, min(int(days), 14))
    end = start + dt.timedelta(days=days - 1)
    today = today or dt.date.today()

    try:
        with make_client() as client:  # system certificates + 10 s timeout
            place = _geocode(client, city)
            if place is None:
                return {"error": f"Could not find a place called {city!r}"}

            if today <= start and end <= today + dt.timedelta(days=FORECAST_DAYS_AHEAD):
                source = "forecast"
                daily = _get(client, FORECAST_URL, place, start, end,
                            "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code")
            else:
                # Too far ahead (or in the past): use the same dates one year earlier as "typical".
                source = "typical weather (same dates last year)"
                last_year = lambda d: d.replace(year=d.year - 1) if not (d.month == 2 and d.day == 29) else d.replace(year=d.year - 1, day=28)  # noqa: E731
                daily = _get(client, ARCHIVE_URL, place, last_year(start), last_year(end),
                            "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code")
    except httpx.HTTPError as exc:
        # Include the reason (e.g. SSL certificate, timeout, DNS) so problems are easy to diagnose.
        return {"error": f"Weather service unavailable: {exc.__class__.__name__}: {exc}"[:300]}

    results = []
    for i in range(len(daily.get("time", []))):
        high, low = daily["temperature_2m_max"][i], daily["temperature_2m_min"][i]
        day = {
            "date": (start + dt.timedelta(days=i)).isoformat(),
            "conditions": WEATHER_CODES.get(daily["weather_code"][i], "mixed"),
            "high": f"{high:.0f}°C / {high * 9 / 5 + 32:.0f}°F" if high is not None else "?",
            "low": f"{low:.0f}°C / {low * 9 / 5 + 32:.0f}°F" if low is not None else "?",
        }
        if "precipitation_probability_max" in daily:
            day["rain_chance"] = f"{daily['precipitation_probability_max'][i] or 0}%"
        else:
            day["rain_mm"] = daily["precipitation_sum"][i]
        results.append(day)

    return {"place": f"{place['name']}, {place.get('country', '')}".strip(", "), "source": source, "days": results}


def _geocode(client: httpx.Client, city: str) -> dict | None:
    name = city.split(",")[0].strip()  # "Rome, Italy" -> "Rome"
    response = client.get(GEOCODING_URL, params={"name": name, "count": 1, "language": "en", "format": "json"})
    response.raise_for_status()
    matches = response.json().get("results") or []
    return matches[0] if matches else None


def _get(client: httpx.Client, url: str, place: dict, start: dt.date, end: dt.date, fields: str) -> dict:
    response = client.get(url, params={
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": fields,
        "timezone": "auto",
    })
    response.raise_for_status()
    return response.json().get("daily", {})
