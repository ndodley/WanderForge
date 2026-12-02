"""
Sources (Step A8b): which of the owner's travel guides a trip's plan cites.

The planner ends an activity description with a citation such as "(Kyoto Wikivoyage, p. 11)".
This reads those citations and matches them to the owner's guides, so the trip page can credit them:

    [{"title": "Kyoto Wikivoyage", "pages": [10, 11],
      "source_url": "https://en.wikivoyage.org/wiki/Kyoto", "license": "CC BY-SA 4.0"}]

Only titles of the owner's real guides count, so other text in parentheses is ignored.
"""

import re

from guides.models import Guide

CITATION = re.compile(r"\(([^()]{2,200}?),\s*p\.\s*(\d+)\)")


def trip_sources(trip) -> list[dict]:
    cited: dict[str, set[int]] = {}  # title -> pages, in order of first citation
    for day in trip.days.all():
        texts = [day.notes] + [activity.description for activity in day.activities.all()]
        for text in texts:
            for title, page in CITATION.findall(text or ""):
                cited.setdefault(title.strip(), set()).add(int(page))
    if not cited:
        return []

    guides = {g.title: g for g in Guide.objects.filter(owner_id=trip.owner_id, title__in=list(cited))}
    return [
        {"title": title, "pages": sorted(pages), "source_url": guides[title].source_url,
         "license": guides[title].license}
        for title, pages in cited.items()
        if title in guides
    ]
