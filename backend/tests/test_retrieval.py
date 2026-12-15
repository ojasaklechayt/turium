import json
import unittest
from contextlib import nullcontext
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.item.routes import router
from app.db.database import get_session
from app.db.source_chunk.repository import ChunkMatch
from app.usecase.query import query_sources


class IngestionTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.session = object()
        app.dependency_overrides[get_session] = lambda: self.session
        self.client = TestClient(app)

    def test_standalone_url_in_note_form_indexes_fetched_text(self):
        url = "https://example.org/reference"
        page_text = "The reference contains the relevant evidence."
        source = SimpleNamespace(id=1, source_type="url", content=url, created_at=datetime.now(timezone.utc))
        with patch("app.usecase.item.save_url", return_value=(source, page_text)) as save:
            with patch("app.usecase.item.index_item", return_value=1) as index:
                response = self.client.post("/ingest", data={"source_type": "note", "content": url})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["source_type"], "url")
        save.assert_called_once_with(self.session, url)
        index.assert_called_once_with(self.session, source, page_text=page_text)

    def test_note_with_url_and_prose_stays_a_note(self):
        content = "https://example.org/reference is worth reading."
        source = SimpleNamespace(id=1, source_type="note", content=content, created_at=datetime.now(timezone.utc))
        with patch("app.usecase.item.save_text", return_value=source) as save:
            with patch("app.usecase.item.index_item", return_value=1):
                response = self.client.post("/ingest", data={"source_type": "note", "content": content})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["source_type"], "note")
        save.assert_called_once_with(self.session, "note", content)


class RetrievalTests(unittest.TestCase):
    def test_ranked_snippets_reach_generation_and_diagnostics_omit_content_by_default(self):
        session = Mock()
        session.in_transaction.return_value = False
        session.begin.side_effect = nullcontext
        matches = [
            ChunkMatch(8, 3, "url", "https://example.org/reference", "First excerpt", 0.8),
            ChunkMatch(7, 5, "note", None, "Second excerpt", 0.6),
        ]
        with (
            patch("app.usecase.query.has_chunks", return_value=True),
            patch("app.usecase.query.embed_query", return_value=[1.0]),
            patch("app.usecase.query.search_chunks", return_value=matches),
            patch("integrations.rag.retrieval.send_message", return_value="Answer [1].") as send,
            patch.dict("os.environ", {"RAG_DEBUG_CONTENT": "0"}),
            self.assertLogs("uvicorn.error.rag", level="DEBUG") as logs,
        ):
            answer, sources = query_sources(session, "Private question")
        self.assertEqual((answer, sources), ("Answer [1].", matches))
        payload = json.loads(send.call_args.args[0].split("\n", 1)[1])
        self.assertEqual(payload["excerpts"], [
            {"number": 1, "text": "First excerpt"},
            {"number": 2, "text": "Second excerpt"},
        ])
        event = json.loads(logs.records[0].getMessage())
        self.assertEqual([match["chunk_id"] for match in event["matches"]], [8, 7])
        self.assertNotIn("question", event)
        self.assertNotIn("preview", event["matches"][0])
        self.assertNotIn("source_url", event["matches"][0])
