"""
python manage.py show_graph

Prints the planner graph (Step A4) as a Mermaid diagram. Paste it into the README inside a
```mermaid block, or into https://mermaid.live, to see it drawn. No API key or LLM call needed.
"""

from django.core.management.base import BaseCommand

from agents.graph import build_planner_graph


class Command(BaseCommand):
    help = "Print the planner graph as a Mermaid diagram"

    def handle(self, *args, **opts):
        self.stdout.write(build_planner_graph().get_graph().draw_mermaid())
