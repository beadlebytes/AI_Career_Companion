#!/usr/bin/env python3
"""bin/md_to_pdf.py — MD -> PDF.

Primary path:  Markdown -> HTML -> WeasyPrint PDF  (blueprint §11, best quality)
Fallback path: Markdown -> ReportLab Platypus PDF  (no system deps, always available)

Input:  { "in": "path.md", "out": "path.pdf", "style": "default" }
Output: data = { bytes, pages_estimate, engine }
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402


def _strip_frontmatter(text):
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


def _weasyprint_pdf(src_p, dst_p, css_text):
    import markdown as _md
    from weasyprint import HTML, CSS
    md_text = _strip_frontmatter(src_p.read_text(encoding="utf-8"))
    html_body = _md.markdown(md_text, extensions=["extra", "sane_lists"])
    html = ("<!doctype html><html><head><meta charset='utf-8'></head>"
            "<body>" + html_body + "</body></html>")
    HTML(string=html, base_url=str(src_p.parent)).write_pdf(
        target=str(dst_p),
        stylesheets=[CSS(string=css_text)],
    )


_INLINE_RE = re.compile(r"\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`")


def _rl_plain(text):
    return _INLINE_RE.sub(lambda m: m.group(1) or m.group(2) or m.group(3), text)


def _rl_markup(text):
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*",     r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`",       r"<font name='Courier'>\1</font>", text)
    return text


def _reportlab_pdf(src_p, dst_p):
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer,
        ListFlowable, ListItem, HRFlowable,
    )

    margin = 0.75 * inch
    doc = SimpleDocTemplate(
        str(dst_p), pagesize=LETTER,
        leftMargin=margin, rightMargin=margin,
        topMargin=margin, bottomMargin=margin,
    )
    base = getSampleStyleSheet()

    s_title = ParagraphStyle("MyTitle", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=16,
        spaceAfter=4, spaceBefore=0,
        textColor=colors.HexColor("#111111"))
    s_h2 = ParagraphStyle("MyH2", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=11,
        spaceAfter=3, spaceBefore=8,
        textColor=colors.HexColor("#2a3140"))
    s_h3 = ParagraphStyle("MyH3", parent=base["Normal"],
        fontName="Helvetica-Bold", fontSize=10.5,
        spaceAfter=2, spaceBefore=4)
    s_body = ParagraphStyle("MyBody", parent=base["Normal"],
        fontName="Helvetica", fontSize=10.5,
        spaceAfter=3, leading=13)
    s_bullet = ParagraphStyle("MyBullet", parent=s_body,
        leftIndent=14, firstLineIndent=0, spaceAfter=1.5)

    md_text = _strip_frontmatter(src_p.read_text(encoding="utf-8"))
    lines = md_text.splitlines()
    story = []
    bullet_buf = []

    def flush_bullets():
        if not bullet_buf:
            return
        items = [ListItem(Paragraph(_rl_markup(b), s_bullet),
                          bulletColor=colors.black)
                 for b in bullet_buf]
        story.append(ListFlowable(items, bulletType="bullet", start="\u2022",
                                  leftIndent=14, bulletFontSize=8))
        bullet_buf.clear()

    for raw in lines:
        line = raw.rstrip()

        if re.match(r"^-{3,}$", line):
            flush_bullets()
            story.append(HRFlowable(width="100%", thickness=0.5,
                                    color=colors.HexColor("#999999"), spaceAfter=4))
            continue

        if line.startswith("# "):
            flush_bullets()
            story.append(Paragraph(_rl_plain(line[2:]), s_title))
            story.append(HRFlowable(width="100%", thickness=0.75,
                                    color=colors.HexColor("#333333"), spaceAfter=4))
            continue

        if line.startswith("## "):
            flush_bullets()
            story.append(Paragraph(_rl_plain(line[3:]).upper(), s_h2))
            continue

        if line.startswith("### "):
            flush_bullets()
            story.append(Paragraph(_rl_markup(line[4:]), s_h3))
            continue

        m = re.match(r"^[-*] (.+)$", line)
        if m:
            bullet_buf.append(m.group(1))
            continue

        if not line:
            flush_bullets()
            story.append(Spacer(1, 4))
            continue

        flush_bullets()
        story.append(Paragraph(_rl_markup(line), s_body))

    flush_bullets()
    doc.build(story)
    size = dst_p.stat().st_size
    return max(1, round(size / 30_000))


def main(params):
    src = params.get("in")
    dst = params.get("out")
    if not src or not dst:
        return ScriptResult(success=False, message="`in` and `out` are required")
    src_p = Path(src)
    dst_p = Path(dst)
    if not src_p.is_file():
        return ScriptResult(success=False, message=f"input not found: {src_p}")

    dst_p.parent.mkdir(parents=True, exist_ok=True)
    warnings = []

    try:
        from weasyprint import HTML  # noqa: F401
        try:
            from runtime.kernel import load_kernel
            k = load_kernel()
            style_name = params.get("style") or "default"
            css_file = k.root / "assets" / "resume-styles" / style_name / "style.css"
            css_text = css_file.read_text(encoding="utf-8") if css_file.is_file() else _DEFAULT_CSS
        except Exception:
            css_text = _DEFAULT_CSS
            style_name = "default"
        _weasyprint_pdf(src_p, dst_p, css_text)
        engine = "weasyprint"
        pages_est = 1
    except ImportError:
        warnings.append("weasyprint not available — using reportlab fallback")
        try:
            pages_est = _reportlab_pdf(src_p, dst_p)
            engine = "reportlab"
            style_name = "reportlab-default"
        except Exception as e:
            return ScriptResult(success=False, message=f"reportlab render failed: {e}",
                                warnings=warnings)
    except Exception as e:
        return ScriptResult(success=False, message=f"weasyprint render failed: {e}",
                            warnings=warnings)

    size = dst_p.stat().st_size
    return ScriptResult(
        success=True,
        message=f"wrote {dst_p.name} via {engine}",
        output_path=str(dst_p),
        data={"bytes": size, "pages_estimate": pages_est,
              "engine": engine, "style": style_name},
        warnings=warnings,
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
