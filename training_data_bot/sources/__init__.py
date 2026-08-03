"""
Source: PDF Listing 5:
    from .sources import (
        PDFLoader,       # Worker who reads PDF files
        WebLoader,        # Worker who reads websites
        DocumentLoader,   # Worker who reads text files
        UnifiedLoader,    # Boss who decides which worker to use
    )
"""

from .base import BaseLoader
from .document_loader import DocumentLoader
from .pdf_loader import PDFLoader
from .unified import UnifiedLoader
from .web_loader import WebLoader

__all__ = [
    "BaseLoader",
    "PDFLoader",
    "WebLoader",
    "DocumentLoader",
    "UnifiedLoader",
]
