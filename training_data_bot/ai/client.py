"""
AIClient - "the AI brain" (PDF Listing 15 comment: "AIClient # The AI brain").

Assumption (from missing detail): the PDF never shows this class's body,
only its import (`from .ai import AIClient`, Listing 15) and its role in
Listing 20's "Magic Recipe" ("Ask AI to create training data"). A minimal
client is implemented here with two backends:

  1. If the ANTHROPIC_API_KEY environment variable is set, it calls the
     Anthropic Messages API (this is the AI provider available in this
     execution environment; the PDF names no specific provider).
  2. Otherwise it falls back to a deterministic, offline template generator
     so `quick_process()` (Listing 26) can run end-to-end without network
     access or credentials.

This keeps the *interface* the PDF implies (an object with an async method
that turns a prompt into text) without inventing new architecture beyond
what Step 2's "Magic Recipe" already requires.
"""

import asyncio
import os
from typing import Optional


class AIClient:
    def __init__(self, model: str = "claude-sonnet-4-6"):
        self.model = model
        self._api_key = os.environ.get("ANTHROPIC_API_KEY")

    async def complete(self, prompt: str, max_tokens: int = 1000) -> str:
        if self._api_key:
            return await self._complete_via_api(prompt, max_tokens)
        return await self._complete_offline(prompt)

    async def _complete_via_api(self, prompt: str, max_tokens: int) -> str:
        import httpx

        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages", headers=headers, json=payload
            )
            response.raise_for_status()
            data = response.json()
            return "".join(
                block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"
            )

    async def _complete_offline(self, prompt: str) -> str:
        # Offline fallback: no network call, deterministic stub output.
        await asyncio.sleep(0)
        snippet = " ".join(prompt.split()[:12])
        return f"[offline-stub output based on: {snippet}...]"

    async def close(self):
        # Referenced in bot.py Listing 24: `if hasattr(self.ai_client, 'close')`
        return None
