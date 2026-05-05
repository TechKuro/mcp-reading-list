"""MCP reading list server.

Exposes one tool today: `save_url`. Resources, search, and a `draft_blog_post`
prompt come in later commits — wired up step-by-step so each MCP primitive
is easy to see in isolation.
"""
from __future__ import annotations

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .fetcher import FetchError, fetch_article
from .storage import ArticleStore


def _default_articles_root() -> Path:
    env = os.environ.get("MCP_READING_LIST_ROOT")
    if env:
        return Path(env)
    return Path.home() / ".mcp-reading-list" / "articles"


mcp = FastMCP("reading-list")
store = ArticleStore(_default_articles_root())


@mcp.tool()
async def save_url(url: str, tags: list[str] | None = None) -> str:
    """Fetch URL, extract readable content, save as a markdown article."""
    try:
        title, content = await fetch_article(url)
    except FetchError as e:
        return f"Error: {e}"
    except Exception as e:  # network, HTTP, parse errors
        return f"Error fetching {url}: {e}"

    path = store.save(title=title, url=url, content=content, tags=tags)
    return f'Saved "{title}" to {path}'


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
