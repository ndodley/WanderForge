"""
Tests for travel guides / RAG (Step A8):  python manage.py test guides

They use a small fake embedding model (words -> numbers), so they are fast, free and need no
download. The database part is real: pgvector stores the vectors and sorts by cosine distance.
"""

import hashlib
import math
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from agents.graph.nodes import _describe_guide_search
from agents.planner.prompts import guide_matches, guides_line
from agents.tools import search_my_guides

from .models import EMBEDDING_DIMENSIONS, Guide
from .rag import guide_overview, save_guide, search_guides
from .rag.ingest import remove_repeated_lines, split_pages, title_from_file_name


class FakeEmbedder:
    """Each word switches on one of the 384 numbers, so texts sharing words are 'close in meaning'."""

    def _vector(self, text):
        vector = [0.0] * EMBEDDING_DIMENSIONS
        for word in text.lower().replace(",", " ").replace(".", " ").split():
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % EMBEDDING_DIMENSIONS] += 1.0
        length = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / length for v in vector]

    def embed_documents(self, texts):
        return [self._vector(t) for t in texts]

    def embed_query(self, text):
        return self._vector(text)


KYOTO_PAGES = [
    "Kyoto was the capital of Japan for over a thousand years and has many temples and shrines to visit.",
    "Kennin-ji is a quiet Zen temple in Gion. Arrive early in the morning before the tour groups.",
    "Nishiki Market is a narrow food street with pickles, tofu, sweets and grilled seafood stalls.",
]


@mock.patch("guides.rag.embeddings.get_embedder", return_value=FakeEmbedder())
class GuideRagTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", email="alice@test.dev", password="pass12345!")
        self.bob = User.objects.create_user(username="bob", email="bob@test.dev", password="pass12345!")

    def test_save_guide_keeps_page_numbers(self, _):
        guide = save_guide(self.alice, "Kyoto Guide", KYOTO_PAGES, destination="Kyoto")
        self.assertEqual((guide.page_count, guide.chunk_count), (3, 3))
        self.assertEqual([c.page for c in guide.chunks.all()], [1, 2, 3])
        self.assertEqual(len(guide.chunks.first().embedding), EMBEDDING_DIMENSIONS)

    def test_search_returns_the_closest_page_first(self, _):
        save_guide(self.alice, "Kyoto Guide", KYOTO_PAGES, destination="Kyoto")
        results = search_guides(self.alice.id, "quiet temple early morning", max_distance=2.0)
        self.assertEqual(results[0].page, 2)
        self.assertLessEqual(results[0].distance, results[-1].distance)

    def test_search_only_sees_the_users_own_guides(self, _):
        save_guide(self.alice, "Kyoto Guide", KYOTO_PAGES)
        self.assertEqual(search_guides(self.bob.id, "quiet temple", max_distance=2.0), [])

    def test_tool_uses_user_from_config_not_from_the_ai(self, _):
        save_guide(self.alice, "Kyoto Guide", KYOTO_PAGES)
        as_alice = search_my_guides.invoke({"query": "Nishiki Market is a narrow food street with stalls"}, config={"configurable": {"user_id": self.alice.id}})
        self.assertEqual(as_alice["results"][0]["page"], 3)
        self.assertEqual(as_alice["results"][0]["cite_as"], "(Kyoto Guide, p. 3)")  # ready-made citation (Phase 3)
        self.assertIn("cite_as", as_alice["how_to_use"])
        # Even if the AI tried to pass a config argument, the user id comes from our code (bob has no guides).
        as_bob = search_my_guides.invoke({"query": "food market", "config": {"configurable": {"user_id": self.alice.id}}},
                                         config={"configurable": {"user_id": self.bob.id}})
        self.assertEqual(as_bob["results"], [])
        self.assertEqual(search_my_guides.invoke({"query": "food"})["results"], [])  # no user at all

    def test_overview_and_prompt_line(self, _):
        save_guide(self.alice, "Kyoto Guide", KYOTO_PAGES, destination="Kyoto")
        overview = guide_overview(self.alice.id)
        self.assertEqual(overview, [{"title": "Kyoto Guide", "destination": "Kyoto", "pages": 3}])
        self.assertIn('"Kyoto Guide" (Kyoto, 3 pages)', guides_line({"destination": "Kyoto, Japan", "guides": overview}))
        self.assertIn("none", guides_line({"destination": "Kyoto, Japan", "guides": guide_overview(self.bob.id)}))
        # Phase 3: a Kyoto guide is not offered for other destinations
        self.assertIn("none for this destination", guides_line({"destination": "Italy", "guides": overview}))


@mock.patch("guides.rag.embeddings.get_embedder", return_value=FakeEmbedder())
class GuideApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", email="alice@test.dev", password="pass12345!")
        self.bob = User.objects.create_user(username="bob", email="bob@test.dev", password="pass12345!")
        self.client = APIClient()
        self.client.force_authenticate(self.alice)

    def test_upload_rejects_files_that_are_not_pdfs(self, _):
        fake = SimpleUploadedFile("guide.pdf", b"hello, not a pdf", content_type="application/pdf")
        response = self.client.post("/api/guides/", {"file": fake}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertIn("not a PDF", str(response.data))

    def test_list_search_and_delete_are_per_user(self, _):
        mine = save_guide(self.alice, "Kyoto Guide", KYOTO_PAGES)
        theirs = save_guide(self.bob, "Bob's Guide", KYOTO_PAGES)

        listed = self.client.get("/api/guides/").data
        self.assertEqual([g["id"] for g in listed], [mine.id])

        found = self.client.get("/api/guides/search/", {"q": "a quiet Zen temple in Gion early in the morning"}).data["results"]
        self.assertTrue(found and all(r["guide_id"] == mine.id for r in found))

        self.assertEqual(self.client.delete(f"/api/guides/{theirs.id}/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/guides/{mine.id}/").status_code, 204)
        self.assertFalse(Guide.objects.filter(pk=mine.id).exists())

    def test_source_link_and_license_are_returned(self, _):
        save_guide(self.alice, "Kyoto Wikivoyage", KYOTO_PAGES, destination="Kyoto",
                   source_url="https://en.wikivoyage.org/wiki/Kyoto", license="CC BY-SA 4.0")
        guide = self.client.get("/api/guides/").data[0]
        self.assertEqual((guide["source_url"], guide["license"]), ("https://en.wikivoyage.org/wiki/Kyoto", "CC BY-SA 4.0"))

    def test_upload_rejects_a_bad_source_link(self, _):
        pdf = SimpleUploadedFile("guide.pdf", b"%PDF-1.4 tiny", content_type="application/pdf")
        response = self.client.post("/api/guides/", {"file": pdf, "source_url": "not a link"}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertIn("source_url", response.data)

    def test_login_required(self, _):
        self.assertEqual(APIClient().get("/api/guides/").status_code, 401)


class HelperTests(TestCase):
    def test_guide_matches_destination(self):
        kyoto = {"title": "Kyoto Wikivoyage", "destination": "Kyoto", "pages": 23}
        self.assertTrue(guide_matches(kyoto, "Kyoto, Japan"))
        self.assertTrue(guide_matches({**kyoto, "destination": "Kyoto, Japan"}, "Kyoto"))
        self.assertFalse(guide_matches(kyoto, "Lisbon, Portugal"))
        self.assertTrue(guide_matches({**kyoto, "destination": ""}, "Rome"))  # unknown destination: may be relevant

    def test_title_from_file_name(self):
        self.assertEqual(title_from_file_name("C:\\Guides\\Kyoto_Wikivoyage.pdf"), "Kyoto Wikivoyage")

    def test_chunks_stay_on_their_page(self):
        chunks = split_pages(["First page. " * 120, "", "Third page text that is long enough to keep."])
        self.assertEqual({c.page for c in chunks}, {1, 3})
        self.assertTrue(all(len(c.text) <= 800 for c in chunks))

    def test_headers_and_footers_are_removed(self):
        pages = [["Kyoto - Travel guide", text, f"https://example.org/Kyoto {n}/4"]
                 for n, text in enumerate(["Temples", "Food", "Bikes", "Shopping"], start=1)]
        self.assertEqual(remove_repeated_lines(pages), [["Temples"], ["Food"], ["Bikes"], ["Shopping"]])

    def test_live_step_text(self):
        hits = [{"guide": "Kyoto Guide", "page": 5}, {"guide": "Kyoto Guide", "page": 12}, {"guide": "Kyoto Guide", "page": 5}]
        self.assertEqual(_describe_guide_search("quiet temples", hits),
                         'Searched your guides for "quiet temples": 3 passages (Kyoto Guide p. 5, 12)')
        self.assertIn("nothing relevant", _describe_guide_search("x", []))


class SlimBuildTests(TestCase):
    """Docker's slim build (WITH_GUIDES=false) has no PyTorch: guides must fail politely, not crash."""

    def test_missing_embedding_model_is_a_friendly_error(self):
        from .rag import GuideError, embeddings

        embeddings.get_embedder.cache_clear()
        try:
            with mock.patch.dict("sys.modules", {"langchain_huggingface": None}):  # as if not installed
                with self.assertRaisesMessage(GuideError, "aren't available in this installation"):
                    embeddings.get_embedder()
        finally:
            embeddings.get_embedder.cache_clear()
