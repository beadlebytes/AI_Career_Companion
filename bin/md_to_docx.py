#!/usr/bin/env python3
"""bin/md_to_docx.py — Convert a Markdown file to .docx.

Lazy-imports python-docx so the rest of the stack runs without it.
For real resume styling, the resume-assemble pipeline applies a styled
template from assets/resume-styles/<style>/template.docx; this script is
the minimal building block.

Input:  { "in": "path.md", "out": "path.docx", "title": "..." (optional) }
Output: data = { bytes }
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402


def _split_frontmatter(text: str) -> str:
    if text.startswith("---"):
        m = re.match(r"\A---\s*\n.*?\n---\s*\n?", text, re.DOTALL)
        if m:
            return text[m.end():]
    return text


def main(params: dict) -> ScriptResult:
    src = params.get("in"); dst = params.get("out")
    if not src or not dst:
        return ScriptResult(success=False, message="`in` and `out` are required")
    src_p = Path(src); dst_p = Path(dst)
    if not src_p.is_file():
        return ScriptResult(success=False, message=f"input not found: {src_p}")
    try:
        from docx import Document
    except ImportError:
        return ScriptResult(success=False,
                            message="python-docx not installed — `pip install python-docx`")

    text = _split_frontmatter(src_p.read_text(encoding="utf-8"))
    doc = Document()
    if params.get("title"):
        doc.add_heading(str(params["title"]), level=0)

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            doc.add_paragraph("")
            continue
        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif re.match(r"^[-*]\s+", line):
            doc.add_paragraph(re.sub(r"^[-*]\s+", "", line), style="List Bullet")
        elif re.match(r"^\d+\.\s+", line):
            doc.add_paragraph(re.sub(r"^\d+\.\s+", "", line), style="List Number")
        else:
            doc.add_paragraph(line)

    dst_p.parent.mkdir(parents=True, exist_ok=True)
    doc.save(dst_p)
    return ScriptResult(
        success=True,
        message=f"wrote {dst_p.name}",
        output_path=str(dst_p),
        data={"bytes": dst_p.stat().st_size},
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
