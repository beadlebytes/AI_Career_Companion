#!/usr/bin/env python3
"""bin/migrate_v0_to_v3.py — Map existing v0 tree onto v3 vault layout.

DRY-RUN BY DEFAULT. Pass {"apply": true} to actually move files.

Mapping (blueprint §18):
  Career_Portfolio_Master/Master_Resume.md   -> vault/200-Profile/Master_Resume.md
  Career_Portfolio_Master/Skills_Master.md   -> vault/200-Profile/Skills_Master.md
  Career_Portfolio_Master/STAR_Stories/*.md  -> vault/200-Profile/stories/
  Applications/<company>/                    -> vault/300-Applications/<company>/
  _AI_Hub/Job_Tracker.md                     -> vault/_meta/Job_Tracker.md  (kept for Dataview)
  _AI_Hub/USER_CONFIG.md                     -> migrated INTO config/user.yaml separately

Input:  { "apply": false }
Output: data = { actions: [{from, to, kind}], counts }
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402
from runtime.kernel import load_kernel                      # noqa: E402


def _plan(root: Path, vault: Path) -> list[dict]:
    actions: list[dict] = []

    cpm = root / "Career_Portfolio_Master"
    if (cpm / "Master_Resume.md").is_file():
        actions.append({"kind": "copy", "from": str(cpm / "Master_Resume.md"),
                        "to": str(vault / "200-Profile" / "Master_Resume.md")})
    if (cpm / "Skills_Master.md").is_file():
        actions.append({"kind": "copy", "from": str(cpm / "Skills_Master.md"),
                        "to": str(vault / "200-Profile" / "Skills_Master.md")})
    star = cpm / "STAR_Stories"
    if star.is_dir():
        for md in star.glob("*.md"):
            actions.append({"kind": "copy", "from": str(md),
                            "to": str(vault / "200-Profile" / "stories" / md.name)})

    apps_old = root / "Applications"
    if apps_old.is_dir():
        for sub in apps_old.iterdir():
            if not sub.is_dir(): continue
            actions.append({"kind": "copytree", "from": str(sub),
                            "to": str(vault / "300-Applications" / sub.name)})

    aih = root / "_AI_Hub"
    if (aih / "Job_Tracker.md").is_file():
        actions.append({"kind": "copy", "from": str(aih / "Job_Tracker.md"),
                        "to": str(vault / "_meta" / "Job_Tracker.md")})
    return actions


def main(params: dict) -> ScriptResult:
    apply_changes = bool(params.get("apply", False))
    k = load_kernel()
    actions = _plan(k.root, k.vault_dir())

    counts = {"copy": 0, "copytree": 0, "skipped": 0}
    log: list[dict] = []

    for a in actions:
        src = Path(a["from"]); dst = Path(a["to"])
        if dst.exists():
            log.append({**a, "result": "skipped (exists)"})
            counts["skipped"] += 1
            continue
        if not apply_changes:
            log.append({**a, "result": "would-do"})
            counts[a["kind"]] += 1
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if a["kind"] == "copy":
            shutil.copy2(src, dst)
        elif a["kind"] == "copytree":
            shutil.copytree(src, dst)
        log.append({**a, "result": "done"})
        counts[a["kind"]] += 1

    msg = ("DRY-RUN: " if not apply_changes else "") + \
          f"plan {len(actions)} action(s) — copy={counts['copy']} tree={counts['copytree']} skip={counts['skipped']}"
    return ScriptResult(
        success=True,
        message=msg,
        data={"actions": log, "counts": counts, "applied": apply_changes},
        warnings=([] if apply_changes else ["DRY-RUN: pass {\"apply\": true} to actually move files"]),
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
