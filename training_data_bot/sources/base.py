"""
BaseLoader - The Master Blueprint.

Source: PDF Step 5, "The Master Blueprint: BaseLoader", Listing 45.1
(abstract base + supported_formats + logger) and 45.2 (three "Universal
Safety Features": parallel loading via semaphore, format detection, and the
document-creation factory).
"""

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, List, Union
from uuid import uuid4

from ..core.config import settings
from ..core.exceptions import DocumentLoadError
from ..core.logging import get_logger
from ..core.models import Document, DocumentType


class BaseLoader(ABC):
    """
    PDF Listing 45.1:
        class BaseLoader(ABC):
            def __init__(self):
                self.logger = get_logger(f"loader.{self.__class__.__name__}")
                self.supported_formats: List[DocumentType] = []

            @abstractmethod
            async def load_single(self, source, **kwargs) -> Document:
                pass  # Every loader MUST know how to load one document
    """

    def __init__(self):
        self.logger = get_logger(f"loader.{self.__class__.__name__}")
        self.supported_formats: List[DocumentType] = []

    @abstractmethod
    async def load_single(self, source: Union[str, Path], **kwargs) -> Document:
        ...

    # ----------------------------------------------------------------
    # Universal Safety Feature 1: "Traffic Control (Parallel Loading)"
    # (Listing 45.2, item 1)
    # ----------------------------------------------------------------
    async def load_multiple(
        self, sources: List[Union[str, Path]], max_workers: int = None
    ) -> List[Any]:
        max_workers = max_workers or settings.max_workers
        # Edge-case hardening (extension beyond PDF): asyncio.Semaphore(0)
        # (or a negative value) would let no task ever acquire it, hanging
        # forever with no error. Clamp to at least 1.
        max_workers = max(1, max_workers)
        semaphore = asyncio.Semaphore(max_workers)

        async def load_with_semaphore(source):
            async with semaphore:
                return await self.load_single(source)

        tasks = [load_with_semaphore(source) for source in sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return results

    # ----------------------------------------------------------------
    # Universal Safety Feature 2: "Format Detection" (Listing 45.2, item 2)
    # ----------------------------------------------------------------
    def get_document_type(self, source: Union[str, Path]) -> DocumentType:
        if isinstance(source, str) and source.startswith("http"):
            return DocumentType.URL
        source = Path(source)
        suffix = source.suffix.lower().lstrip(".")
        # Edge-case hardening (extension beyond PDF): the PDF's own listing
        # does `DocumentType(suffix)` unguarded, which raises a raw
        # ValueError for any extension the enum doesn't know about (e.g.
        # ".xlsx", ".log", or a file with no extension at all). Wrap it in
        # the project's own exception type with an actionable message.
        try:
            return DocumentType(suffix)
        except ValueError:
            raise DocumentLoadError(
                f"Unsupported file extension '.{suffix}' for {source}. "
                f"Supported: {[t.value for t in DocumentType]}",
                file_path=str(source),
            )

    # ----------------------------------------------------------------
    # Universal Safety Feature 3: "Document Creation Factory"
    # (Listing 45.2, item 3)
    # ----------------------------------------------------------------
    def create_document(
        self, title: str, content: str, source: str, doc_type: DocumentType, **kwargs
    ) -> Document:
        # Assumption (from missing detail): the PDF calls
        # create_document(..., extraction_method="PDFLoader.pymupdf")
        # (Listing 47.2), but Document (Listing 26.1) has no
        # extraction_method field. Extra keyword args are routed into
        # Document.metadata so the call signature shown in the PDF still
        # works without changing the Document schema the PDF defined.
        return Document(
            id=uuid4(),
            title=title,
            content=content,
            source=str(source),
            doc_type=doc_type,
            word_count=len(content.split()),
            char_count=len(content),
            created_at=datetime.utcnow(),
            metadata=dict(kwargs),
        )
