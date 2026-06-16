from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Chunk:
    document_id: str
    chunk_id: str
    heading_path: str
    text: str
    source_path: str


def _split_long_text(text: str, max_chars: int = 1800, overlap: int = 200) -> list[str]:
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) <= max_chars:
        return [text] if text else []

    parts: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        # Prefer paragraph boundary when possible.
        boundary = text.rfind("\n\n", start, end)
        if boundary > start + max_chars * 0.55:
            end = boundary
        part = text[start:end].strip()
        if part:
            parts.append(part)
        if end >= len(text):
            break
        start = max(0, end - overlap)
    return parts


def chunk_markdown(path: str | Path, document_id: str | None = None) -> list[Chunk]:
    p = Path(path)
    document_id = document_id or p.stem
    lines = p.read_text(encoding="utf-8").splitlines()

    chunks: list[Chunk] = []
    heading_stack: list[str] = []
    buffer: list[str] = []
    section_index = 0

    def flush() -> None:
        nonlocal buffer, section_index
        body = "\n".join(buffer).strip()
        if not body:
            buffer = []
            return
        heading_path = " > ".join(heading_stack) if heading_stack else document_id
        for i, piece in enumerate(_split_long_text(body)):
            chunks.append(
                Chunk(
                    document_id=document_id,
                    chunk_id=f"{document_id}-{section_index:04d}-{i:02d}",
                    heading_path=heading_path,
                    text=piece,
                    source_path=str(p),
                )
            )
        section_index += 1
        buffer = []

    heading_re = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
    for line in lines:
        m = heading_re.match(line)
        if m:
            flush()
            level = len(m.group(1))
            title = m.group(2).strip()
            heading_stack = heading_stack[: level - 1]
            heading_stack.append(title)
            buffer.append(line)
        else:
            buffer.append(line)
    flush()
    return chunks
