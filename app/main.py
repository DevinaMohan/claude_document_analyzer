from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.core.chunker import Chunker
from app.core.embedder import Embedder
from app.core.qa_engine import QAEngine
from app.core.vector_store import VectorStore
from app.storage.file_store import FileStore
from app.api.routes import documents, qa


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    # Pre-load embedding model (avoids cold start on first request)
    from app.core.embedder import _get_model
    _get_model()

    app.state.settings = settings
    app.state.file_store = FileStore(settings.upload_dir)
    app.state.chunker = Chunker(
        chunk_size=settings.chunk_size_tokens,
        overlap=settings.chunk_overlap_tokens,
    )
    app.state.embedder = Embedder()
    app.state.vector_store = VectorStore(settings.vectordb_dir)
    app.state.qa_engine = QAEngine(
        embedder=app.state.embedder,
        vector_store=app.state.vector_store,
        api_key=settings.anthropic_api_key,
        top_k=settings.top_k_chunks,
    )

    yield


app = FastAPI(title="Document Analyzer", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(qa.router)

# Serve frontend
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
