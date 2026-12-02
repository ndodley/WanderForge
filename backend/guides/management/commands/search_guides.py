"""
python manage.py search_guides "quiet temples early morning" --user demo@wanderforge.dev

Searches a user's guides by meaning, without the AI (Step A8). Shows the distance of each result:
0 = same meaning, higher = less related. Free: the embedding model runs on this computer.
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from guides.rag import search_guides


class Command(BaseCommand):
    help = "Search a user's travel guides by meaning"

    def add_arguments(self, parser):
        parser.add_argument("query")
        parser.add_argument("--user", required=True, metavar="EMAIL")
        parser.add_argument("--k", type=int, default=4, help="number of results (1-10)")
        parser.add_argument("--all", action="store_true", help="also show results beyond the distance cut-off")

    def handle(self, *args, **opts):
        user = get_user_model().objects.filter(email=opts["user"].lower()).first()
        if not user:
            raise CommandError(f"No user with email {opts['user']}")

        extra = {"max_distance": 2.0} if opts["all"] else {}
        passages = search_guides(user.id, opts["query"], k=opts["k"], **extra)
        if not passages:
            self.stdout.write(self.style.WARNING("Nothing relevant found (or this user has no guides)."))
            return
        for i, p in enumerate(passages, start=1):
            self.stdout.write(self.style.MIGRATE_LABEL(f"\n{i}. {p.guide_title}, p. {p.page}  (distance {p.distance:.3f})"))
            self.stdout.write(p.text[:400] + ("..." if len(p.text) > 400 else ""))
