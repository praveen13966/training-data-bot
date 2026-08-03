"""
TextPreprocessor - "the text cleaner" (PDF Listing 6:
"from .preprocessing import TextPreprocessor  # The text cleaner").

Assumption (from missing detail): the PDF states this class's *role*
("makes messy text neat and organized") and that Step 14.2
`process_documents` performs "Cut into chunks" as the first step of its
"Magic Recipe" (Listing 20's numbered steps), but never prints
TextPreprocessor's body. A minimal, deterministic chunker is implemented
here, producing `TextChunk` objects (Listing 26.2) whose `start_index`/
`end_index`/`chunk_index`/`token_count` fields match that model exactly.
"""

from typing import List
from uuid import UUID

from ..core.models import Document, TextChunk


class TextPreprocessor:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 100):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def clean(self, text: str) -> str:
        # "makes messy text neat and organized"
        lines = [line.strip() for line in text.splitlines()]
        lines = [line for line in lines if line]
        return "\n".join(lines)

    def chunk_document(self, document: Document) -> List[TextChunk]:
        content = self.clean(document.content)
        chunks: List[TextChunk] = []
        step = max(self.chunk_size - self.chunk_overlap, 1)

        chunk_index = 0
        start = 0
        while start < len(content):
            end = min(start + self.chunk_size, len(content))
            piece = content[start:end]
            chunks.append(
                TextChunk(
                    document_id=document.id,
                    content=piece,
                    start_index=start,
                    end_index=end,
                    chunk_index=chunk_index,
                    token_count=len(piece.split()),
                )
            )
            chunk_index += 1
            start += step

        if not chunks:
            chunks.append(
                TextChunk(
                    document_id=document.id,
                    content=content,
                    start_index=0,
                    end_index=len(content),
                    chunk_index=0,
                    token_count=len(content.split()),
                )
            )
        return chunks
