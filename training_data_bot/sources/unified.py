"""
UnifiedLoader - The Smart Traffic Controller.

Source: PDF Step 4, "The Document Highway System (Document Loading
Pipeline)". Combines:
  - Listing 35.1 (__init__ wiring the three specialist loaders)
  - Section 36 "Detective Work" (source-type detection, steps 1-3)
  - Section 37 "The Loading Process" (load_single end-to-end)
  - Section 38 "Multi-Document Loading" (load_directory / convoy system)
  - Section 39.2 "Format Detection - The Smart Scanner" (_find_supported_files)
  - Section 41.1 "File Validation" (validate_source)
"""

import asyncio
from pathlib import Path
from typing import List, Optional, Union

from ..core.config import settings
from ..core.exceptions import DocumentLoadError
from ..core.logging import LogContext, get_logger
from ..core.models import Document, DocumentType
from .base import BaseLoader
from .document_loader import DocumentLoader
from .pdf_loader import PDFLoader
from .web_loader import WebLoader


class UnifiedLoader(BaseLoader):
    """
    PDF Listing 35.1:
        class UnifiedLoader(BaseLoader):
            def __init__(self):
                self.document_loader = DocumentLoader()
                self.pdf_loader = PDFLoader()
                self.web_loader = WebLoader()
                self.supported_formats = list(DocumentType)
    """

    def __init__(self):
        super().__init__()
        self.document_loader = DocumentLoader()
        self.pdf_loader = PDFLoader()
        self.web_loader = WebLoader()
        self.supported_formats = list(DocumentType)
        self.logger = get_logger("training_data_bot.unified_loader")

    # ------------------------------------------------------------------
    # Section 36: "The Document Detective Process" (steps 1-3)
    # ------------------------------------------------------------------
    def _select_loader(self, source: Union[str, Path]) -> BaseLoader:
        # Step 1: Is it a Website?
        if isinstance(source, str) and source.startswith(("http://", "https://")):
            return self.web_loader

        # Step 2: Is it a File?
        path = Path(source)
        if not path.exists():
            raise DocumentLoadError(f"File not found: {path}", file_path=str(path))

        # Step 3: What Type of File?
        suffix = path.suffix.lower().lstrip(".")
        doc_type = DocumentType(suffix)

        if doc_type == DocumentType.PDF:
            return self.pdf_loader
        elif doc_type in [
            DocumentType.TXT,
            DocumentType.DOCX,
            DocumentType.MD,
            DocumentType.HTML,
            DocumentType.JSON,
            DocumentType.CSV,
        ]:
            return self.document_loader

        raise DocumentLoadError(f"Unsupported document type: {doc_type}", file_path=str(path))

    # ------------------------------------------------------------------
    # Section 37: "The Loading Process: From Source to Document"
    # ------------------------------------------------------------------
    async def load_single(self, source: Union[str, Path], **kwargs) -> Document:
        with LogContext("unified_load_single", source=str(source)):
            try:
                loader = self._select_loader(source)
                document = await loader.load_single(source)
                self.logger.debug(f"Successfully loaded {source}")
                return document
            except DocumentLoadError:
                raise
            except Exception as e:
                # Section 39.1 "Error Handling - The Breakdown Service"
                raise DocumentLoadError(
                    f"Failed to load document from {source}",
                    file_path=str(source),
                    cause=e,
                )

    # ------------------------------------------------------------------
    # Section 38: "Multi-Document Loading: The Convoy System"
    # ------------------------------------------------------------------
    async def load_directory(
        self, directory: Union[str, Path], recursive: bool = True, max_workers: Optional[int] = None
    ) -> List[Document]:
        directory = Path(directory)
        # Edge-case hardening (extension beyond PDF): Path.rglob() on a
        # missing directory silently yields zero files rather than
        # raising, which would otherwise look like "0 documents found"
        # instead of "directory does not exist" -- fail loudly instead.
        if not directory.exists():
            raise DocumentLoadError(f"Directory not found: {directory}", file_path=str(directory))
        if not directory.is_dir():
            raise DocumentLoadError(f"Not a directory: {directory}", file_path=str(directory))

        max_workers = max_workers or settings.max_workers
        max_workers = max(1, max_workers)  # avoid asyncio.Semaphore(0) deadlock

        # Step 1: Scout the Territory
        sources = self._find_supported_files(directory, recursive=recursive)

        # Step 2: Deploy Multiple Trucks
        semaphore = asyncio.Semaphore(max_workers)

        async def load_with_semaphore(source):
            async with semaphore:
                return await self.load_single(source)

        tasks = [load_with_semaphore(source) for source in sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Step 3: Quality Control
        documents: List[Document] = []
        for result in results:
            if isinstance(result, Document):
                documents.append(result)
            else:
                self.logger.error(f"Failed to load: {result}")
        return documents

    # ------------------------------------------------------------------
    # Section 39.2: "Format Detection - The Smart Scanner"
    # ------------------------------------------------------------------
    def _find_supported_files(self, directory: Path, recursive: bool = True) -> List[Path]:
        patterns = ["*.pdf", "*.txt", "*.md", "*.html", "*.docx", "*.json", "*.csv"]
        files: List[Path] = []
        for pattern in patterns:
            if recursive:
                files.extend(directory.rglob(pattern))
            else:
                files.extend(directory.glob(pattern))
        return sorted(files)

    # ------------------------------------------------------------------
    # Section 41.1: "File Validation"
    # ------------------------------------------------------------------
    def validate_source(self, source: Union[str, Path]) -> bool:
        if isinstance(source, str) and source.startswith("http"):
            return DocumentType.URL in self.supported_formats

        source = Path(source)
        if not source.exists():
            return False

        suffix = source.suffix.lower().lstrip(".")
        try:
            return DocumentType(suffix) in self.supported_formats
        except ValueError:
            return False
