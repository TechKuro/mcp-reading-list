"""Fetch a URL and extract readable article content as markdown."""
from __future__ import annotations

import asyncio

import httpx
import trafilatura


class FetchError(RuntimeError):
    pass


async def fetch_article(url: str) -> tuple[str, str]:
    """Fetch URL and return (title, markdown_content)."""
    async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
        resp = await client.get(
            url,
            headers={"User-Agent": "mcp-reading-list/0.1"},
        )
        resp.raise_for_status()
        html = resp.text

    return await asyncio.to_thread(_extract, html, url)


def _extract(html: str, url: str) -> tuple[str, str]:
    extracted = trafilatura.extract(
        html,
        output_format="markdown",
        include_links=True,
    )
    if not extracted:
        raise FetchError(f"Could not extract readable content from {url}")
    metadata = trafilatura.extract_metadata(html)
    title = (metadata.title if metadata and metadata.title else url) or url
    return title, extracted
