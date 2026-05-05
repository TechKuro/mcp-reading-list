"""MCP reading list server.

Exposes one tool today: `save_url`. Resources, search, and a `draft_blog_post`
prompt come in later commits — wired up step-by-step so each MCP primitive
is easy to see in isolation.
"""
from __future__ import annotations

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.prompts.base import UserMessage
from mcp.types import EmbeddedResource, TextResourceContents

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


@mcp.tool()
def list_articles(tag: str | None = None, limit: int = 20) -> list[dict]:
    """List saved articles, newest first.

    Optionally filter to articles with a specific tag.
    """
    items = store.summaries()
    if tag:
        items = [s for s in items if tag in s["tags"]]
    return items[:limit]


@mcp.tool()
def search_articles(query: str, limit: int = 10) -> list[dict]:
    """Search saved articles by keyword across title, tags, and content.

    Returns matching summaries (not full content). Use the article://<slug>
    resource to read the full text of a specific match.
    """
    return store.search(query)[:limit]


@mcp.resource("article://{slug}", mime_type="text/markdown")
def read_article(slug: str) -> str:
    """Read a saved article's full markdown content (with frontmatter)."""
    path = store.root / f"{slug}.md"
    if not path.exists():
        raise FileNotFoundError(f"No article with slug {slug!r}")
    return path.read_text(encoding="utf-8")


@mcp.prompt()
def draft_blog_post(
    theme: str,
    slugs: list[str] | None = None,
    style: str = "thoughtful, ~600 words, conversational technical voice",
) -> list[UserMessage]:
    """Draft a blog post on a theme, grounded in saved reading-list articles.

    If `slugs` is omitted, the five most recently saved articles are used.
    """
    if not slugs:
        slugs = [s["slug"] for s in store.summaries()[:5]]

    instructions = (
        f"Draft a blog post on the theme: {theme}\n\n"
        f"Style: {style}\n\n"
        "Synthesize themes across the source articles below — don't summarize "
        "each one. Paraphrase ideas in your own words; never copy phrases. "
        "Cite each source by its title at first mention, with the URL in "
        "parentheses."
    )

    messages: list[UserMessage] = [UserMessage(instructions)]

    for slug in slugs:
        path = store.root / f"{slug}.md"
        if not path.exists():
            continue
        embedded = EmbeddedResource(
            type="resource",
            resource=TextResourceContents(
                uri=f"article://{slug}",
                mimeType="text/markdown",
                text=path.read_text(encoding="utf-8"),
            ),
        )
        messages.append(UserMessage(embedded))

    return messages


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
