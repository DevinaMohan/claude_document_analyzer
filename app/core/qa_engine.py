from dataclasses import dataclass
from typing import List

import anthropic

from .embedder import Embedder
from .vector_store import VectorStore

SYSTEM_PROMPT = """You are a document analysis assistant. You answer questions strictly based on the document context provided below. Always cite which source (page/sheet/section) your answer comes from. If the answer cannot be found in the context, say "I could not find that information in the provided documents."

Context:
{context}"""


@dataclass
class AnswerResponse:
    answer: str
    sources: List[str]


class QAEngine:
    def __init__(self, embedder: Embedder, vector_store: VectorStore, api_key: str, top_k: int = 6):
        self._embedder = embedder
        self._vector_store = vector_store
        self._client = anthropic.Anthropic(api_key=api_key)
        self._top_k = top_k

    def answer(self, question: str, doc_ids: List[str]) -> AnswerResponse:
        embedding = self._embedder.embed_query(question)
        chunks = self._vector_store.query(embedding, doc_ids, top_k=self._top_k)

        if not chunks:
            return AnswerResponse(
                answer="I could not find that information in the provided documents.",
                sources=[],
            )

        context_parts = []
        for chunk in chunks:
            context_parts.append(
                f"[Source: {chunk.source}]\n{chunk.text}"
            )
        context = "\n\n---\n\n".join(context_parts)

        response = self._client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT.format(context=context),
            messages=[{"role": "user", "content": question}],
        )

        sources = list(dict.fromkeys(c.source for c in chunks))
        return AnswerResponse(
            answer=response.content[0].text,
            sources=sources,
        )
