import pytest
import tiktoken

from app.core.chunker import Chunker
from app.core.parsers.base import PageSection

_ENC = tiktoken.get_encoding("cl100k_base")


def _make_section(text: str, label: str = "Page 1") -> PageSection:
    return PageSection(text=text, page_or_sheet=label, section_index=0)


def _token_count(text: str) -> int:
    return len(_ENC.encode(text))


class TestChunker:
    def test_short_text_produces_one_chunk(self):
        chunker = Chunker(chunk_size=512, overlap=64)
        sections = [_make_section("Hello world. This is a short document.")]
        chunks = chunker.chunk(sections, doc_id="doc1")
        assert len(chunks) == 1
        assert chunks[0].doc_id == "doc1"
        assert chunks[0].chunk_index == 0

    def test_chunk_respects_max_token_size(self):
        chunker = Chunker(chunk_size=100, overlap=10)
        # Build text that is clearly > 100 tokens
        long_text = " ".join(["word"] * 300)
        sections = [_make_section(long_text)]
        chunks = chunker.chunk(sections, doc_id="doc1")
        for chunk in chunks:
            assert chunk.token_count <= 100

    def test_multiple_sections_produce_separate_chunks(self):
        chunker = Chunker(chunk_size=512, overlap=64)
        sections = [
            _make_section("First section content.", "Page 1"),
            _make_section("Second section content.", "Page 2"),
        ]
        chunks = chunker.chunk(sections, doc_id="doc2")
        assert len(chunks) == 2
        sources = [c.source for c in chunks]
        assert "Page 1" in sources
        assert "Page 2" in sources

    def test_overlap_produces_extra_chunks(self):
        chunker = Chunker(chunk_size=10, overlap=3)
        # 30 tokens should produce multiple overlapping chunks
        text = " ".join(["token"] * 30)
        sections = [_make_section(text)]
        chunks = chunker.chunk(sections, doc_id="doc3")
        assert len(chunks) > 1

    def test_chunk_ids_are_unique(self):
        chunker = Chunker(chunk_size=50, overlap=5)
        text = " ".join(["word"] * 200)
        sections = [_make_section(text)]
        chunks = chunker.chunk(sections, doc_id="doc4")
        ids = [c.chunk_id for c in chunks]
        assert len(ids) == len(set(ids))

    def test_chunk_index_increments(self):
        chunker = Chunker(chunk_size=50, overlap=5)
        text = " ".join(["word"] * 200)
        sections = [_make_section(text)]
        chunks = chunker.chunk(sections, doc_id="doc5")
        for i, chunk in enumerate(chunks):
            assert chunk.chunk_index == i

    def test_empty_sections_list(self):
        chunker = Chunker()
        chunks = chunker.chunk([], doc_id="doc6")
        assert chunks == []

    def test_doc_id_propagated(self):
        chunker = Chunker()
        sections = [_make_section("Some text here.")]
        chunks = chunker.chunk(sections, doc_id="my-special-id")
        assert all(c.doc_id == "my-special-id" for c in chunks)
