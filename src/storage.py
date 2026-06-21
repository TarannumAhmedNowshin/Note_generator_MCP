from __future__ import annotations

import re
from pathlib import Path


def _slugify(text: str, max_len: int = 80) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    if not text:
        text = "note"
    return text[:max_len].rstrip("-")


def save_note(notes_dir: Path, title: str, video_id: str, markdown: str) -> Path:
    notes_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{_slugify(title)}-{video_id}.md"
    path = notes_dir / filename
    path.write_text(markdown, encoding="utf-8")
    return path
