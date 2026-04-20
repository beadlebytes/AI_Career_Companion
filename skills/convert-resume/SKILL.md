---
name: convert-resume
description: Converts a Markdown resume to DOCX format using pypandoc.
---

# Skill: convert-resume

## Purpose
Export your tailored Markdown resume to a professional DOCX format for submission.

## Trigger
User request: "Convert my resume for {company} to word/docx."

## Inputs
- Tailored resume Markdown file (e.g., `Applications/{slug}/{name}_Resume.md`)
- Python environment with `pypandoc` installed.

## Process
1.  Verify the Markdown file exists.
2.  Run the conversion script: `python scripts/convert-resume.py {path_to_md}`.
3.  Confirm the `.docx` file is created in the same folder.

## Prerequisites
You must have Python and Pandoc installed.
Run: `pip install pypandoc`
