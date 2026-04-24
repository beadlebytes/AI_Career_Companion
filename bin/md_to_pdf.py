#!/usr/bin/env python3
"""bin/md_to_pdf.py — MD -> HTML -> PDF via WeasyPrint (blueprint §11).

Pipeline: Markdown -> HTML (markdown lib) -> apply CSS from
assets/resume-styles/<style>/style.css -> WeasyPrint to PDF.

Input:  { "in": "path.md", "out": "path.pdf", "style": "default" }
Output: data = { bytes, pages_estimate }
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402
from runtime.kernel import load_kernel                      # noqa: E402


def _strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        m = re.match(r"\A---\s*\n.*?\n---\s*\n?", text, re.DOTALL)
        if m:
            return text[m.end():]
    return text


_DEFAULT_CSS = """
@page { size: Letter; margin: 0.6in; }
html { font-family: 'Helvetica Neue', Arial, sans-serif; font-size: 10.5pt; line-height: 1.25; }
h1 { font-size: 16pt; margin: 0 0 4pt 0; border-bottom: 1pt solid #333; padding-bottom: 2pt; }
h2 { font-size: 12pt; margin: 8pt 0 3pt 0; color: #2a3140; text-transform: uppercase; letter-spacing: 0.5pt; }
h3 { font-size: 10.5pt; margin: 4pt 0 2pt 0; }
ul { margin: 2pt 0 6pt 18pt; padding: 0; }
li { margin: 0 0 1.5pt 0; }
p  { margin: 0 0 4pt 0; }
"""


def main(params: dict) -> ScriptResult:
    src = params.get("in"); dst = params.get("out")
    if not src or not dst:
        return ScriptResult(success=False, message="`in` and `out` are required")
    src_p = Path(src); dst_p = Path(dst)
    if not src_p.is_file():
        return ScriptResult(success=False, message=f"input not found: {src_p}")

    try:
        import markdown as _md
    except ImportError:
        return ScriptResult(success=False, message="markdown not installed — `pip install markdown`")
    try:
        from weasyprint import HTML, CSS
    except ImportError:
        return ScriptResult(success=False,
                            message="weasyprint not installed — `pip install weasyprint`")

    k = load_kernel()
    style_name = params.get("style") or "default"
    style_dir = k.root / "assets" / "resume-styles" / style_name
    css_file = style_dir / "style.css"
    css_text = css_file.read_text(encoding="utf-8") if css_file.is_file() else _DEFAULT_CSS

    md_text = _strip_frontmatter(src_p.read_text(encoding="utf-8"))
    html_body = _md.markdown(md_text, extensions=["extra", "sane_lists"])
    html = f"<!doctype html><html><head><meta charset='utf-8'></head><body>{html_body}</body></html>"

    dst_p.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html, base_url=str(src_p.parent)).write_pdf(
        target=str(dst_p),
        stylesheets=[CSS(string=css_text)],
    )
    size = dst_p.stat().st_size
    return ScriptResult(
        success=True,
        message=f"wrote {dst_p.name}",
        output_path=str(dst_p),
        data={"bytes": size, "style": style_name},
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
