"""
Weather tool (Step A3): the AI-facing wrapper around the Open-Meteo client.

The docstring below is what the AI reads to decide when and how to call this tool.
The actual HTTP work lives in agents/integrations/open_meteo.py.
"""

from langchain_core.tools import tool

from agents.integrations import open_meteo


@tool
def get_weather(city: str, start_date: str, days: int) -> dict:
    """Get the daily weather for a trip: conditions, high/low temperature and rain.

    Call this once, before planning, when the trip has a start date.
    Use it to put indoor activities (museums, markets, food) on rainy or very cold days
    and outdoor ones (parks, walks, viewpoints) on dry days.

    Args:
        city: The destination, e.g. "Paris" or "Kyoto, Japan".
        start_date: First day of the trip, YYYY-MM-DD.
        days: Number of trip days (1-14).
    """
    return open_meteo.fetch_weather(city, start_date, days)
