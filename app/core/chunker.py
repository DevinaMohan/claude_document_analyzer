import uuid
from dataclasses import dataclass
from typing import List

import tiktoken

from .parsers.base import PageSection

_ENCODING = tiktoken.get_encoding("cl100k_base")


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    text: str
    source: str
    chunk_index: int
    token_count: int


class Chunker:
    def __init__(self, chunk_size: int = 512, overlap: int = 64):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, sections: List[PageSection], doc_id: str) -> List[Chunk]:
        chunks: List[Chunk] = []
        chunk_index = 0
        for section in sections:
            tokens = _ENCODING.encode(section.text)
            start = 0
            while start < len(tokens):
                end = min(start + self.chunk_size, len(tokens))
                token_slice = tokens[start:end]
                text = _ENCODING.decode(token_slice)
                chunks.append(Chunk(
                    chunk_id=str(uuid.uuid4()),
                    doc_id=doc_id,
                    text=text,
                    source=section.page_or_sheet,
                    chunk_index=chunk_index,
                    token_count=len(token_slice),
                ))
                chunk_index += 1
                if end == len(tokens):
                    break
                start += self.chunk_size - self.overlap
        return chunks
