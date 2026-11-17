"""
python manage.py list_models

Shows the text models your API keys can use, so you can pick OPENAI_MODEL and
GEMINI_MODEL for backend/.env. Listing models is free (no tokens are used).
"""

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "List the chat models available to your OpenAI and Gemini API keys"

    def handle(self, *args, **options):
        self.list_openai()
        self.stdout.write("")
        self.list_gemini()

    def list_openai(self):
        self.stdout.write(self.style.MIGRATE_HEADING("OpenAI models"))
        if not settings.OPENAI_API_KEY:
            self.stdout.write(self.style.ERROR("  OPENAI_API_KEY is not set in backend/.env"))
            return
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=30)
            ids = sorted(model.id for model in client.models.list())
        except Exception as exc:  # show the real reason: bad key, no billing, network...
            self.stdout.write(self.style.ERROR(f"  Could not list models: {exc}"))
            return

        # Keep text/chat models; skip audio, image, embedding and moderation models.
        skip = ("audio", "realtime", "tts", "transcribe", "image", "dall-e", "whisper", "embedding",
                "moderation", "search", "davinci", "babbage")
        chat = [i for i in ids if i.startswith(("gpt-", "o")) and not any(s in i for s in skip)]
        for model_id in chat:
            self.stdout.write(f"  {model_id}")
        self.stdout.write(self.style.SUCCESS(f"  Key works. {len(chat)} chat models available."))
        current = settings.OPENAI_MODEL or "(not set)"
        self.stdout.write(f"  OPENAI_MODEL in .env: {current}")

    def list_gemini(self):
        self.stdout.write(self.style.MIGRATE_HEADING("Gemini models"))
        if not settings.GEMINI_API_KEY:
            self.stdout.write(self.style.ERROR("  GEMINI_API_KEY is not set in backend/.env"))
            return
        try:
            from google import genai

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            models = list(client.models.list())
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"  Could not list models: {exc}"))
            return

        chat = sorted(
            m.name.removeprefix("models/")
            for m in models
            if "generateContent" in (m.supported_actions or [])
            and not any(s in m.name for s in ("embedding", "image", "tts", "audio", "aqa"))
        )
        for model_id in chat:
            self.stdout.write(f"  {model_id}")
        self.stdout.write(self.style.SUCCESS(f"  Key works. {len(chat)} chat models available."))
        current = settings.GEMINI_MODEL or "(not set)"
        self.stdout.write(f"  GEMINI_MODEL in .env: {current}")
