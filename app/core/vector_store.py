import asyncio
from typing import List

import chromadb

from .chunker import Chunk

_lock = asyncio.Lock()


class VectorStore:
    def __init__(self, persist_dir: str):
        self._client = chromadb.PersistentClient(path=persist_dir)
        self._col = self._client.get_or_create_collection(
            name="document_chunks",
            metadata={"hnsw:space": "cosine"},
        )

    async def upsert_chunks(self, chunks: List[Chunk], embeddings: List[List[float]]) -> None:
        async with _lock:
            self._col.upsert(
                ids=[c.chunk_id for c in chunks],
                embeddings=embeddings,
                documents=[c.text for c in chunks],
                metadatas=[{
                    "doc_id": c.doc_id,
                    "source": c.source,
                    "chunk_index": c.chunk_index,
                } for c in chunks],
            )

    def query(
        self,
        embedding: List[float],
        doc_ids: List[str],
        top_k: int = 6,
    ) -> List[Chunk]:
        where = {"doc_id": {"$in": doc_ids}} if doc_ids else None
        results = self._col.query(
            query_embeddings=[embedding],
            n_results=min(top_k, self._col.count() or 1),
            where=where,
            include=["documents", "metadatas"],
        )
        chunks = []
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        ids = results.get("ids", [[]])[0]
        for chunk_id, text, meta in zip(ids, docs, metas):
            chunks.append(Chunk(
                chunk_id=chunk_id,
                doc_id=meta["doc_id"],
                text=text,
                source=meta["source"],
                chunk_index=meta["chunk_index"],
                token_count=0,
            ))
        return chunks

    def delete_by_doc_id(self, doc_id: str) -> None:
        results = self._col.get(where={"doc_id": doc_id}, include=[])
        ids = results.get("ids", [])
        if ids:
            self._col.delete(ids=ids)
