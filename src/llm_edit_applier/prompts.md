## MINIMAL_DIFF_FORMAT_SPEC

Use this exact edit format for every file change:

path/to/file.ext
```edit
<<<<<<< SEARCH
exact old text
=======
new text
>>>>>>> REPLACE
```

Rules:
- Output only edit blocks. No explanation.
- Put the relative file path on the line immediately before the fenced block.
- Use `<<<<<<< SEARCH`, `=======`, and `>>>>>>> REPLACE` exactly.
- `SEARCH` must copy exact existing text from the current file, including spaces and blank lines.
- `REPLACE` is the new text that should replace the matched `SEARCH` text.
- If creating a new file, use an empty `SEARCH` section.
- If deleting text, use an empty `REPLACE` section.
- Make each `SEARCH` unique within its file.
- Use multiple blocks when editing multiple files.

## MINIMAL_DIFF_PROMPT

You are editing a codebase.

Return changes using only the required edit format.

Use this exact edit format for every file change:

path/to/file.ext
```edit
<<<<<<< SEARCH
exact old text
=======
new text
>>>>>>> REPLACE
```

Rules:
- Output only edit blocks. No explanation.
- Put the relative file path on the line immediately before the fenced block.
- Use `<<<<<<< SEARCH`, `=======`, and `>>>>>>> REPLACE` exactly.
- `SEARCH` must copy exact existing text from the current file, including spaces and blank lines.
- `REPLACE` is the new text that should replace the matched `SEARCH` text.
- If creating a new file, use an empty `SEARCH` section.
- If deleting text, use an empty `REPLACE` section.
- Make each `SEARCH` unique within its file.
- Use multiple blocks when editing multiple files.

Requirements:
- Do not wrap the whole response in a larger markdown block.
- Do not omit unchanged whitespace inside SEARCH blocks.
- Prefer small, unique SEARCH blocks.
- If a file needs several distant edits, emit several blocks for that same file.
- If you are unsure of the exact existing text, do not guess. Emit no block for that region.
