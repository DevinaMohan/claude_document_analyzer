from unittest.mock import MagicMock, patch

import pytest

from app.core.chunker import Chunk
from app.core.qa_engine import QAEngine, AnswerResponse


def _make_chunk(source: str, text: str, doc_id: str = "doc1") -> Chunk:
    return Chunk(
        chunk_id="test-id",
        doc_id=doc_id,
        text=text,
        source=source,
        chunk_index=0,
        token_count=10,
    )


def _make_engine(chunks_returned=None, claude_reply="Test answer."):
    """Build a QAEngine with fully mocked dependencies."""
    embedder = MagicMock()
    embedder.embed_query.return_value = [0.1] * 384

    vector_store = MagicMock()
    vector_store.query.return_value = chunks_returned if chunks_returned is not None else []

    with patch("app.core.qa_engine.anthropic.Anthropic") as MockAnthropic:
        mock_client = MagicMock()
        MockAnthropic.return_value = mock_client

        mock_message = MagicMock()
        mock_message.content = [MagicMock(text=claude_reply)]
        mock_client.messages.create.return_value = mock_message

        engine = QAEngine(
            embedder=embedder,
            vector_store=vector_store,
            api_key="test-key",
            top_k=6,
        )
        engine._client = mock_client  # ensure mock is used

    return engine, embedder, vector_store, mock_client


class TestQAEngine:
    def test_returns_answer_response(self):
        chunks = [_make_chunk("Page 1", "Some relevant content.")]
        engine, _, _, _ = _make_engine(chunks_returned=chunks, claude_reply="The answer is 42.")
        result = engine.answer("What is the answer?", doc_ids=["doc1"])
        assert isinstance(result, AnswerResponse)
        assert result.answer == "The answer is 42."

    def test_sources_extracted_from_chunks(self):
        chunks = [
            _make_chunk("Page 1", "Content from page 1."),
            _make_chunk("Page 3", "Content from page 3."),
        ]
        engine, _, _, _ = _make_engine(chunks_returned=chunks)
        result = engine.answer("Any question?", doc_ids=["doc1"])
        assert "Page 1" in result.sources
        assert "Page 3" in result.sources

    def test_duplicate_sources_deduplicated(self):
        chunks = [
            _make_chunk("Page 1", "First chunk from page 1."),
            _make_chunk("Page 1", "Second chunk from page 1."),
        ]
        engine, _, _, _ = _make_engine(chunks_returned=chunks)
        result = engine.answer("Question?", doc_ids=["doc1"])
        assert result.sources.count("Page 1") == 1

    def test_empty_vector_store_returns_not_found(self):
        engine, _, _, _ = _make_engine(chunks_returned=[])
        result = engine.answer("What is X?", doc_ids=["doc1"])
        assert "could not find" in result.answer.lower()
        assert result.sources == []

    def test_embedder_called_with_question(self):
        chunks = [_make_chunk("Page 1", "Some content.")]
        engine, embedder, _, _ = _make_engine(chunks_returned=chunks)
        engine.answer("My specific question?", doc_ids=["doc1"])
        embedder.embed_query.assert_called_once_with("My specific question?")

    def test_vector_store_queried_with_correct_doc_ids(self):
        chunks = [_make_chunk("Page 1", "Content.")]
        engine, _, vector_store, _ = _make_engine(chunks_returned=chunks)
        engine.answer("Question?", doc_ids=["doc-a", "doc-b"])
        call_kwargs = vector_store.query.call_args
        assert "doc-a" in call_kwargs[1]["doc_ids"] or "doc-a" in call_kwargs[0][1]

    def test_context_included_in_claude_prompt(self):
        chunks = [_make_chunk("Page 2", "Important fact: the sky is blue.")]
        engine, _, _, mock_client = _make_engine(chunks_returned=chunks)
        engine.answer("What color is the sky?", doc_ids=["doc1"])
        call_args = mock_client.messages.create.call_args
        system_prompt = call_args[1]["system"]
        assert "Important fact: the sky is blue." in system_prompt
        assert "Page 2" in system_prompt

    def test_claude_called_with_correct_model(self):
        chunks = [_make_chunk("Page 1", "Content.")]
        engine, _, _, mock_client = _make_engine(chunks_returned=chunks)
        engine.answer("Question?", doc_ids=["doc1"])
        call_kwargs = mock_client.messages.create.call_args[1]
        assert call_kwargs["model"] == "claude-sonnet-4-6"

    def test_question_passed_as_user_message(self):
        chunks = [_make_chunk("Page 1", "Content.")]
        engine, _, _, mock_client = _make_engine(chunks_returned=chunks)
        engine.answer("Is this working?", doc_ids=["doc1"])
        call_kwargs = mock_client.messages.create.call_args[1]
        messages = call_kwargs["messages"]
        assert messages[0]["role"] == "user"
        assert "Is this working?" in messages[0]["content"]

    def test_empty_doc_ids_still_queries(self):
        chunks = [_make_chunk("Page 1", "Content.")]
        engine, _, vector_store, _ = _make_engine(chunks_returned=chunks)
        engine.answer("Question?", doc_ids=[])
        vector_store.query.assert_called_once()
