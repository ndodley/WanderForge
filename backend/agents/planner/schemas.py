"""
The exact shape the LLM must return (structured output).

These Pydantic models mirror the trips app (Trip -> Day -> Activity). LangChain turns
them into a JSON schema, sends it to the model, and parses the reply back into
these classes, so the planner gets validated data instead of free-form text.

Since Step A3, TripPlan is also offered to the model as its "final answer" tool:
the model researches with get_weather / calculate_budget, then calls TripPlan.

Field descriptions are part of the prompt: the model reads them.
"""

from typing import Literal

from pydantic import BaseModel, Field

TimeOfDay = Literal["morning", "afternoon", "evening"]
Category = Literal["sightseeing", "food", "culture", "shopping", "nature", "nightlife", "other"]


class ActivityPlan(BaseModel):
    time_of_day: TimeOfDay = Field(description="When the activity happens.")
    name: str = Field(description="A specific, real place or experience, e.g. 'Colosseum and Roman Forum tour'.")
    description: str = Field(description="One or two sentences: what to do there and one practical tip.")
    location: str = Field(description="Neighborhood or area, e.g. 'Trastevere'. Empty string if not applicable.")
    category: Category = Field(description="The best-fitting category.")
    estimated_cost: float = Field(
        ge=0,
        description="Estimated total cost in US dollars for the WHOLE group (all travelers). 0 if free.",
    )


class DayPlan(BaseModel):
    day_number: int = Field(ge=1, description="1 for the first day, 2 for the second, and so on.")
    title: str = Field(
        description="Short theme for the day, e.g. 'Ancient Rome and Trastevere'. No dates or day numbers."
    )
    notes: str = Field(description="One practical tip for the day (transport, booking, timing). Can be empty.")
    weather: str = Field(
        description="Short weather note for this day from get_weather, e.g. 'Light rain, 4–9°C (39–48°F)'. "
        "Empty string if no weather data."
    )
    activities: list[ActivityPlan] = Field(description="3 or 4 activities in time order: morning, afternoon, evening.")


class TripPlan(BaseModel):
    title: str = Field(description="Catchy trip title, e.g. 'Rome: History and Pasta in 2 Days'.")
    summary: str = Field(description="Two or three sentences describing the trip and how it fits the interests and budget.")
    days: list[DayPlan] = Field(description="Exactly one entry per day of the trip.")


class TripRevision(BaseModel):
    """Final answer for a follow-up edit (Step A6): only the days that changed."""

    changed_days: list[DayPlan] = Field(
        description="Only the days you rewrote, each one complete with all its activities. Use the same "
        "day_number as the day it replaces. Do not include days that stay the same."
    )
    change_summary: str = Field(
        description="One friendly sentence for the traveler about what changed, "
        "e.g. 'Day 2 now uses free walks and a market lunch, saving $85.'"
    )
    trip_summary: str = Field(
        description="The trip's two or three sentence summary, rewritten so it matches the whole trip after the change."
    )
