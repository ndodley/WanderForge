"""
python manage.py ingest_guide "C:\\Users\\you\\Documents\\TravelGuides\\Kyoto_Wikivoyage.pdf" --user demo@wanderforge.dev --destination Kyoto
    --source-url https://en.wikivoyage.org/wiki/Kyoto --license "CC BY-SA 4.0"

Adds a travel guide PDF for a user from the terminal (Step A8): reads it, splits it into chunks,
embeds them and saves them. The first run downloads the embedding model (about 130 MB).
"""

import time
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from guides.rag import GuideError, ingest_pdf, title_from_file_name


class Command(BaseCommand):
    help = "Add a travel guide PDF for a user (split, embed and save it)"

    def add_arguments(self, parser):
        parser.add_argument("pdf", help="path to the PDF file")
        parser.add_argument("--user", required=True, metavar="EMAIL", help="owner of the guide")
        parser.add_argument("--title", default="", help='default: the file name, e.g. "Kyoto Wikivoyage"')
        parser.add_argument("--destination", default="", help='e.g. "Kyoto"')
        parser.add_argument("--source-url", default="", help="where the guide came from (shown under Sources)")
        parser.add_argument("--license", default="", help='e.g. "CC BY-SA 4.0"')

    def handle(self, *args, **opts):
        path = Path(opts["pdf"])
        if not path.is_file():
            raise CommandError(f"File not found: {path}")
        user = get_user_model().objects.filter(email=opts["user"].lower()).first()
        if not user:
            raise CommandError(f"No user with email {opts['user']}")

        start = time.perf_counter()
        try:
            guide = ingest_pdf(user, path, title=opts["title"] or title_from_file_name(path.name),
                               destination=opts["destination"], file_name=path.name,
                               source_url=opts["source_url"], license=opts["license"])
        except GuideError as exc:
            raise CommandError(str(exc)) from exc
        seconds = time.perf_counter() - start

        self.stdout.write(self.style.SUCCESS(
            f"Saved guide #{guide.id} \"{guide.title}\" for {user.email}: "
            f"{guide.page_count} pages -> {guide.chunk_count} chunks · {seconds:.1f} s"))
        first = guide.chunks.first()
        if first:
            self.stdout.write(f"First chunk (p. {first.page}): {first.text[:160]}...")
