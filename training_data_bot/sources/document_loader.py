"""
DocumentLoader - The Text Master ("Swiss Army Knife Loader").

Source: PDF Step 5, Listings 46.1-46.3, one tool per supported format:
TXT, MD, HTML, JSON, CSV, DOCX.
"""

import asyncio
import csv
import json
from pathlib import Path

from ..core.exceptions import DocumentLoadError
from ..core.models import Document, DocumentType
from .base import BaseLoader


class DocumentLoader(BaseLoader):
    """
    PDF Listing 46.1:
        class DocumentLoader(BaseLoader):
            def __init__(self):
                super().__init__()
                self.supported_formats = [
                    DocumentType.TXT, DocumentType.MD, DocumentType.HTML,
                    DocumentType.JSON, DocumentType.CSV, DocumentType.DOCX,
                ]
    """

    def __init__(self):
        super().__init__()
        self.supported_formats = [
            DocumentType.TXT,
            DocumentType.MD,
            DocumentType.HTML,
            DocumentType.JSON,
            DocumentType.CSV,
            DocumentType.DOCX,
        ]

    # Listing 46.2: The Multi-Tool Approach
    async def load_single(self, source, encoding: str = "utf-8") -> Document:
        path = Path(source)
        if not path.exists():
            raise DocumentLoadError(f"File not found: {path}", file_path=str(path))

        doc_type = self.get_document_type(path)

        if doc_type == DocumentType.TXT:
            content = await self._load_text(path, encoding)
        elif doc_type == DocumentType.MD:
            content = await self._load_markdown(path, encoding)
        elif doc_type == DocumentType.HTML:
            content = await self._load_html(path, encoding)
        elif doc_type == DocumentType.JSON:
            content = await self._load_json(path, encoding)
        elif doc_type == DocumentType.CSV:
            content = await self._load_csv(path, encoding)
        elif doc_type == DocumentType.DOCX:
            content = await self._load_docx(path)
        else:
            raise DocumentLoadError(
                f"Unsupported format for DocumentLoader: {doc_type}", file_path=str(path)
            )

        return self.create_document(
            title=path.stem,
            content=content,
            source=str(path),
            doc_type=doc_type,
        )

    # -- Tool 1: Plain Text Handler ------------------------------------
    async def _load_text(self, path: Path, encoding: str) -> str:
        return await self._read_with_fallback(path, encoding)

    # -- Tool 2: Markdown Handler ---------------------------------------
    async def _load_markdown(self, path: Path, encoding: str) -> str:
        return await self._read_with_fallback(path, encoding)

    # Edge-case hardening (extension beyond PDF): the PDF's listing calls
    # `path.read_text(encoding=encoding)` directly, which raises an
    # unhandled UnicodeDecodeError on any file that isn't valid UTF-8
    # (common with legacy Windows-1252 text files), aborting the whole
    # batch load. Fall back to latin-1 (which never raises, since every
    # byte value is a valid latin-1 code point) rather than crash.
    async def _read_with_fallback(self, path: Path, encoding: str) -> str:
        def _read():
            try:
                return path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                return path.read_text(encoding="latin-1")

        return await asyncio.to_thread(_read)

    # -- Tool 3: HTML Text Extractor -------------------------------------
    async def _load_html(self, path: Path, encoding: str) -> str:
        try:
            from bs4 import BeautifulSoup

            def _extract():
                with open(path, "r", encoding=encoding) as f:
                    soup = BeautifulSoup(f.read(), "html.parser")
                for script in soup(["script", "style"]):
                    script.decompose()
                text = soup.get_text()
                lines = (line.strip() for line in text.splitlines())
                chunks = (
                    phrase.strip() for line in lines for phrase in line.split(" ")
                )
                return " ".join(chunk for chunk in chunks if chunk)

            return await asyncio.to_thread(_extract)
        except ImportError:
            return await asyncio.to_thread(path.read_text, encoding=encoding)

    # -- Tool 4: JSON Data Converter --------------------------------------
    async def _load_json(self, path: Path, encoding: str) -> str:
        def _extract():
            with open(path, "r", encoding=encoding) as f:
                data = json.load(f)
            if isinstance(data, dict):
                lines = [f"{key}: {value}" for key, value in data.items()]
                return "\n".join(lines)
            elif isinstance(data, list):
                lines = [f"Item {i + 1}: {item}" for i, item in enumerate(data)]
                return "\n".join(lines)
            return str(data)

        return await asyncio.to_thread(_extract)

    # -- Tool 5: CSV Spreadsheet Reader -----------------------------------
    async def _load_csv(self, path: Path, encoding: str) -> str:
        # Listing 41.2 ("Resource Management"): rows beyond 1000 are
        # truncated -- "if row_num > 1000: lines.append('...(truncated,
        # too many rows)'); break"
        from ..core.config import settings

        def _extract():
            lines = []
            with open(path, "r", encoding=encoding, newline="") as f:
                reader = csv.reader(f)
                headers = next(reader, None)
                if headers:
                    lines.append("Headers: " + ", ".join(headers))
                    lines.append("")
                for row_num, row in enumerate(reader, 1):
                    if row_num > settings.csv_row_limit:
                        lines.append("...(truncated, too many rows)")
                        break
                    if headers and len(row) == len(headers):
                        row_data = [
                            f"{header}: {value}" for header, value in zip(headers, row)
                        ]
                        lines.append(f"Row {row_num}: {' | '.join(row_data)}")
                    else:
                        # Edge-case hardening (extension beyond PDF): the
                        # PDF's own listing only appends a row when its
                        # column count matches the header, silently
                        # dropping malformed rows (a common real-world CSV
                        # issue -- trailing commas, quoted fields with
                        # embedded commas, short rows). Keep the raw data
                        # instead of discarding it outright.
                        lines.append(f"Row {row_num} (raw, column mismatch): {row}")
            return "\n".join(lines)

        return await asyncio.to_thread(_extract)

    # -- Tool 6: Word Document Reader --------------------------------------
    async def _load_docx(self, path: Path) -> str:
        def _extract():
            try:
                from docx import Document as DocxDocument
            except ImportError:
                raise DocumentLoadError(
                    "python-docx package required for DOCX files", file_path=str(path)
                )
            doc = DocxDocument(str(path))
            text_parts = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n".join(text_parts)

        return await asyncio.to_thread(_extract)
