"""The tools the AI planner is allowed to call. Add new tools here."""

from .budget import calculate_budget
from .guides import search_my_guides
from .weather import get_weather

TOOLS = [get_weather, calculate_budget, search_my_guides]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}
