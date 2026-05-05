"""Markdown article storage with YAML frontmatter."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

import frontmatter


def slugify(text: str, max_len: int = 60) -> str:
    text = re.sub(r"[^\w\s-]", "", text.lower()).strip()
    text = re.sub(r"[-\s]+", "-", text)
    return text[:max_len].rstrip("-") or "untitled"


class ArticleStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        *,
        title: str,
        url: str,
        content: str,
        tags: list[str] | None = None,
    ) -> Path:
        slug = slugify(title)
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        path = self.root / f"{date}-{slug}.md"
        i = 2
        while path.exists():
            path = self.root / f"{date}-{slug}-{i}.md"
            i += 1
        post = frontmatter.Post(
            content,
            title=title,
            url=url,
            saved_at=datetime.now(timezone.utc).isoformat(),
            tags=tags or [],
        )
        path.write_text(frontmatter.dumps(post), encoding="utf-8")
        return path

    def list_all(self) -> list[Path]:
        return sorted(self.root.glob("*.md"))

    def load(self, path: Path) -> frontmatter.Post:
        return frontmatter.load(path)

    def _summary(self, path: Path, post: frontmatter.Post) -> dict:
        return {
            "slug": path.stem,
            "title": post.metadata.get("title", path.stem),
            "url": post.metadata.get("url", ""),
            "tags": post.metadata.get("tags", []) or [],
            "saved_at": post.metadata.get("saved_at", ""),
        }

    def summaries(self) -> list[dict]:
        """Metadata for every saved article, newest first."""
        items = [self._summary(p, self.load(p)) for p in self.list_all()]
        items.sort(key=lambda s: s["saved_at"], reverse=True)
        return items

    def search(self, query: str) -> list[dict]:
        """Case-insensitive substring match across title, tags, and content."""
        q = query.lower()
        matches: list[dict] = []
        for path in self.list_all():
            post = self.load(path)
            haystack = " ".join(
                [
                    str(post.metadata.get("title", "")),
                    " ".join(post.metadata.get("tags", []) or []),
                    post.content,
                ]
            ).lower()
            if q in haystack:
                matches.append(self._summary(path, post))
        matches.sort(key=lambda s: s["saved_at"], reverse=True)
        return matches
