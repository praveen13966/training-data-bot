"""
PDFLoader - The PDF Expert ("Heavy-Duty PDF Loader").

Source: PDF Step 5, Listings 47.1-47.3. Uses PyMuPDF (`fitz`), per the
PDF's own ImportError message: "PyMuPDF package required for PDF files.
Install with: pip install PyMuPDF".
"""

import asyncio
from pathlib import Path

from ..core.exceptions import DocumentLoadError
from ..core.models import Document, DocumentType
from .base import BaseLoader


class PDFLoader(BaseLoader):
    """PDF Listing 47.1."""

    def __init__(self):
        super().__init__()
        self.supported_formats = [DocumentType.PDF]

    # Listing 47.2: The PDF Unlocking Process
    async def load_single(self, source) -> Document:
        source = Path(source)
        if not source.exists():
            raise DocumentLoadError(f"File not found: {source}", file_path=str(source))

        content = await self._extract_pdf_text(source)

        document = self.create_document(
            title=source.stem,
            content=content,
            source=source,
            doc_type=DocumentType.PDF,
            extraction_method="PDFLoader.pymupdf",
        )
        return document

    # Listing 47.3: The PDF Text Extraction Tool
    async def _extract_pdf_text(self, path: Path) -> str:
        def _extract_text():
            try:
                import fitz  # PyMuPDF
            except ImportError:
                raise DocumentLoadError(
                    "PyMuPDF package required for PDF files. "
                    "Install with: pip install PyMuPDF",
                    file_path=str(path),
                )
            doc = fitz.open(path)
            text_parts = []
            for page_num in range(doc.page_count):
                page = doc[page_num]
                text = page.get_text()
                if text.strip():
                    text_parts.append(f"Page {page_num + 1}:\n{text}")
            doc.close()
            return "\n\n".join(text_parts)

        return await asyncio.to_thread(_extract_text)
