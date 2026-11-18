"""
Budget tool (Step A3): exact math, so the AI doesn't have to add numbers in its head.
"""

from langchain_core.tools import tool


def compute_budget(costs: list[float], budget: float) -> dict:
    """Plain function (easy to test). The @tool below wraps it for the AI."""
    total = round(sum(float(c) for c in costs), 2)
    remaining = round(float(budget) - total, 2)
    return {
        "total": total,
        "budget": float(budget),
        "remaining": remaining,
        "within_budget": remaining >= 0,
        "message": (
            f"Total ${total:,.0f} is within the ${float(budget):,.0f} budget (${remaining:,.0f} left)."
            if remaining >= 0
            else f"Total ${total:,.0f} is ${-remaining:,.0f} OVER the ${float(budget):,.0f} budget. "
                "Replace some expensive activities with cheaper or free ones and check again."
        ),
    }


@tool
def calculate_budget(costs: list[float], budget: float) -> dict:
    """Add up the estimated costs of every activity in the plan and compare with the budget.

    Call this before giving your final plan. If the result says OVER budget, swap in
    cheaper or free activities and call it again until the plan is within budget.

    Args:
        costs: The estimated_cost of every activity in the whole trip, in US dollars.
        budget: The trip's total budget in US dollars.
    """
    return compute_budget(costs, budget)
