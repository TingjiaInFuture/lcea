from pathlib import Path
import shutil
import uuid

import pytest

from llm_edit_applier import (
    EditApplicationError,
    apply_edits,
    main,
    parse_edit_script,
)


@pytest.fixture
def workspace() -> Path:
    root = Path(__file__).resolve().parents[1] / ".tmp_test_workspace"
    root.mkdir(exist_ok=True)
    path = root / uuid.uuid4().hex
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def test_parse_single_block():
    script = """sample.txt
```edit
<<<<<<< SEARCH
old
=======
new
>>>>>>> REPLACE
```"""
    blocks = parse_edit_script(script)
    assert len(blocks) == 1
    assert blocks[0].path == "sample.txt"
    assert blocks[0].search == "old"
    assert blocks[0].replace == "new"


def test_apply_replace_once(workspace: Path):
    file_path = workspace / "a.txt"
    file_path.write_text("hello world", encoding="utf-8")
    script = """a.txt
```edit
<<<<<<< SEARCH
world
=======
coder
>>>>>>> REPLACE
```"""
    results = apply_edits(workspace, script)
    assert file_path.read_text(encoding="utf-8") == "hello coder"
    assert results[0].changed is True
    assert results[0].created is False


def test_apply_create_new_file(workspace: Path):
    script = """new.txt
```edit
<<<<<<< SEARCH
=======
hello
>>>>>>> REPLACE
```"""
    results = apply_edits(workspace, script)
    assert (workspace / "new.txt").read_text(encoding="utf-8") == "hello"
    assert results[0].created is True


def test_apply_prepend_existing_file_on_empty_search(workspace: Path):
    file_path = workspace / "a.txt"
    file_path.write_text("tail", encoding="utf-8")
    script = """a.txt
```edit
<<<<<<< SEARCH
=======
head
>>>>>>> REPLACE
```"""
    apply_edits(workspace, script)
    assert file_path.read_text(encoding="utf-8") == "headtail"


def test_reject_missing_search_match(workspace: Path):
    (workspace / "a.txt").write_text("hello", encoding="utf-8")
    script = """a.txt
```edit
<<<<<<< SEARCH
world
=======
coder
>>>>>>> REPLACE
```"""
    with pytest.raises(EditApplicationError, match="not found"):
        apply_edits(workspace, script)


def test_reject_ambiguous_search_match(workspace: Path):
    (workspace / "a.txt").write_text("x\nx\n", encoding="utf-8")
    script = """a.txt
```edit
<<<<<<< SEARCH
x
=======
y
>>>>>>> REPLACE
```"""
    with pytest.raises(EditApplicationError, match="ambiguous"):
        apply_edits(workspace, script)


def test_reject_invalid_format():
    with pytest.raises(EditApplicationError, match="Expected '```edit'"):
        parse_edit_script("not a diff")


def test_reject_path_escape(workspace: Path):
    script = """../escape.txt
```edit
<<<<<<< SEARCH
=======
hello
>>>>>>> REPLACE
```"""
    with pytest.raises(EditApplicationError, match="escapes workspace"):
        apply_edits(workspace, script)


def test_multiple_blocks_same_file_apply_sequentially(workspace: Path):
    file_path = workspace / "a.txt"
    file_path.write_text("alpha beta gamma", encoding="utf-8")
    script = """a.txt
```edit
<<<<<<< SEARCH
alpha
=======
ALPHA
>>>>>>> REPLACE
```

a.txt
```edit
<<<<<<< SEARCH
gamma
=======
GAMMA
>>>>>>> REPLACE
```"""
    apply_edits(workspace, script)
    assert file_path.read_text(encoding="utf-8") == "ALPHA beta GAMMA"


def test_cli_apply_from_file(workspace: Path, capsys: pytest.CaptureFixture[str]):
    script_path = workspace / "edits.txt"
    (workspace / "a.txt").write_text("hello world", encoding="utf-8")
    script_path.write_text(
        """a.txt
```edit
<<<<<<< SEARCH
world
=======
cli
>>>>>>> REPLACE
```""",
        encoding="utf-8",
    )
    exit_code = main(["apply", str(script_path), "--root", str(workspace)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Applied 1 block(s)" in captured.out
    assert "updated: a.txt" in captured.out
    assert (workspace / "a.txt").read_text(encoding="utf-8") == "hello cli"


def test_cli_apply_from_stdin(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setattr("sys.stdin", type("FakeStdin", (), {"read": lambda self: """new.txt
```edit
<<<<<<< SEARCH
=======
from stdin
>>>>>>> REPLACE
```"""})())
    exit_code = main(["apply", "--root", str(workspace)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "created: new.txt" in captured.out
    assert (workspace / "new.txt").read_text(encoding="utf-8") == "from stdin"


def test_cli_prompt(capsys: pytest.CaptureFixture[str]):
    exit_code = main(["prompt"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Use this exact edit format" in captured.out


def test_cli_apply_error_reports_stderr(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setattr("sys.stdin", type("FakeStdin", (), {"read": lambda self: ""})())
    exit_code = main(["apply", "--root", str(workspace)])
    captured = capsys.readouterr()
    assert exit_code == 2
    assert "No edit script provided" in captured.err
