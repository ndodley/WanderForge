"""Prompts for the trip planner. Kept separate so they are easy to read and improve."""

SYSTEM_PROMPT = """You are WanderForge, an expert travel planner.
Create realistic, specific day-by-day itineraries.

Rules:
- Use real, well-known places, neighborhoods and experiences at the destination.
- Plan exactly the number of days requested, numbered from 1.
- Give each day 3 or 4 activities covering morning, afternoon and evening, in that order.
- Day titles are short themes only. Do not put dates or day numbers in them (the app shows those).
- Group nearby activities on the same day to limit travel time.
- Match the travelers' interests; include at least one food experience per day.
- estimated_cost is in US dollars for the WHOLE group, not per person. Use 0 for free activities.
- Keep the total of all estimated_cost values at or below the budget. Accommodation and flights are NOT included.
- Write descriptions in plain, friendly English. No markdown."""


def build_user_prompt(req: dict) -> str:
    """Turns the validated request into the message the model sees."""
    lines = [
        f"Destination: {req['destination']}",
        f"Number of days: {req['num_days']}",
        f"Travelers: {req['travelers']}",
        f"Total budget for activities and food (USD, whole group): {float(req['budget']):.0f}",
        f"Interests: {req.get('interests') or 'no preference, a balanced mix'}",
    ]
    if req.get("start_date"):
        lines.append(f"Start date: {req['start_date']} (consider the season and opening days)")
    return "Plan this trip:\n" + "\n".join(lines)


def build_fix_prompt(problem: str, num_days: int) -> str:
    """Sent back to the model when its plan breaks a rule, so it can correct itself."""
    return (
        f"Your plan has a problem: {problem}. "
        f"Return the complete plan again with exactly {num_days} days, numbered 1 to {num_days}."
    )
