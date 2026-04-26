#!/usr/bin/env python3
"""bin/migrate_slugs.py — one-time migration: rename app folders to company-role slugs.

Usage:  python bin/migrate_slugs.py [--dry-run]

Renames vault/300-Applications/<company-slug>/ to <company-role-slug>/
and updates company_slug + jd_file references inside Job_Analysis.md.
Handles truncated/CRLF files via regex fallback.
Safe to re-run (skips folders already matching target name).
"""
import re
import sys
import shutil
from pathlib import Path

ROOT     = Path(__file__).resolve().parents[1]
APPS_DIR = ROOT / "vault" / "300-Applications"
DRY_RUN  = "--dry-run" in sys.argv


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-") or "unknown"


def _parse_frontmatter(path: Path) -> dict:
    """Robust frontmatter parser: handles missing closing ---, CRLF, truncation."""
    text = path.read_text(encoding="utf-8", errors="replace")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Strip leading ---
    if text.startswith("---\n"):
        body = text[4:]
    elif text.startswith("---"):
        body = text[3:].lstrip("\n")
    else:
        body = text

    # Try standard YAML parse on the portion before any closing ---
    fm_text = body.split("\n---")[0] if "\n---" in body else body

    import yaml
    try:
        fm = yaml.safe_load(fm_text) or {}
        if isinstance(fm, dict) and fm.get("company"):
            return fm
    except Exception:
        pass

    # Fallback: regex extraction of scalar fields from first 40 lines
    fm = {}
    for line in fm_text.splitlines()[:40]:
        m = re.match(r'^(\w+):\s*(.+)$', line)
        if m:
            key, val = m.group(1), m.group(2).strip().strip("'\"")
            fm[key] = val
    return fm


def migrate():
    moved = 0
    skipped = 0
    for slug_dir in sorted(APPS_DIR.iterdir()):
        if not slug_dir.is_dir() or slug_dir.name.startswith("_"):
            continue
        ja = slug_dir / "Job_Analysis.md"
        if not ja.exists():
            print(f"  SKIP (orphan, no Job_Analysis.md): {slug_dir.name}")
            skipped += 1
            continue

        fm = _parse_frontmatter(ja)
        company = fm.get("company", "").strip()
        role    = fm.get("role",    "").strip()

        if not company or not role or role == "—":
            print(f"  SKIP (missing company/role — company={company!r} role={role!r}): {slug_dir.name}")
            skipped += 1
            continue

        new_slug = slugify(f"{company} {role}")
        if slug_dir.name == new_slug:
            print(f"  OK   (already correct): {new_slug}")
            skipped += 1
            continue

        new_dir = APPS_DIR / new_slug
        print(f"  RENAME: {slug_dir.name!r}  ->  {new_slug!r}")

        if not DRY_RUN:
            shutil.move(str(slug_dir), str(new_dir))

            # Patch Job_Analysis.md in-place
            ja_new  = new_dir / "Job_Analysis.md"
            content = ja_new.read_text(encoding="utf-8", errors="replace")
            content = content.replace(
                f"company_slug: {slug_dir.name}",
                f"company_slug: {new_slug}",
            )
            content = content.replace(
                f"[[Applications/{slug_dir.name}/JD]]",
                f"[[Applications/{new_slug}/JD]]",
            )
            ja_new.write_text(content, encoding="utf-8")
            print(f"         updated Job_Analysis.md")

        moved += 1

    print(f"\nDone. {moved} renamed, {skipped} skipped.  DRY_RUN={DRY_RUN}")


if __name__ == "__main__":
    migrate()
