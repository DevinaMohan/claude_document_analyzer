# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the development server (with hot reload)
python -m uvicorn app.main:app --reload

# Run all tests
pytest

# Run tests with verbose output
pytest -v

# Run a specific test file
pytest tests/test_qa_engine.py

# Run a single test by name
pytest tests/test_qa_engine.py::test_function_name -v
```

## Architecture

This is a **RAG (Retrieval Augmented Generation)** application. Users upload documents, which are chunked and embedded into a vector store, then answer questions using semantic search + Claude LLM.

**Request flow for document upload:**
`POST /documents/upload` → Parser → Chunker → Embedder → VectorStore + FileStore

**Request flow for Q&A:**
`POST /qa/ask` → Embedder (query) → VectorStore (top-K lookup) → Claude API → response

### Key layers

- `app/main.py` — FastAPI app with lifespan manager; initializes all shared components into `app.state` (settings, file_store, chunker, embedder, vector_store, qa_engine)
- `app/core/` — Business logic: `qa_engine.py`, `embedder.py`, `vector_store.py`, `chunker.py`, `parsers/`
- `app/api/routes/` — REST endpoints: `documents.py` (upload/list/delete), `qa.py` (ask)
- `app/storage/file_store.py` — Saves uploaded files to `data/uploads/` and manages `_registry.json`
- `app/config.py` — Pydantic `Settings` loaded from `.env`; cached with `@lru_cache`
- `frontend/` — Vanilla HTML/CSS/JS served as static files from root

### Dependency injection

All shared components live in `request.app.state`. Routes access them via `request.app.state.embedder`, etc. — there is no FastAPI `Depends()` injection.

### Adding a new document format

Subclass `BaseParser` in `app/core/parsers/base.py`, implement `parse(path) -> List[PageSection]`, then register the extension in the upload route in `app/api/routes/documents.py`.

### Data directories

- `data/uploads/` — raw uploaded files + `_registry.json` metadata
- `data/vectordb/` — ChromaDB persistent storage (excluded from git)

### Environment variables (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | Required for Claude API calls |
| `UPLOAD_DIR` | `data/uploads` | File storage path |
| `VECTORDB_DIR` | `data/vectordb` | ChromaDB path |
| `MAX_UPLOAD_MB` | `50` | Upload size limit |
| `CHUNK_SIZE_TOKENS` | `512` | Tokens per chunk |
| `CHUNK_OVERLAP_TOKENS` | `64` | Sliding window overlap |
| `TOP_K_CHUNKS` | `6` | Chunks retrieved per query |

### LLM model

The Q&A engine (`app/core/qa_engine.py`) uses `claude-sonnet-4-6`. Change the model string there if you need to swap models.
