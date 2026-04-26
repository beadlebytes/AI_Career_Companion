#!/usr/bin/env python3
"""bin/read_resume.py — Read a resume file and return its plain text.

Supported formats:
  * .md, .txt — read as UTF-8 text directly
  * .docx     — read paragraphs via python-docx (optional dep; warn if absent)
  * .pdf      — read pages via pypdf (optional dep; warn if absent)

Pure I/O. No LLM. No file mutation.

Stdin params:
  path        (str, required)  — absolute or repo-relative path

Stdout:
  data:
    text          str   plain text (preserves newlines)
    char_count    int
    line_count    int
    format        str   "md" | "txt" | "docx" | "pdf"
    source_path   str   absolute path read
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402


def _read_md_or_txt(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def _read_docx(p: Path) -> tuple[str, list[str]]:
    warnings: list[str] = []
    try:
        from docx import Document  # python-docx
    except ImportError:
        warnings.append("python-docx not installed; cannot parse .docx. "
                        "`pip install python-docx` or convert to .md first.")
        return "", warnings
    try:
        doc = Document(str(p))
    except Exception as e:
        warnings.append(f"docx read error: {type(e).__name__}: {e}")
        return "", warnings
    parts: list[str] = []
    for para in doc.paragraphs:
        text = (para.text or "").rstrip()
        if not text:
            parts.append("")
            continue
        # Pass headings through with markdown-ish prefixes for the LLM's benefit.
        style = (para.style.name or "").lower() if para.style else ""
        if style.startswith("heading 1"):
            parts.append(f"# {text}")
        elif style.startswith("heading 2"):
            parts.append(f"## {text}")
        elif style.startswith("heading 3"):
            parts.append(f"### {text}")
        else:
            parts.append(text)
    # Tables — flatten cells row-by-row
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if (c.text or "").strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts), warnings


def _read_pdf(p: Path) -> tuple[str, list[str]]:
    warnings: list[str] = []
    try:
        from pypdf import PdfReader  # pypdf >= 3
    except ImportError:
        warnings.append("pypdf not installed; cannot parse .pdf. "
                        "`pip install pypdf` or convert to .md first.")
        return "", warnings
    try:
        reader = PdfReader(str(p))
    except Exception as e:
        warnings.append(f"pdf read error: {type(e).__name__}: {e}")
        return "", warnings
    pages: list[str] = []
    for i, page in enumerate(reader.pages):
        try:
            pages.append(page.extract_text() or "")
        except Exception as e:
            warnings.append(f"pdf page {i} extract failed: {e}")
    return "\n\n".join(pages), warnings


def main(params: dict) -> ScriptResult:
    raw_path = (params or {}).get("path")
    if not raw_path:
        return ScriptResult(success=False, message="missing 'path' param")

    p = Path(raw_path)
    if not p.is_absolute():
        # Resolve repo-relative paths against the kernel root.
        from runtime.kernel import load_kernel
        k = load_kernel()
        p = (k.root / raw_path)
    if not p.is_file():
        return ScriptResult(success=False, message=f"file not found: {p}")

    suffix = p.suffix.lower()
    warnings: list[str] = []
    if suffix in (".md", ".markdown"):
        fmt = "md"
        text = _read_md_or_txt(p)
    elif suffix in (".txt",):
        fmt = "txt"
        text = _read_md_or_txt(p)
    elif suffix == ".docx":
        fmt = "docx"
        text, w = _read_docx(p)
        warnings.extend(w)
    elif suffix == ".pdf":
        fmt = "pdf"
        text, w = _read_pdf(p)
        warnings.extend(w)
    else:
        return ScriptResult(
            success=False,
            message=f"unsupported resume format: {suffix or '(no extension)'} "
                    f"(supported: .md, .txt, .docx, .pdf)",
        )

    if not text or len(text.strip()) < 100:
        return ScriptResult(
            success=False,
            message=f"resume text too short ({len(text)} chars) — file may be "
                    f"empty, image-only, or unreadable",
            warnings=warnings,
            data={"text": text, "format": fmt, "source_path": str(p)},
        )

    return ScriptResult(
        success=True,
        message=f"read {fmt} resume ({len(text)} chars)",
        data={
            "text": text,
            "char_count": len(text),
            "line_count": text.count("\n") + 1,
            "format": fmt,
            "source_path": str(p),
        },
        warnings=warnings,
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
