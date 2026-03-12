from functools import lru_cache
from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    return SentenceTransformer(MODEL_NAME)


def _normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    return vecs / norms


class Embedder:
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        model = _get_model()
        vecs = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        vecs = _normalize(vecs)
        return vecs.tolist()

    def embed_query(self, text: str) -> List[float]:
        return self.embed_texts([text])[0]
