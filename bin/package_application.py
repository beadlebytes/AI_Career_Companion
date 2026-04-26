#!/usr/bin/env python3
"""bin/package_application.py — Zip an application folder for submission.

Reads JSON from stdin:
  {
    "company_slug": "acme-corp",
    "output_dir": null          # optional; defaults to the application folder itself
  }

Collects the canonical submission files from vault/300-Applications/<slug>/:
  Job_Analysis.md
  resume-tailored.md
  resume-tailored.docx     (if present)
  cover-letter.md          (if present)
  ats-report.md            (if present)

Writes: <output_dir>/<slug>_application_<YYYY-MM-DD>.zip

Writes JSON to stdout:
  {
    "success": true,
    "message": "...",
    "data": {
      "zip_path": "/absolute/path/to/file.zip",
      "files_included": ["Job_Analysis.md", ...],
      "files_missing": ["cover-letter.md"],   // present but not required
      "slug": "acme-corp"
    },
    "warnings": []
  }
"""
from __future__ import annotations

import datetime
import json
import sys
import zipfile
from pathlib import Path


def main() -> None:
    raw = sys.stdin.read().strip()
    try:
        req = json.loads(raw) if raw else {}
    except json.JSONDecodeError as e:
        _fail(f"stdin JSON parse error: {e}")
        return

    slug = (req.get("company_slug") or "").strip()
    if not slug:
        _fail("company_slug is required")
        return

    # Resolve root — script lives at <root>/bin/package_application.py
    root = Path(__file__).resolve().parent.parent

    # Load app config to find the applications directory
    try:
        import yaml
        cfg = yaml.safe_load((root / "config" / "app.yaml").read_text(encoding="utf-8"))
        apps_rel = cfg.get("paths", {}).get("applications", "vault/300-Applications")
        apps_dir = (root / apps_rel).resolve()
    except Exception:
        apps_dir = root / "vault" / "300-Applications"

    app_dir = apps_dir / slug
    if not app_dir.is_dir():
        _fail(f"application folder not found: {app_dir}")
        return

    # Determine output directory
    out_dir_raw = req.get("output_dir")
    out_dir = Path(out_dir_raw).resolve() if out_dir_raw else app_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Collect files
    date_str = datetime.date.today().isoformat()
    zip_name = f"{slug}_application_{date_str}.zip"
    zip_path = out_dir / zip_name

    # Required files (warn if missing but continue)
    required = ["Job_Analysis.md", "resume-tailored.md"]
    # Optional but included if present
    optional = ["resume-tailored.docx", "cover-letter.md", "ats-report.md"]

    files_included: list[str] = []
    files_missing: list[str] = []
    warnings: list[str] = []

    candidates: list[tuple[str, Path]] = []
    for fname in required:
        p = app_dir / fname
        if p.is_file():
            candidates.append((fname, p))
            files_included.append(fname)
        else:
            files_missing.append(fname)
            warnings.append(f"required file missing: {fname}")

    for fname in optional:
        p = app_dir / fname
        if p.is_file():
            candidates.append((fname, p))
            files_included.append(fname)
        else:
            files_missing.append(fname)  # note but not a warning for optional

    if not candidates:
        _fail(f"no files found in {app_dir} — run intake/tailor first")
        return

    try:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, fpath in candidates:
                zf.write(fpath, arcname=fname)
    except OSError as e:
        _fail(f"zip write failed: {e}")
        return

    zip_size_kb = round(zip_path.stat().st_size / 1024, 1)

    print(json.dumps({
        "success": True,
        "message": (f"packaged {len(files_included)} file(s) → {zip_name} "
                    f"({zip_size_kb} KB)"),
        "data": {
            "zip_path": str(zip_path),
            "zip_name": zip_name,
            "zip_size_kb": zip_size_kb,
            "files_included": files_included,
            "files_missing": [f for f in files_missing if f in optional],
            "slug": slug,
        },
        "warnings": warnings,
    }))


def _fail(message: str) -> None:
    print(json.dumps({"success": False, "message": message, "data": {}, "warnings": []}))


if __name__ == "__main__":
    main()
