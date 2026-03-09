from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .applier import EditApplicationError, apply_edits
from .prompt_assets import MINIMAL_DIFF_FORMAT_SPEC, MINIMAL_DIFF_PROMPT


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llm-edit-applier",
        description="Apply minimal LLM edit blocks to a workspace.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    apply_parser = subparsers.add_parser(
        "apply",
        help="Apply edits from a file or stdin.",
    )
    apply_parser.add_argument(
        "script",
        nargs="?",
        default="-",
        help="Path to the edit script file, or '-' to read from stdin.",
    )
    apply_parser.add_argument(
        "--root",
        default=".",
        help="Workspace root where edits are applied. Defaults to the current directory.",
    )
    apply_parser.add_argument(
        "--encoding",
        default="utf-8",
        help="Text encoding for reading the edit script. Defaults to utf-8.",
    )
    apply_parser.set_defaults(handler=_run_apply)

    spec_parser = subparsers.add_parser(
        "spec",
        help="Print the minimal edit format specification.",
    )
    spec_parser.set_defaults(handler=_run_spec)

    prompt_parser = subparsers.add_parser(
        "prompt",
        help="Print the prompt template that constrains model output.",
    )
    prompt_parser.set_defaults(handler=_run_prompt)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except EditApplicationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def _run_apply(args: argparse.Namespace) -> int:
    script = _read_script(args.script, args.encoding)
    if not script.strip():
        raise EditApplicationError("No edit script provided.")
    results = apply_edits(Path(args.root), script)
    changed = sum(1 for result in results if result.changed)
    created = sum(1 for result in results if result.created)
    print(
        f"Applied {len(results)} block(s) across {len({result.path for result in results})} file(s); "
        f"{changed} changed, {created} created."
    )
    for result in results:
        status = "created" if result.created else "updated" if result.changed else "unchanged"
        print(f"{status}: {result.path}")
    return 0


def _run_spec(_: argparse.Namespace) -> int:
    print(MINIMAL_DIFF_FORMAT_SPEC)
    return 0


def _run_prompt(_: argparse.Namespace) -> int:
    print(MINIMAL_DIFF_PROMPT)
    return 0


def _read_script(script_arg: str, encoding: str) -> str:
    if script_arg == "-":
        return sys.stdin.read()
    return Path(script_arg).read_text(encoding=encoding)
