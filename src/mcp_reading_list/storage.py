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
