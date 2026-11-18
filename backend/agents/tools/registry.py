"""The tools the AI planner is allowed to call. Add new tools here."""

from .budget import calculate_budget
from .weather import get_weather

TOOLS = [get_weather, calculate_budget]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}
