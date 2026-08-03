"""
WebLoader - The Internet Surfer ("The Website Specialist").

Source: PDF Step 5, Listings 48.1-48.4. Uses httpx.AsyncClient with a
30-second timeout (Listing 48.3: `httpx.AsyncClient(timeout=30.0)`).
"""

from urllib.parse import urlparse

from ..core.exceptions import DocumentLoadError
from ..core.models import Document, DocumentType
from .base import BaseLoader


class WebLoader(BaseLoader):
    """PDF Listing 48.1."""

    def __init__(self):
        super().__init__()
        self.supported_formats = [DocumentType.URL]

    # Listing 48.2: The Web Surfing Process
    async def load_single(self, source: str) -> Document:
        if not source.startswith(("http://", "https://")):
            raise DocumentLoadError(f"Invalid URL: {source}")

        content = await self._fetch_url_content(source)
        title = self._extract_title(source, content)

        document = self.create_document(
            title=title,
            content=content,
            source=source,
            doc_type=DocumentType.URL,
            extraction_method="WebLoader.httpx",
        )
        return document

    # Listing 48.3: The Website Content Extractor
    async def _fetch_url_content(self, url: str) -> str:
        import httpx

        from ..core.config import settings

        async with httpx.AsyncClient(
            timeout=settings.web_request_timeout_seconds,
            follow_redirects=True,  # Edge-case hardening: httpx defaults to
            # follow_redirects=False, which would fail on ordinary
            # http->https or www redirects that most real URLs use.
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").lower()
            if "text/html" in content_type:
                return self._extract_html_text(response.text)
            return response.text

    def _extract_html_text(self, html: str) -> str:
        try:
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(html, "html.parser")
            for script in soup(["script", "style"]):
                script.decompose()
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split(" "))
            return " ".join(chunk for chunk in chunks if chunk)
        except ImportError:
            return html

    # Listing 48.4: The Title Extractor
    def _extract_title(self, url: str, content: str) -> str:
        try:
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(content, "html.parser")
            title_tag = soup.find("title")
            if title_tag and title_tag.text.strip():
                return title_tag.text.strip()
        except ImportError:
            pass
        parsed = urlparse(url)
        return parsed.netloc + parsed.path or url
