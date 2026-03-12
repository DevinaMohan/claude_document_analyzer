from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, status

from app.core.parsers import get_parser, SUPPORTED_EXTENSIONS
from app.models.document import DocumentRecord, UploadResponse

router = APIRouter(prefix="/documents", tags=["documents"])


def _get_store(request: Request):
    return request.app.state.file_store


def _get_chunker(request: Request):
    return request.app.state.chunker


def _get_embedder(request: Request):
    return request.app.state.embedder


def _get_vector_store(request: Request):
    return request.app.state.vector_store


def _get_settings(request: Request):
    return request.app.state.settings


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    request: Request = None,
):
    settings = _get_settings(request)
    store = _get_store(request)
    chunker = _get_chunker(request)
    embedder = _get_embedder(request)
    vector_store = _get_vector_store(request)

    # Validate extension
    suffix = Path(file.filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{suffix}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}",
        )

    # Validate size (read is deferred; check content_length header if available)
    doc_id, file_path = await store.save_upload(file)

    file_size_mb = file_path.stat().st_size / (1024 * 1024)
    if file_size_mb > settings.max_upload_mb:
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.max_upload_mb} MB limit.",
        )

    # Parse
    try:
        parser = get_parser(file.filename)
        sections = parser.parse(file_path)
    except ValueError as e:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    # Chunk
    chunks = chunker.chunk(sections, doc_id)

    # Embed + store
    texts = [c.text for c in chunks]
    embeddings = embedder.embed_texts(texts)
    await vector_store.upsert_chunks(chunks, embeddings)

    # Register
    store.register(doc_id, file.filename, suffix, len(chunks))

    return UploadResponse(doc_id=doc_id, filename=file.filename, chunk_count=len(chunks))


@router.get("/", response_model=List[DocumentRecord])
def list_documents(request: Request):
    return _get_store(request).list_documents()


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(doc_id: str, request: Request):
    store = _get_store(request)
    vector_store = _get_vector_store(request)
    if not store.delete(doc_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    vector_store.delete_by_doc_id(doc_id)
