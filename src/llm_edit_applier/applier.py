from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class EditApplicationError(Exception):
    """Raised when an edit script is malformed or cannot be applied safely."""


@dataclass(frozen=True)
class EditBlock:
    path: str
    search: str
    replace: str


@dataclass(frozen=True)
class ApplyResult:
    path: str
    changed: bool
    created: bool


def parse_edit_script(script: str) -> list[EditBlock]:
    text = script.replace("\r\n", "\n").strip()
    if not text:
        return []

    lines = text.split("\n")
    index = 0
    blocks: list[EditBlock] = []
    while index < len(lines):
        while index < len(lines) and not lines[index].strip():
            index += 1
        if index >= len(lines):
            break

        path = lines[index].strip()
        if not path or path.startswith("```"):
            raise EditApplicationError(
                f"Expected a file path at line {index + 1}."
            )
        index += 1

        _expect_line(lines, index, "```edit")
        index += 1
        _expect_line(lines, index, "<<<<<<< SEARCH")
        index += 1

        search_lines: list[str] = []
        while index < len(lines) and lines[index] != "=======":
            search_lines.append(lines[index])
            index += 1
        _expect_line(lines, index, "=======")
        index += 1

        replace_lines: list[str] = []
        while index < len(lines) and lines[index] != ">>>>>>> REPLACE":
            replace_lines.append(lines[index])
            index += 1
        _expect_line(lines, index, ">>>>>>> REPLACE")
        index += 1
        _expect_line(lines, index, "```")
        index += 1

        blocks.append(
            EditBlock(
                path=path,
                search="\n".join(search_lines),
                replace="\n".join(replace_lines),
            )
        )

    if not blocks:
        raise EditApplicationError("No valid edit blocks found.")

    return blocks


def apply_edits(root: str | Path, script: str) -> list[ApplyResult]:
    root_path = Path(root).resolve()
    if not root_path.exists():
        raise EditApplicationError(f"Workspace root does not exist: {root_path}")

    results: list[ApplyResult] = []
    for block in parse_edit_script(script):
        target = _resolve_target(root_path, block.path)
        results.append(_apply_block(target, block))
    return results


def _resolve_target(root: Path, relative_path: str) -> Path:
    if not relative_path:
        raise EditApplicationError("Edit block path cannot be empty.")

    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise EditApplicationError(
            f"Edit path escapes workspace root: {relative_path}"
        ) from exc
    return candidate


def _expect_line(lines: list[str], index: int, expected: str) -> None:
    actual = lines[index] if index < len(lines) else None
    if actual != expected:
        line_no = index + 1
        raise EditApplicationError(
            f"Expected {expected!r} at line {line_no}, found {actual!r}."
        )


def _apply_block(target: Path, block: EditBlock) -> ApplyResult:
    existed = target.exists()
    original = target.read_text(encoding="utf-8") if existed else None

    if block.search == "":
        new_content = block.replace if not existed else block.replace + original
    else:
        if not existed:
            raise EditApplicationError(
                f"Target file does not exist for non-empty SEARCH: {block.path}"
            )
        occurrences = original.count(block.search)
        if occurrences == 0:
            raise EditApplicationError(
                f"SEARCH block not found in {block.path}: {block.search!r}"
            )
        if occurrences > 1:
            raise EditApplicationError(
                f"SEARCH block is ambiguous in {block.path}; matched {occurrences} times."
            )
        new_content = original.replace(block.search, block.replace, 1)

    changed = (original if original is not None else "") != new_content
    if not existed:
        target.parent.mkdir(parents=True, exist_ok=True)
    if changed or not existed:
        target.write_text(new_content, encoding="utf-8")
    return ApplyResult(path=block.path, changed=changed, created=not existed)
