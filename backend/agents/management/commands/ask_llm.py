"""
python manage.py ask_llm "Give me 3 things to do in Tokyo" --provider both

Sends one question to OpenAI, Gemini or both through LangChain and prints the
answer, the tokens used and how long it took. Your first LLM calls.
"""

import time

from django.core.management.base import BaseCommand, CommandError
from langchain_core.messages import HumanMessage, SystemMessage

from agents.llm import PROVIDERS, describe_error, get_llm, model_name

SYSTEM_PROMPT = "You are WanderForge, a friendly travel planner. Answer briefly and practically."


class Command(BaseCommand):
    help = "Ask OpenAI and/or Gemini a question (tests your API keys and models)"

    def add_arguments(self, parser):
        parser.add_argument("question", help='e.g. "Give me 3 things to do in Tokyo"')
        parser.add_argument("--provider", choices=[*PROVIDERS, "both"], default="both")
        parser.add_argument("--raw", action="store_true", help="also show the raw content blocks (debugging)")

    def handle(self, *args, **options):
        providers = PROVIDERS if options["provider"] == "both" else (options["provider"],)
        messages = [SystemMessage(SYSTEM_PROMPT), HumanMessage(options["question"])]

        failures = 0
        for provider in providers:
            self.stdout.write(self.style.MIGRATE_HEADING(f"\n[{provider} · {model_name(provider) or 'no model set'}]"))
            try:
                llm = get_llm(provider)
                start = time.perf_counter()
                reply = llm.invoke(messages)  # one request to the provider's API
                seconds = time.perf_counter() - start
            except Exception as exc:
                failures += 1
                self.stdout.write(self.style.ERROR(f"Failed ({describe_error(exc)}): {str(exc)[:300]}"))
                continue

            if options["raw"]:
                self.show_raw(reply)
            self.stdout.write(reply.text)  # .text joins all text parts into one string
            usage = reply.usage_metadata or {}
            self.stdout.write(
                self.style.SUCCESS(
                    f"({usage.get('input_tokens', '?')} in + {usage.get('output_tokens', '?')} out tokens · {seconds:.1f} s)"
                )
            )

        if failures == len(providers):
            raise CommandError("No provider answered. See the error above: 503/429 = busy, try again later; "
                               "401/404 = check the key or model name in backend/.env.")

    def show_raw(self, reply):
        """Print each content block the provider returned: its type, keys and the start of its text."""
        content = reply.content
        if isinstance(content, str):
            self.stdout.write(self.style.WARNING(f"raw: 1 string, {len(content)} chars"))
            return
        self.stdout.write(self.style.WARNING(f"raw: {len(content)} block(s)"))
        for i, block in enumerate(content):
            if isinstance(block, str):
                self.stdout.write(f"  [{i}] str: {block[:60]!r}")
            else:
                text = str(block.get("text", ""))[:60]
                self.stdout.write(f"  [{i}] type={block.get('type')} keys={sorted(block)} text={text!r}")
        self.stdout.write(self.style.WARNING(f"raw: response_metadata keys={sorted(reply.response_metadata)}"))
