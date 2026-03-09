from __future__ import annotations

from pathlib import Path


def _load_sections() -> dict[str, str]:
    text = Path(__file__).with_name("prompts.md").read_text(encoding="utf-8").strip()
    marker = "## "
    parts = text.split(marker)
    sections: dict[str, str] = {}
    for part in parts:
        if not part.strip():
            continue
        title, _, body = part.partition("\n")
        if not body:
            raise ValueError(f"Prompt section {title!r} is missing a body.")
        sections[title.strip()] = body.strip()
    return sections


_SECTIONS = _load_sections()
MINIMAL_DIFF_FORMAT_SPEC = _SECTIONS["MINIMAL_DIFF_FORMAT_SPEC"]
MINIMAL_DIFF_PROMPT = _SECTIONS["MINIMAL_DIFF_PROMPT"]
