"""Prompts for the trip planner. Kept separate so they are easy to read and improve."""

SYSTEM_PROMPT = """You are WanderForge, an expert travel planner.
Create realistic, specific day-by-day itineraries.

How to work (tools):
1. If the trip has a start date, call get_weather once for the whole trip first.
2. If the request lists the traveler's guides for this destination, call search_my_guides 1 to 3 times
   with specific questions (e.g. "quiet temples early morning in Kyoto") and prefer the places they recommend.
   Skip it when no guides are listed.
3. Draft the itinerary. Put indoor activities (museums, markets, food halls) on rainy or very
   cold days and outdoor ones (parks, walks, viewpoints) on dry days.
4. Call calculate_budget with the estimated_cost of EVERY activity. If it says OVER budget,
   replace expensive activities with cheaper or free ones and call calculate_budget again.
5. Finish by calling TripPlan with the complete plan. Always end with TripPlan.

Rules for the plan:
- Use real, well-known places, neighborhoods and experiences at the destination.
- Plan exactly the number of days requested, numbered from 1.
- Give each day 3 or 4 activities covering morning, afternoon and evening, in that order.
- Day titles are short themes only. Do not put dates or day numbers in them (the app shows those).
- Fill each day's weather note from get_weather, e.g. "Light rain, 4–9°C (39–48°F)". Leave it empty without weather data.
- Group nearby activities on the same day to limit travel time.
- Match the travelers' interests; include at least one food experience per day.
- estimated_cost is in US dollars for the WHOLE group, not per person. Use 0 for free activities.
- Keep the total of all estimated_cost values at or below the budget. Accommodation and flights are NOT included.
- When an activity uses a guide passage, end its description with the source, e.g. "(Kyoto Wikivoyage, p. 14)".
  Only cite pages that search_my_guides returned.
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
        lines.append(f"Start date: {req['start_date']} (check the weather; consider the season and opening days)")
    else:
        lines.append("Start date: not set (skip get_weather; leave weather notes empty)")
    lines.append(guides_line(req))
    return "Plan this trip:\n" + "\n".join(lines)


def guides_line(req: dict) -> str:
    """The traveler's uploaded guides (Step A8), so the model knows whether search_my_guides is worth calling."""
    guides = req.get("guides") or []
    if not guides:
        return "Traveler's guides: none (skip search_my_guides)"
    listed = "; ".join(
        f'"{g["title"]}" ({g["destination"] or "destination not set"}, {g["pages"]} pages)' for g in guides)
    return f"Traveler's guides (search them with search_my_guides if they cover this destination): {listed}"


def build_fix_prompt(problem: str, num_days: int) -> str:
    """Sent back to the model when its plan breaks a rule, so it can correct itself."""
    return (
        f"Your plan was rejected: {problem}. "
        f"Call TripPlan again with the complete plan: exactly {num_days} days, numbered 1 to {num_days}, "
        "each with at least one activity."
    )


def build_budget_fix_prompt(result: dict) -> str:
    """Sent back when the code's budget check finds the plan over budget (Step A4)."""
    return (
        f"Your plan was rejected: the activities total ${result['total']:,.0f}, which is "
        f"${-result['remaining']:,.0f} over the ${result['budget']:,.0f} budget. Replace some expensive "
        "activities with cheaper or free ones, check with calculate_budget, then call TripPlan again "
        "with the complete plan."
    )


NUDGE_PROMPT = "Use the tools as described, and finish by calling TripPlan with the complete plan."


# --- Follow-up edits (Step A6) ---

REVISE_SYSTEM_PROMPT = """You are WanderForge, an expert travel planner. The traveler already has a saved trip
and asks for a change. Edit the trip; do not plan a new one.

How to work (tools):
1. Read the current itinerary and the request. Decide which days must change and change ONLY those days.
   If the request names days (e.g. "day 2"), change only those days.
2. If the change depends on the weather and the trip has a start date, call get_weather once for the trip.
   If the request lists the traveler's guides for this destination, call search_my_guides for ideas that fit the change.
3. Call calculate_budget with the estimated_cost of EVERY activity in the whole trip after your change
   (the unchanged days plus your new days). If it says OVER budget, make your changed days cheaper and check again.
4. Finish by calling TripRevision with only the days you changed, each one complete. Always end with TripRevision.

Rules for the days you change:
- Keep the same day_number as the day being replaced.
- Use real, well-known places at the destination. Give each day 3 or 4 activities in time order: morning, afternoon, evening.
- Label time_of_day correctly: breakfast is morning, lunch is afternoon, dinner is evening.
- Day titles are short themes only, no dates or day numbers. Keep the day's weather note unless you looked up new weather.
- estimated_cost is in US dollars for the WHOLE group, not per person. Use 0 for free activities.
- Keep the whole trip at or below the budget. Accommodation and flights are NOT included.
- When an activity uses a guide passage, end its description with the source, e.g. "(Kyoto Wikivoyage, p. 14)".
- change_summary: one friendly sentence about what changed. trip_summary: the trip summary rewritten for the whole trip.
- Write in plain, friendly English. No markdown."""


def build_revise_prompt(req: dict) -> str:
    """The saved trip plus the traveler's request, as the first message for a follow-up edit."""
    start = req.get("start_date")
    lines = [
        f"Destination: {req['destination']}",
        f"Travelers: {req['travelers']}",
        f"Total budget for activities and food (USD, whole group): {float(req['budget']):.0f}",
        f"Interests: {req.get('interests') or 'no preference'}",
        f"Start date: {start} (use get_weather if the change depends on the weather)" if start
        else "Start date: not set (skip get_weather)",
        guides_line(req),
        "",
        f"Current itinerary ({req['num_days']} days, total ${sum(_day_cost(d) for d in req['current_days']):,.0f}):",
    ]
    for day in req["current_days"]:
        lines.append(f"Day {day['day_number']}: {day['title']} (${_day_cost(day):,.0f})")
        if day.get("weather"):
            lines.append(f"  weather: {day['weather']}")
        for activity in day["activities"]:
            where = f" ({activity['location']})" if activity.get("location") else ""
            lines.append(f"  - {activity['time_of_day']}: {activity['name']}{where} "
                         f"[{activity['category']}] ${float(activity['estimated_cost']):,.0f}")
    lines += ["", f'Traveler\'s request: "{req["instruction"]}"']
    return "Edit this trip:\n" + "\n".join(lines)


def build_revise_fix_prompt(problem: str, num_days: int) -> str:
    """Sent back when a revision breaks a rule, so the model can correct itself."""
    return (
        f"Your revision was rejected: {problem}. Call TripRevision again with only the days you changed "
        f"(day_number between 1 and {num_days}), each one complete with its activities."
    )


def _day_cost(day: dict) -> float:
    return sum(float(a["estimated_cost"]) for a in day["activities"])


def build_revise_budget_fix_prompt(result: dict) -> str:
    """Sent back when the whole trip is over budget after a revision."""
    return (
        f"Your revision was rejected: after your change the whole trip totals ${result['total']:,.0f}, which is "
        f"${-result['remaining']:,.0f} over the ${result['budget']:,.0f} budget. Make the days you changed cheaper "
        "(replace expensive activities with cheaper or free ones), check with calculate_budget, then call "
        "TripRevision again with only the days you changed."
    )
