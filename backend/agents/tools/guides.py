"""
Guide search tool (Step A8): lets the AI search the travel guides the traveler uploaded (RAG).

The AI only chooses the question. WHOSE guides are searched comes from our code through the
run's config (user_id), never from the AI, so it can't read another user's guides.
The search itself lives in guides/rag/search.py.

Phase 3: every result carries a ready-made citation ("cite_as") and the reply says how to use it,
because evals showed a small model received guide passages but never cited them.
"""

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from guides.rag import search_guides

HOW_TO_USE = ("Use the places and tips from these passages in the plan. When an activity uses one, end that "
              "activity's description with its cite_as, e.g. \"... rent bikes near the station (Kyoto Wikivoyage, p. 11)\".")


@tool
def search_my_guides(query: str, config: RunnableConfig) -> dict:
    """Search the travel guides (PDFs) the traveler uploaded, by meaning, for tips about the destination.

    Call this when the trip request lists the traveler's guides for this destination, before drafting
    the plan. Ask specific questions that include the city, e.g. "quiet temples early morning in Kyoto"
    or "cheap local food near Gion". Call it 1 to 3 times with different questions.
    Each result has the guide's title, the page number and the passage text. Prefer places the guides
    recommend, and cite the source at the end of the activity description, e.g. "(Kyoto Wikivoyage, p. 14)".

    Args:
        query: What to look for, in plain words, including the city.
    """
    user_id = (config.get("configurable") or {}).get("user_id")
    if not user_id:
        return {"results": [], "message": "No traveler guides are available. Plan from your own knowledge."}
    passages = search_guides(user_id, query)
    if not passages:
        return {"results": [], "message": "Nothing relevant in the traveler's guides. Plan from your own knowledge."}
    return {
        "how_to_use": HOW_TO_USE,
        "results": [
            {"guide": p.guide_title, "page": p.page, "cite_as": f"({p.guide_title}, p. {p.page})",
             "text": p.text, "relevance": round(1 - p.distance, 2)}
            for p in passages
        ],
    }
