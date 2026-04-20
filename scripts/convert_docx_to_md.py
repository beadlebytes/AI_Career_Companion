#!/usr/bin/env python3
"""
Convert DOCX resumes back to Markdown format.
Reverses the output of convert_resumes.py.

Usage:
  python scripts/convert_docx_to_md.py path/to/resume.docx       # Convert specific file
  python scripts/convert_docx_to_md.py                            # Auto-discover all *_Resume.docx files
"""

import sys
import re
from pathlib import Path

try:
    from docx import Document
except ImportError:
    print("Error: python-docx not found. Please run 'pip install python-docx'.")
    sys.exit(1)

# Handle Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def detect_heading_level(paragraph):
    """Detect heading level from style name or formatting."""
    style_name = paragraph.style.name

    # Check style name for heading markers
    if 'Heading 1' in style_name or style_name == 'Title':
        return 1
    elif 'Heading 2' in style_name:
        return 2
    elif 'Heading 3' in style_name:
        return 3

    # Check font size as fallback
    if paragraph.runs:
        font_size = paragraph.runs[0].font.size
        if font_size:
            size = font_size.pt
            if size >= 16:
                return 1
            elif size >= 13:
                return 2
            elif size >= 11:
                return 3

    return 0


def extract_paragraph_text(paragraph):
    """Extract text from paragraph preserving formatting."""
    text = ""
    for run in paragraph.runs:
        if run.bold and run.italic:
            text += f"***{run.text}***"
        elif run.bold:
            text += f"**{run.text}**"
        elif run.italic:
            text += f"*{run.text}*"
        else:
            text += run.text
    return text


def docx_to_markdown(docx_filepath):
    """Convert DOCX file to markdown."""
    try:
        doc = Document(docx_filepath)
    except Exception as e:
        print(f"[ERROR] Failed to open {docx_filepath}: {e}")
        return None

    markdown_lines = []

    for para in doc.paragraphs:
        text = extract_paragraph_text(para)

        # Skip empty paragraphs but preserve spacing
        if not text.strip():
            if markdown_lines and markdown_lines[-1] != "":
                markdown_lines.append("")
            continue

        # Detect and format headings
        heading_level = detect_heading_level(para)
        if heading_level > 0:
            markdown_lines.append(f"{'#' * heading_level} {text}")
        # Handle bullet points
        elif para.style.name.startswith('List Bullet'):
            markdown_lines.append(f"* {text}")
        # Handle numbered lists
        elif para.style.name.startswith('List Number'):
            markdown_lines.append(f"1. {text}")
        # Regular paragraphs
        else:
            markdown_lines.append(text)

    # Remove trailing empty lines
    while markdown_lines and markdown_lines[-1] == "":
        markdown_lines.pop()

    return "\n".join(markdown_lines)


def find_docx_resume_files(base_path=None):
    """Auto-discover all *_Resume.docx files in Applications folder."""
    if base_path is None:
        base_path = Path.cwd()
    else:
        base_path = Path(base_path)

    if not (base_path / "Applications").exists():
        print("[ERROR] Applications folder not found.")
        return []

    return list((base_path / "Applications").glob("**/*_Resume.docx"))


def main():
    base_path = Path.cwd()

    if len(sys.argv) > 1:
        docx_file = Path(sys.argv[1])
        if not docx_file.exists():
            print(f"[ERROR] File not found: {docx_file}")
            sys.exit(1)

        md_file = docx_file.with_suffix('.md')
        try:
            markdown_content = docx_to_markdown(str(docx_file))
            if markdown_content:
                with open(md_file, 'w', encoding='utf-8') as f:
                    f.write(markdown_content)
                print(f"[OK] Created: {md_file}")
        except Exception as e:
            print(f"[ERROR] Converting {docx_file}: {e}")
            sys.exit(1)
    else:
        resume_files = find_docx_resume_files(base_path)
        if not resume_files:
            print("[ERROR] No *_Resume.docx files found in Applications/")
            sys.exit(1)

        print(f"[INFO] Found {len(resume_files)} DOCX resume file(s). Converting...")
        for docx_file in sorted(resume_files):
            md_file = docx_file.with_suffix('.md')
            try:
                markdown_content = docx_to_markdown(str(docx_file))
                if markdown_content:
                    with open(md_file, 'w', encoding='utf-8') as f:
                        f.write(markdown_content)
                    print(f"[OK] Created: {md_file}")
            except Exception as e:
                print(f"[ERROR] Converting {docx_file}: {e}")

        print("[Done] Conversion complete!")


if __name__ == "__main__":
    main()
