"""
DecodoClient - "the internet detective" (PDF Listing 6:
"from .decodo import DecodoClient  # The internet scraper").

Assumption (from missing detail): the tutorial PDF and its own title page
("Training Data Curation Bot ... using Decodo + Python automation",
Listing 1) name "Decodo" as a web-scraping dependency but never show this
class's implementation. A minimal wrapper is provided that reuses the same
HTTP fetch approach the PDF *does* specify for WebLoader (Listing 48.3:
httpx.AsyncClient), since no separate Decodo-specific API contract is given
in the source document.
"""

from ..core.config import settings


class DecodoClient:
    def __init__(self):
        self._client = None

    async def fetch(self, url: str) -> str:
        import httpx

        async with httpx.AsyncClient(timeout=settings.web_request_timeout_seconds) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.text

    async def close(self):
        # Referenced in bot.py Listing 24:
        # `if hasattr(self.decodo_client, 'close')`
        return None
