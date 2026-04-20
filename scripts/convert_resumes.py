#!/usr/bin/env python3
"""
Convert markdown resumes to DOCX format with proper formatting.
Uses python-docx for creating properly formatted Word documents.

Usage:
  python scripts/convert_resumes.py                         # Auto-discover all *_Resume.md files in Applications/
  python scripts/convert_resumes.py path/to/resume.md       # Convert specific file
"""

import sys
import re
import glob
from pathlib import Path
try:
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
except ImportError:
    print("Error: python-docx not found. Please run 'pip install python-docx'.")
    sys.exit(1)

# Handle Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def read_markdown(filepath):
    """Read markdown file and skip YAML frontmatter."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Skip YAML frontmatter
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            content = parts[2]

    return content

def parse_markdown_lines(content):
    """Parse markdown content line by line."""
    return [line.rstrip() for line in content.split('\n')]

def add_formatted_run(paragraph, text):
    """Add text to paragraph with markdown formatting support."""
    if not text:
        return

    # Parse the text for **bold** and *italic* markers
    parts = []
    i = 0

    while i < len(text):
        # Check for **bold** (must have closing **)
        if i <= len(text) - 4 and text[i:i+2] == '**':
            j = i + 2
            while j <= len(text) - 2:
                if text[j:j+2] == '**':
                    bold_text = text[i+2:j]
                    if bold_text:
                        parts.append(('bold', bold_text))
                    i = j + 2
                    break
                j += 1
            else:
                parts.append(('normal', text[i]))
                i += 1
            continue

        # Check for *italic* (single asterisks, not double)
        if text[i] == '*' and (i + 1 >= len(text) or text[i+1] != '*'):
            j = i + 1
            while j < len(text):
                if text[j] == '*' and (j + 1 >= len(text) or text[j+1] != '*'):
                    italic_text = text[i+1:j]
                    if italic_text:
                        parts.append(('italic', italic_text))
                    i = j + 1
                    break
                j += 1
            else:
                parts.append(('normal', text[i]))
                i += 1
            continue

        # Regular text
        parts.append(('normal', text[i]))
        i += 1

    # Merge consecutive normal text
    merged = []
    for style_type, content in parts:
        if merged and merged[-1][0] == 'normal' and style_type == 'normal':
            merged[-1] = ('normal', merged[-1][1] + content)
        else:
            merged.append((style_type, content))

    for style_type, content in merged:
        if not content:
            continue
        run = paragraph.add_run(content)
        if style_type == 'bold':
            run.bold = True
        elif style_type == 'italic':
            run.italic = True

def add_paragraph_from_line(doc, line, previous_was_empty=False):
    """Add formatted paragraph based on markdown syntax."""
    line = line.rstrip()

    if not line:
        return True

    # Headers
    if line.startswith('# '):
        p = doc.add_paragraph(line[2:].strip())
        p_format = p.paragraph_format
        p_format.space_before = Pt(6)
        p_format.space_after = Pt(3)
        p_format.line_spacing = 1.0
        for run in p.runs:
            run.font.size = Pt(16)
            run.bold = True
            run.font.color.rgb = RGBColor(0, 51, 102)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return False

    elif line.startswith('## '):
        p = doc.add_paragraph(line[3:].strip())
        p_format = p.paragraph_format
        p_format.space_before = Pt(4)
        p_format.space_after = Pt(2)
        p_format.line_spacing = 1.0
        for run in p.runs:
            run.font.size = Pt(13)
            run.bold = True
            run.font.color.rgb = RGBColor(0, 51, 102)
        return False

    elif line.startswith('### '):
        p = doc.add_paragraph(line[4:].strip())
        p_format = p.paragraph_format
        p_format.space_before = Pt(2)
        p_format.space_after = Pt(1)
        p_format.line_spacing = 1.0
        for run in p.runs:
            run.font.size = Pt(11)
            run.bold = True
            run.font.color.rgb = RGBColor(0, 51, 102)
        return False

    elif line.startswith('---'):
        return False

    elif line.startswith('* ') or line.startswith('- '):
        text = line[2:].strip()
        p = doc.add_paragraph(style='List Bullet')
        add_formatted_run(p, text)
        p_format = p.paragraph_format
        p_format.space_after = Pt(0)
        p_format.line_spacing = 1.0
        p_format.left_indent = Inches(0.25)
        return False

    elif re.match(r'^\d+\.\s', line):
        text = re.sub(r'^\d+\.\s', '', line)
        p = doc.add_paragraph(style='List Number')
        add_formatted_run(p, text)
        p_format = p.paragraph_format
        p_format.space_after = Pt(0)
        p_format.line_spacing = 1.0
        return False

    elif line.startswith('|'):
        return False

    else:
        p = doc.add_paragraph()
        add_formatted_run(p, line)
        p_format = p.paragraph_format
        p_format.space_after = Pt(1)
        p_format.line_spacing = 1.0
        return False

def markdown_to_docx(md_filepath, docx_filepath):
    """Convert markdown resume to DOCX."""
    content = read_markdown(md_filepath)
    lines = parse_markdown_lines(content)

    doc = Document()

    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.6)
        section.right_margin = Inches(0.6)

    for style_name in ['Normal', 'List Bullet', 'List Number']:
        try:
            style = doc.styles[style_name]
            style.font.name = 'Calibri'
            style.font.size = Pt(10)
            style.paragraph_format.line_spacing = 1.0
        except:
            pass

    previous_empty = False
    for line in lines:
        if not line.strip():
            previous_empty = True
        else:
            add_paragraph_from_line(doc, line, previous_empty)
            previous_empty = False

    doc.save(docx_filepath)
    print(f"[OK] Created: {docx_filepath}")

def find_resume_files(base_path=None):
    """Auto-discover all *_Resume.md files in Applications folder."""
    if base_path is None:
        base_path = Path.cwd()
    else:
        base_path = Path(base_path)

    if not (base_path / "Applications").exists():
        print("[ERROR] Applications folder not found.")
        return []

    return list((base_path / "Applications").glob("**/*_Resume.md"))

def main():
    base_path = Path.cwd()

    if len(sys.argv) > 1:
        md_file = Path(sys.argv[1])
        if not md_file.exists():
            print(f"[ERROR] File not found: {md_file}")
            sys.exit(1)

        docx_file = md_file.with_suffix('.docx')
        try:
            markdown_to_docx(str(md_file), str(docx_file))
        except Exception as e:
            print(f"[ERROR] Converting {md_file}: {e}")
            sys.exit(1)
    else:
        resume_files = find_resume_files(base_path)
        if not resume_files:
            print("[ERROR] No *_Resume.md files found in Applications/")
            sys.exit(1)

        print(f"[INFO] Found {len(resume_files)} resume file(s). Converting...")
        for md_file in sorted(resume_files):
            docx_file = md_file.with_suffix('.docx')
            try:
                markdown_to_docx(str(md_file), str(docx_file))
            except Exception as e:
                print(f"[ERROR] Converting {md_file}: {e}")

        print("[Done] Conversion complete!")

if __name__ == "__main__":
    main()
