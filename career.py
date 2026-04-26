#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""career — top-level CLI for AI Career Companion v3.

Subcommands:
  intake          Pasted JD -> Application folder
  doctor          Self-diagnostic
  audit           Vault drift audit (orphans, stale, follow-ups)
  lint            Validate Job_Analysis frontmatter against schema
  migrate         Map v0 tree onto v3 vault (dry-run by default)
  version         Print version
  setup           Interactive first-run wizard (writes config/user.yaml)
  config models   Re-run the model-family question

Run `python career.py <cmd> --help` for details.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
from pathlib import Path

# Ensure UTF-8 stdout/stderr on Windows so emoji in status fields render correctly
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Make the repo root importable when invoked as `python career.py ...`
sys.path.insert(0, str(Path(__file__).resolve().parent))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _read_jd_text(args) -> str:
    if args.file:
        return Path(args.file).read_text(encoding="utf-8")
    if args.text:
        return args.text
    if not sys.stdin.isatty():
        return sys.stdin.read()
    raise SystemExit(
        "No JD provided. Use --file PATH, --text 'STRING', or pipe via stdin."
    )


def _print_section(title: str, body: str) -> None:
    print(f"\n=== {title} ===")
    print(body)


def _bullet_list(items, prefix="  - ") -> str:
    return "\n".join(prefix + str(i) for i in items) if items else "  (none)"


def _atomic_write_yaml(path: Path, data: dict) -> None:
    """Atomic YAML write that preserves UTF-8 + key order."""
    import yaml
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True),
                   encoding="utf-8")
    tmp.replace(path)


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------
def cmd_intake(args) -> int:
    from agents.intake.agent import run_intake

    jd_text = _read_jd_text(args)
    if len(jd_text.strip()) < 50:
        print("ERROR: JD text is suspiciously short (<50 chars). Aborting.", file=sys.stderr)
        return 1

    result = run_intake(
        jd_text=jd_text,
        source=args.source,
        url=args.url,
        force=args.force,
        contact_person=args.contact,
        skip_llm=args.skip_llm,
    )

    if result.salary_gate_triggered:
        print("⛔ Salary gate triggered.")
        for m in result.messages: print("   " + m)
        return 2
    if not result.success:
        print("❌ Intake failed.")
        for m in result.messages: print("   " + m)
        return 1

    print("✅ intake complete")
    print(f"   run_id:        {result.run_id}")
    print(f"   company_slug:  {result.company_slug}")
    print(f"   folder:        {result.folder}")
    print(f"   job_analysis:  {result.job_analysis_path}")
    if result.verdict:
        print(f"   verdict:       {result.verdict}  (match {result.match_score or '?'}/100)")
    if result.cost_usd:
        print(f"   cost:          ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    print()
    print("   next steps:")
    print("     - company-research")
    print("     - resume-tailor   (when ready)")
    return 0


def cmd_import(args) -> int:
    """Import an existing resume → vault/200-Profile/."""
    from importlib import import_module
    # 'import' is a Python keyword, so the package name is reachable only via
    # importlib.import_module — direct `from agents.import.agent import …` would
    # be a SyntaxError.
    mod = import_module("agents.import.agent")
    run_import = getattr(mod, "run_import")

    result = run_import(
        resume_path=args.file,
        skip_llm=args.skip_llm,
        overwrite=args.overwrite,
    )

    if not result.success:
        print("❌ Import failed.")
        for m in result.messages: print("   " + m)
        return 1

    print("✅ resume import complete")
    print(f"   run_id:        {result.run_id}")
    print(f"   source:        {result.source_path}")
    if result.master_resume_path:
        print(f"   master_resume: {result.master_resume_path}")
    if result.skills_master_path:
        print(f"   skills_master: {result.skills_master_path}")
    if result.story_paths:
        print(f"   story_seeds:   {len(result.story_paths)} written")
        for sp in result.story_paths[:5]:
            print(f"     - {sp}")
        if len(result.story_paths) > 5:
            print(f"     - … and {len(result.story_paths) - 5} more")
    if result.cost_usd:
        print(f"   cost:          ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    print()
    print("   next steps:")
    print("     - career intake --file <jd.txt>")
    print("     - career tailor   (when JD intake'd)")
    return 0


def cmd_tailor(args) -> int:
    """Tailor Master_Resume.md against an intaken JD."""
    from agents.tailor.agent import run_tailor

    result = run_tailor(
        company_slug=args.slug,
        top_k=args.top_k,
        drop_threshold=args.drop_threshold,
        skip_rewrite=args.skip_rewrite,
    )

    if not result.success:
        print("❌ Tailor failed.")
        for m in result.messages: print("   " + m)
        return 1

    print("✅ tailor complete")
    print(f"   run_id:           {result.run_id}")
    print(f"   slug:             {result.company_slug}")
    if result.tailored_resume_path:
        print(f"   tailored_resume:  {result.tailored_resume_path}")
    if result.job_analysis_path:
        print(f"   job_analysis:     {result.job_analysis_path}")
    print(f"   bullets:          {result.bullets_kept} kept, "
          f"{result.bullets_rewrit} rewritten, {result.bullets_dropped} dropped")
    if result.summary_replaced:
        print(f"   summary:          replaced (JD-tailored)")
    if result.cost_usd:
        print(f"   cost:             ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    print()
    print("   next steps:")
    print("     - review the tailored resume.md")
    print(f"     - career evaluate --slug {result.company_slug}   (ATS scoring loop)")
    print("     - cover-letter   (when ready)")
    return 0


def _auto_export_and_repack(slug: str, zip_path: str) -> None:
    """Convert resume + cover-letter to DOCX/PDF and repack them into the zip."""
    import subprocess
    import zipfile
    from pathlib import Path
    from runtime.kernel import load_kernel

    k = load_kernel(mint_run=False)
    app_dir = k.applications_dir() / slug
    docx_script = k.root / "bin" / "md_to_docx.py"
    pdf_script  = k.root / "bin" / "md_to_pdf.py"

    conversions = [
        (app_dir / "resume-tailored.md",  app_dir / "resume-tailored.docx",  docx_script),
        (app_dir / "resume-tailored.md",  app_dir / "resume-tailored.pdf",   pdf_script),
        (app_dir / "cover-letter.md",     app_dir / "cover-letter.docx",     docx_script),
        (app_dir / "cover-letter.md",     app_dir / "cover-letter.pdf",      pdf_script),
    ]
    converted: list[Path] = []
    for src_md, dst, script in conversions:
        if not src_md.is_file() or not script.is_file():
            continue
        proc = subprocess.run(
            [sys.executable, str(script)],
            input=json.dumps({"in": str(src_md), "out": str(dst)}),
            text=True, capture_output=True,
        )
        try:
            res = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
        except json.JSONDecodeError:
            res = {}
        if res.get("success") and dst.is_file():
            converted.append(dst)

    if not converted or not Path(zip_path).is_file():
        return

    # Repack: add the new files into the existing zip
    try:
        with zipfile.ZipFile(zip_path, "a", compression=zipfile.ZIP_DEFLATED) as zf:
            existing = set(zf.namelist())
            for f in converted:
                arcname = f.name
                if arcname not in existing:
                    zf.write(f, arcname)
                    print(f"   [+] packed {arcname} into zip")
    except Exception as e:
        print(f"   WARN auto-export repack failed: {e}")


def cmd_apply(args) -> int:
    """Full end-to-end apply pipeline: (intake →) tailor → evaluate → cover-letter → package."""
    from agents.apply.agent import run_apply

    jd_text: str | None = None
    if not args.slug:
        jd_text = _read_jd_text(args)
        if len(jd_text.strip()) < 50:
            print("ERROR: JD text is suspiciously short (<50 chars). Aborting.", file=sys.stderr)
            return 1

    result = run_apply(
        jd_text=jd_text,
        company_slug=args.slug,
        source=getattr(args, "source", "Unknown"),
        url=getattr(args, "url", None),
        no_cover_letter=args.no_cover_letter,
        no_package=args.no_package,
        skip_llm=args.skip_llm,
        max_eval_cycles=args.max_eval_cycles,
        force_intake=getattr(args, "force", False),
    )

    # Exit code map: 0=done, 1=error, 2=no-go, 3=eval-fail
    stage_exit = {"done": 0, "no-go": 2, "eval-fail": 3}
    exit_code = stage_exit.get(result.stage, 1)

    if result.stage == "no-go":
        print("⛔ No-Go — not worth applying (Hard Pass verdict).")
        for m in result.messages:
            print("   " + m)
        return exit_code

    if not result.success:
        print(f"❌ Apply failed at stage: {result.stage}")
        for m in result.messages:
            print("   " + m)
        return exit_code

    icon = {"PASS": "✅", "BORDERLINE": "🟡"}.get(result.verdict or "", "✅")
    print(f"{icon} apply complete  —  {result.verdict}  (ATS {result.ats_score}/100)")
    print(f"   run_id:           {result.run_id}")
    print(f"   slug:             {result.company_slug}")
    if result.job_analysis_path:
        print(f"   job_analysis:     {result.job_analysis_path}")
    if result.cover_letter_path:
        print(f"   cover_letter:     {result.cover_letter_path}")
    if result.zip_path:
        print(f"   zip:              {result.zip_path}")
    if result.cost_usd:
        print(f"   cost:             ${result.cost_usd:.4f}")

    # Auto-export DOCX + PDF after successful package
    if result.success and result.zip_path and result.company_slug:
        _auto_export_and_repack(result.company_slug, result.zip_path)

    if result.messages:
        print("   notes:")
        for m in result.messages:
            print("     - " + m)
    print()
    print("   next steps:")
    print("     - review cover-letter.md before submitting")
    print("     - career hr-review / red-team  (optional final polish)")
    if result.verdict in ("PASS", "BORDERLINE"):
        print()
        print(f"   TIP: run `career interview-prep --slug {result.company_slug}`"
              " to generate your interview cheat sheet.")
        print(f"   TIP: run `career follow-up --slug {result.company_slug}`"
              " to draft your follow-up message after submitting.")
    return exit_code


def cmd_evaluate(args) -> int:
    """ATS evaluation loop. Scores resume-tailored.md against the JD; on FAIL
    re-invokes the tailor agent with evaluator advice as guidance, up to
    --max-cycles."""
    from agents.evaluate.agent import run_evaluate

    result = run_evaluate(
        company_slug=args.slug,
        max_cycles=args.max_cycles,
        skip_llm=args.skip_llm,
        no_retailor=args.no_retailor,
    )

    if not result.success:
        print("❌ Evaluate failed.")
        for m in result.messages: print("   " + m)
        return 1

    icon = {"PASS": "✅", "BORDERLINE": "🟡", "FAIL": "❌"}.get(result.verdict or "", "?")
    print(f"{icon} evaluate complete  —  {result.verdict}  (score {result.score}/100)")
    print(f"   run_id:           {result.run_id}")
    print(f"   slug:             {result.company_slug}")
    print(f"   cycles:           {result.cycles}  (re-tailors: {result.retailor_count})")
    print(f"   deterministic:    {result.deterministic_score}/100")
    if result.semantic_score is not None:
        print(f"   semantic (LLM):   {result.semantic_score}/100")
    if result.ats_report_path:
        print(f"   ats_report:       {result.ats_report_path}")
    if result.job_analysis_path:
        print(f"   job_analysis:     {result.job_analysis_path}")
    if result.cost_usd:
        print(f"   cost:             ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    print()
    print("   next steps:")
    if result.verdict == "PASS":
        print("     - cover-letter   (when ready)")
        print("     - hr-review / red-team-audit  (final polish, optional)")
    elif result.verdict == "BORDERLINE":
        print("     - review ats-report.md for missing keywords")
        print("     - career tailor --slug … --top-k 12   (try wider rewrite scope)")
    else:
        print("     - review ats-report.md to see what's still missing")
        print("     - revisit your Master_Resume bullets — the gaps may be real")
    # Exit code: 0=PASS, 2=BORDERLINE, 3=FAIL — lets shell scripts gate on outcome.
    return {"PASS": 0, "BORDERLINE": 2, "FAIL": 3}.get(result.verdict or "", 1)


def cmd_doctor(args) -> int:
    import subprocess
    root = Path(__file__).parent

    # --- system health check ---
    p = root / "bin" / "health_check.py"
    proc = subprocess.run([sys.executable, str(p)], input="", text=True, capture_output=True)
    try:
        result = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        print("doctor: malformed output:", proc.stdout, proc.stderr, file=sys.stderr)
        return 2
    print(f"\nAI Career Companion — doctor")
    print(f"  {result.get('message')}")
    for c in result.get("data", {}).get("checks", []):
        icon = {"ok": "[+]", "warn": "[!]", "error": "[x]"}.get(c["status"], "?")
        print(f"  {icon} {c['name']:<24} {c['detail']}")

    # --- dependency check ---
    ep = root / "bin" / "env_setup.py"
    eproc = subprocess.run([sys.executable, str(ep)],
                           input=json.dumps({"auto_fix": False}),
                           text=True, capture_output=True)
    try:
        er = json.loads(eproc.stdout.strip())
    except json.JSONDecodeError:
        er = None
    if er:
        edata = er.get("data", {})
        missing = edata.get("missing_pip", [])
        guidance = edata.get("system_guidance", {})
        print(f"\n  dependencies — {er.get('message')}")
        for c in edata.get("checks", []):
            if c["status"] == "ok":
                continue
            icon = "[!]" if c["optional"] else "[x]"
            print(f"  {icon} {c['pip_name']:<24} {c['detail']}")
        for pkg, steps in guidance.items():
            print(f"\n  [!] {pkg} — system library missing:")
            for line in steps.splitlines():
                print(f"      {line}")
        fix = getattr(args, "fix", False)
        if missing and not fix:
            print(f"\n  Tip: run `career doctor --fix` to auto-install "
                  f"{len(missing)} missing package(s).")
        if fix and missing:
            print("\n  [>] Installing missing packages...")
            fproc = subprocess.run([sys.executable, str(ep)],
                                   input=json.dumps({"auto_fix": True}),
                                   text=True, capture_output=True)
            try:
                fr = json.loads(fproc.stdout.strip())
                for pkg in (fr.get("data", {}).get("installed") or []):
                    print(f"  [+] installed {pkg}")
                for err in (fr.get("data", {}).get("install_errors") or []):
                    print(f"  [x] install error: {err}")
            except json.JSONDecodeError:
                print("  [x] env_setup returned malformed output")

    return 0 if result.get("success") else 1


def cmd_audit(args) -> int:
    import subprocess
    p = Path(__file__).parent / "bin" / "vault_audit.py"
    proc = subprocess.run(
        [sys.executable, str(p)],
        input=json.dumps({"stale_days": args.stale_days}),
        text=True, capture_output=True,
    )
    try:
        result = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        print("audit: malformed output:", proc.stdout, proc.stderr, file=sys.stderr)
        return 2
    d = result.get("data", {})
    print(f"\nVault audit — {result.get('message')}")
    _print_section("orphans (folder w/o Job_Analysis.md)", _bullet_list(d.get("orphans", [])))
    _print_section("dupes (same company_slug)", _bullet_list(
        [f"{slug}: {paths}" for slug, paths in (d.get("dupes") or {}).items()]
    ))
    _print_section("stale (>= N days in Tailoring)", _bullet_list(
        [f"{x['path']} ({x['age_days']}d) — {x['status']}" for x in d.get("stale", [])]
    ))
    _print_section("follow-ups due", _bullet_list(
        [f"{x['company']} — due {x['follow_up_date']} (contact: {x.get('contact_person') or 'n/a'})"
         for x in d.get("follow_ups", [])]
    ))
    _print_section("dangling refs", _bullet_list(
        [f"{x['path']}: {x['issue']}" for x in d.get("dangling", [])]
    ))
    return 0


def cmd_lint(_args) -> int:
    import subprocess
    p = Path(__file__).parent / "bin" / "vault_lint.py"
    proc = subprocess.run([sys.executable, str(p)], input="", text=True, capture_output=True)
    try:
        result = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        print("lint: malformed output:", proc.stdout, proc.stderr, file=sys.stderr)
        return 2
    print(f"\n{result.get('message')}")
    issues = result.get("data", {}).get("issues", [])
    if not issues:
        print("  ✅ all Job_Analysis.md files validate.")
        return 0
    for it in issues:
        print(f"  ❌ {it['path']}")
        for e in it["errors"]:
            print(f"       - {e}")
    return 1


def cmd_migrate(args) -> int:
    import subprocess
    p = Path(__file__).parent / "bin" / "migrate_v0_to_v3.py"
    proc = subprocess.run(
        [sys.executable, str(p)],
        input=json.dumps({"apply": args.apply}),
        text=True, capture_output=True,
    )
    try:
        result = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        print("migrate: malformed output:", proc.stdout, proc.stderr, file=sys.stderr)
        return 2
    print(result.get("message"))
    for a in result.get("data", {}).get("actions", []):
        print(f"  [{a['result']}] {a['kind']:<9} {a['from']} -> {a['to']}")
    return 0


def cmd_tui(args) -> int:
    """Launch the Textual TUI dashboard."""
    try:
        from tui.app import run
    except ImportError as e:
        if "textual" in str(e).lower():
            print("[x] Textual not installed. Run: pip install textual")
        else:
            print(f"[x] TUI import error: {e}")
        return 1
    dark = not getattr(args, "light", False)
    run(dark=dark)
    return 0


def cmd_version(_args) -> int:
    from runtime import __version__
    from runtime.kernel import load_kernel
    k = load_kernel()
    print(f"{k.app.name} v{k.app.version} (runtime {__version__})")
    return 0


# ---------- setup wizard --------------------------------------------------
def _ask(prompt: str, default: str | None = None) -> str:
    if default:
        text = input(f"{prompt} [{default}]: ").strip()
        return text or default
    return input(f"{prompt}: ").strip()


def _ask_int(prompt: str, default: int) -> int:
    while True:
        raw = input(f"{prompt} [{default}]: ").strip()
        if not raw: return default
        try:    return int(raw.replace(",", "").replace("$", ""))
        except ValueError:
            print(f"   '{raw}' isn't a number — try again.")


def _ask_yes_no(prompt: str, default: bool = True) -> bool:
    suffix = "Y/n" if default else "y/N"
    while True:
        raw = input(f"{prompt} [{suffix}]: ").strip().lower()
        if not raw: return default
        if raw in ("y", "yes"): return True
        if raw in ("n", "no"):  return False
        print("   please answer y or n.")


def _pick_model_family(models_data: dict, current: str | None) -> str:
    """Render a numbered menu of families and return the chosen key."""
    families = models_data.get("families") or {}
    keys = sorted(families.keys())
    print("\nAvailable model families:")
    print("  (Tier 1 = cheap/fast extraction; Tier 2 = nuanced narrative)\n")
    for i, key in enumerate(keys, 1):
        fam = families[key]
        marker = "  ⭐" if key == "claude" else "    "
        cur = " (current)" if key == current else ""
        print(f"{marker}{i}. {key}{cur}")
        print(f"      {fam.get('description', '')}")
        print(f"      tier1={fam.get('tier1')}  tier2={fam.get('tier2')}")
    print()
    while True:
        raw = input(f"Pick a number 1-{len(keys)} (or family name) "
                    f"[{current or 'claude'}]: ").strip()
        if not raw:
            return current or "claude"
        if raw.isdigit():
            i = int(raw)
            if 1 <= i <= len(keys):
                return keys[i - 1]
        if raw in families:
            return raw
        print(f"   '{raw}' not a valid choice. Try again.")


def cmd_setup(args) -> int:
    """Interactive first-run wizard. Writes config/user.yaml atomically."""
    import yaml

    root = Path(__file__).parent
    user_path = root / "config" / "user.yaml"
    models_path = root / "config" / "models.yaml"

    user = yaml.safe_load(user_path.read_text(encoding="utf-8")) or {}
    models_data = yaml.safe_load(models_path.read_text(encoding="utf-8")) or {}

    if user.get("setup_complete") and not args.force:
        print("Setup is already complete.")
        print("  Run with `--force` to re-run, or `career config models` to "
              "change just the model family.")
        return 0

    print("\n" + "=" * 60)
    print("AI Career Companion — first-run setup")
    print("=" * 60)

    # --- dependency pre-check ---
    import subprocess as _sp
    ep = root / "bin" / "env_setup.py"
    eproc = _sp.run([sys.executable, str(ep)],
                    input=json.dumps({"auto_fix": False}),
                    text=True, capture_output=True)
    try:
        er = json.loads(eproc.stdout.strip())
    except json.JSONDecodeError:
        er = None
    if er:
        edata = er.get("data", {})
        missing = edata.get("missing_pip", [])
        guidance = edata.get("system_guidance", {})
        if missing or guidance:
            print(f"\n[!] Dependency check: {er.get('message')}")
            if missing:
                print(f"    Missing pip packages: {', '.join(missing)}")
                raw = input("    Install now? [Y/n] ").strip().lower()
                if raw in ("", "y", "yes"):
                    fproc = _sp.run([sys.executable, str(ep)],
                                    input=json.dumps({"auto_fix": True}),
                                    text=True, capture_output=True)
                    try:
                        fr = json.loads(fproc.stdout.strip())
                        for pkg in (fr.get("data", {}).get("installed") or []):
                            print(f"    [+] installed {pkg}")
                        for err in (fr.get("data", {}).get("install_errors") or []):
                            print(f"    [x] {err}")
                    except json.JSONDecodeError:
                        pass
            for pkg, steps in guidance.items():
                print(f"\n    [!] {pkg} needs a system library to render styled PDFs:")
                for line in steps.splitlines():
                    print(f"        {line}")
        else:
            print("\n[+] All dependencies OK")
    print()
    print("=" * 60)
    print("Press Enter to accept the default in [brackets].\n")

    # Identity
    identity = user.setdefault("identity", {})
    identity["name"]               = _ask("Your name",               identity.get("name") or "")
    identity["email"]              = _ask("Email",                   identity.get("email") or "")
    identity["location"]           = _ask("Location (city, state)",  identity.get("location") or "")
    identity["preferred_pronouns"] = _ask("Pronouns (optional)",     identity.get("preferred_pronouns") or "")

    # Career
    career = user.setdefault("career", {})
    career["current_title"]    = _ask("Current title", career.get("current_title") or "")
    career["experience_years"] = _ask_int("Years of experience", int(career.get("experience_years") or 10))
    career["persona"]          = _ask("Persona (Stabilizer / Builder / etc.)",
                                      career.get("persona") or "Stabilizer")
    targets = career.get("target_roles") or []
    targets_raw = _ask("Target roles (comma-separated)",
                       ", ".join(targets) if targets else "")
    career["target_roles"] = [t.strip() for t in targets_raw.split(",") if t.strip()]
    career["remote_pref"]  = _ask("Remote preference (any / remote / hybrid / onsite)",
                                  career.get("remote_pref") or "any")
    career["open_to_relocation"] = _ask_yes_no("Open to relocation?",
                                               bool(career.get("open_to_relocation")))

    # Salary
    salary = user.setdefault("salary", {})
    salary["floor"]      = _ask_int("Salary floor (hard pre-filter, USD)",
                                    int(salary.get("floor") or 110000))
    salary["aspiration"] = _ask_int("Salary aspiration (USD)",
                                    int(salary.get("aspiration") or 150000))
    salary.setdefault("currency", "USD")

    # Model family
    print("\n--- Model family ---")
    print("This decides which provider answers your LLM-tier skills (jd-keywords,")
    print("cover-letter, etc.). You can change this any time with:")
    print("    python career.py config models\n")
    current_family = (user.get("models") or {}).get("family") or ""
    chosen = _pick_model_family(models_data, current_family or models_data.get("active_family"))
    user.setdefault("models", {})["family"] = chosen if chosen != models_data.get("active_family") else ""

    # Confirmation
    print("\n--- Review ---")
    print(f"  name:          {identity['name']}")
    print(f"  location:      {identity['location']}")
    print(f"  current title: {career['current_title']}")
    print(f"  target roles:  {', '.join(career['target_roles']) or '(none)'}")
    print(f"  salary floor:  ${salary['floor']:,}")
    print(f"  salary asp.:   ${salary['aspiration']:,}")
    print(f"  model family:  {chosen}  (override='{user['models']['family']}')")
    if not _ask_yes_no("\nWrite these to config/user.yaml?", True):
        print("Aborted — nothing written.")
        return 1

    user["setup_complete"] = True
    _atomic_write_yaml(user_path, user)
    print(f"\n✅ wrote {user_path}")
    print("Next: `python career.py doctor` to verify everything resolves.")
    return 0


# ---------- config subcommands -------------------------------------------
def cmd_config_models(_args) -> int:
    """Re-run just the model family question."""
    import yaml
    root = Path(__file__).parent
    user_path = root / "config" / "user.yaml"
    models_path = root / "config" / "models.yaml"

    user = yaml.safe_load(user_path.read_text(encoding="utf-8")) or {}
    models_data = yaml.safe_load(models_path.read_text(encoding="utf-8")) or {}

    current = (user.get("models") or {}).get("family") or ""
    print("Pick a model family. Empty override = inherit models.yaml -> active_family"
          f" ({models_data.get('active_family')!r}).\n")
    chosen = _pick_model_family(models_data, current or models_data.get("active_family"))
    # Store empty string when user picks the catalog default — keeps user.yaml minimal.
    new_value = "" if chosen == models_data.get("active_family") else chosen
    user.setdefault("models", {})["family"] = new_value
    _atomic_write_yaml(user_path, user)
    print(f"\n✅ models.family = {new_value!r} written to {user_path.name}")
    if new_value:
        print(f"   active family resolves to: {chosen}")
    else:
        print(f"   inherits from models.yaml -> {models_data.get('active_family')}")
    return 0


def cmd_config_show(_args) -> int:
    """Print the resolved kernel config."""
    from runtime.kernel import load_kernel
    k = load_kernel()
    print(f"app:       {k.app.name} v{k.app.version}")
    print(f"root:      {k.root}")
    print(f"setup:     {k.user.setup_complete}")
    print(f"name:      {k.user.name!r}")
    print(f"salary:    floor=${k.user.salary_floor:,}")
    print(f"models:")
    print(f"  user override: {k.user.model_family!r}")
    print(f"  active family: {k.models.active_family}")
    print(f"  available:     {', '.join(k.models.family_names())}")
    print(f"  tier1:         {k.models.tier_default('tier1')}")
    print(f"  tier2:         {k.models.tier_default('tier2')}")
    return 0


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def cmd_outcome(args) -> int:
    """Record a natural-language outcome update for an application."""
    from agents.outcome.agent import run_outcome
    result = run_outcome(
        company_slug=args.slug,
        outcome_message=args.message,
    )
    if not result.success:
        print("FAIL: Outcome failed.")
        for m in result.messages: print("   " + m)
        return 1
    print("OK  outcome recorded")
    print(f"   run_id:     {result.run_id}")
    print(f"   slug:       {result.company_slug}")
    if result.new_status:
        print(f"   new status: {result.new_status}  (confidence: {result.confidence})")
    if result.interview_date:
        print(f"   interview:  {result.interview_date}")
    if result.follow_up_date:
        print(f"   follow-up:  {result.follow_up_date}")
    if result.cost_usd:
        print(f"   cost:       ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    if result.suggest_interview_prep:
        print()
        print(f"   TIP: run `career interview-prep --slug {result.company_slug}` "
              "to generate your cheat sheet.")
    return 0


def cmd_funnel(_args) -> int:
    """Aggregate the pipeline and write vault/300-Applications/_funnel.md."""
    from agents.funnel.agent import run_funnel
    result = run_funnel()
    if not result.success:
        print("FAIL: Funnel failed.")
        for m in result.messages: print("   " + m)
        return 1
    health_icon = {"strong": "[++]", "adequate": "[+]", "thin": "[!]", "stalled": "[!!]"}.get(
        result.pipeline_health or "", "[?]")
    print(f"{health_icon} funnel complete  --  {result.pipeline_health}")
    print(f"   run_id:       {result.run_id}")
    print(f"   apps:         {result.application_count}")
    if result.top_priority:
        print(f"   top priority: {result.top_priority}")
    if result.funnel_path:
        print(f"   funnel doc:   {result.funnel_path}")
    if result.cost_usd:
        print(f"   cost:         ${result.cost_usd:.4f}")
    if result.action_items:
        print()
        print("   Actions:")
        urgency_tag = {"today": "[TODAY]", "this-week": "[WEEK]", "next-week": "[NEXT]"}
        for item in result.action_items:
            tag = urgency_tag.get(item.get("urgency", ""), "[?]")
            print(f"     {tag} [{item.get('slug')}] {item.get('action')}")
    return 0


def cmd_director(args) -> int:
    """Run the strategic director review: funnel + Tier-2 synthesis brief."""
    from agents.director.agent import run_director
    result = run_director(save_brief=args.save)
    if not result.success:
        print("FAIL: Director failed.")
        for m in result.messages: print("   " + m)
        return 1
    health_tag = {"strong": "[++]", "adequate": "[+]", "thin": "[!]", "stalled": "[!!]"}.get(
        result.pipeline_health or "", "[?]")
    print(f"{health_tag} Director brief  --  pipeline: {result.pipeline_health}")
    if result.top_priority:
        print(f"   top priority: {result.top_priority}")
    if result.cost_usd:
        print(f"   cost:         ${result.cost_usd:.4f}")
    if result.brief_path:
        print(f"   saved to:     {result.brief_path}")
    print()
    print("=" * 60)
    print(result.brief_text)
    print("=" * 60)
    return 0


def cmd_research(args) -> int:
    """Fetch web content + LLM analysis -> Company_Research.md."""
    from agents.research.agent import run_research
    result = run_research(
        company_slug=args.slug,
        url=args.url,
        skip_fetch=args.skip_fetch,
    )
    if not result.success:
        print("FAIL: Research failed.")
        for m in result.messages: print("   " + m)
        return 1
    signal_tag = {"Positive": "[+]", "Mixed": "[~]", "Caution": "[!]", "Red Flag": "[!!]"}.get(
        result.culture_signal or "", "[?]")
    print(f"{signal_tag} research complete")
    print(f"   run_id:         {result.run_id}")
    print(f"   slug:           {result.company_slug}")
    print(f"   culture signal: {result.culture_signal}")
    print(f"   layoff risk:    {result.layoff_risk}")
    if result.research_path:
        print(f"   research doc:   {result.research_path}")
    if result.cost_usd:
        print(f"   cost:           ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    if result.culture_signal == "Red Flag":
        print()
        print("   WARNING: RED FLAG detected -- review Company_Research.md before proceeding.")
    return 0



def cmd_hr_review(args) -> int:
    """Run three-persona HR panel review on a tailored resume."""
    from agents.hr_review.agent import run_hr_review
    result = run_hr_review(company_slug=args.slug)
    if not result.success:
        print("FAIL: HR Review failed.")
        for m in result.messages: print("   " + m)
        return 1
    verdict_tag = {
        "submit": "[++]",
        "fix":    "[!]",
        "rework": "[!!]",
    }.get(result.overall_verdict or "", "[?]")
    print(f"{verdict_tag} hr-review complete  --  {result.overall_verdict}")
    print(f"   run_id:      {result.run_id}")
    print(f"   slug:        {result.company_slug}")
    print(f"   recruiter:   {result.recruiter_verdict}")
    print(f"   manager:     {result.manager_verdict}")
    print(f"   vp:          {result.vp_verdict}")
    if result.action_count:
        print(f"   actions:     {result.action_count} item(s) to fix")
    if result.differentiator:
        print()
        print(f"   Differentiator: {result.differentiator}")
    if result.review_path:
        print(f"   report:      {result.review_path}")
    if result.cost_usd:
        print(f"   cost:        ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    if result.overall_verdict == "fix":
        print()
        print(f"   TIP: route action items to `career tailor --slug {result.company_slug}` with specific fixes.")
    elif result.overall_verdict == "rework":
        print()
        print("   [!!] REWORK NEEDED: multiple personas flagged serious issues. Pause before applying.")
    return 0


def cmd_red_team(args) -> int:
    """Run FORCE adversarial audit (red team) on a tailored resume."""
    from agents.red_team_audit.agent import run_red_team
    result = run_red_team(company_slug=args.slug)
    if not result.success:
        print("FAIL: Red Team Audit failed.")
        for m in result.messages: print("   " + m)
        return 1
    score = result.trust_score or 0
    if score >= 80:
        trust_tag = "[++]"
        trust_label = "SUBMIT"
    elif score >= 60:
        trust_tag = "[!]"
        trust_label = "FIX FIRST"
    else:
        trust_tag = "[!!]"
        trust_label = "REWORK"
    filled = round(score / 10)
    bar = "[" + "#" * filled + "-" * (10 - filled) + "]"
    print(f"{trust_tag} red-team complete  --  {result.verdict} ({trust_label})")
    print(f"   run_id:       {result.run_id}")
    print(f"   slug:         {result.company_slug}")
    print(f"   verdict:      {result.verdict}")
    print(f"   trust score:  {bar} {score}/100")
    print(f"   failures:     {result.failure_count}")
    print(f"   fixes needed: {result.mandatory_fix_count}")
    if result.report_path:
        print(f"   report:       {result.report_path}")
    if result.cost_usd:
        print(f"   cost:         ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    if score < 80:
        print()
        print(f"   Review red-team-report.md for specific failure points and mandatory fixes.")
    return 0



def cmd_interview_prep(args) -> int:
    """Generate interview cheat sheet for a slug."""
    from agents.interview_prep.agent import run_interview_prep
    result = run_interview_prep(company_slug=args.slug)
    if not result.success:
        print("FAIL: Interview prep failed.")
        for m in result.messages: print("   " + m)
        return 1
    print(f"[+] interview-prep complete")
    print(f"   run_id:    {result.run_id}")
    print(f"   slug:      {result.company_slug}")
    print(f"   questions: {result.question_count}")
    print(f"   stories:   {result.story_count}")
    if result.prep_path:
        print(f"   cheat sheet: {result.prep_path}")
    if result.cost_usd:
        print(f"   cost:      ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    return 0



def cmd_follow_up_list(_args) -> int:
    """List all applications with pending or overdue follow-ups."""
    import datetime as _dt
    import re
    import yaml
    from pathlib import Path
    from runtime.kernel import load_kernel

    k = load_kernel(mint_run=False)
    apps_dir = k.applications_dir()
    today = _dt.date.today()
    _FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)

    def _read_fm(p):
        try:
            text = p.read_text(encoding="utf-8")
        except OSError:
            return {}
        m = _FM_RE.match(text)
        if not m:
            return {}
        try:
            return yaml.safe_load(m.group(1)) or {}
        except Exception:
            return {}

    rows = []
    for slug_dir in sorted(apps_dir.iterdir()):
        if not slug_dir.is_dir() or slug_dir.name.startswith("_"):
            continue
        ja = slug_dir / "Job_Analysis.md"
        if not ja.is_file():
            continue
        fm = _read_fm(ja)
        fu_raw = fm.get("follow_up_date")
        if not fu_raw:
            continue
        try:
            fu_date = _dt.date.fromisoformat(str(fu_raw)[:10])
        except (ValueError, TypeError):
            continue
        sent = bool(fm.get("follow_up_sent"))
        days = (today - fu_date).days
        overdue = fu_date <= today and not sent
        rows.append({
            "slug":    slug_dir.name,
            "company": fm.get("company") or slug_dir.name,
            "status":  fm.get("status") or "—",
            "due":     str(fu_raw)[:10],
            "days":    days,
            "sent":    sent,
            "overdue": overdue,
        })

    if not rows:
        print("   no follow-up dates set on any application")
        print("   run `career follow-up --slug <slug>` to generate one")
        return 0

    # Sort: overdue first, then by due date
    rows.sort(key=lambda r: (not r["overdue"], r["due"]))

    overdue_count = sum(1 for r in rows if r["overdue"])
    sent_count    = sum(1 for r in rows if r["sent"])
    print(f"Follow-ups  ({len(rows)} total · {overdue_count} due · {sent_count} sent)")
    print()
    col = "{:<30} {:<12} {:<10} {:<8} {}"
    print(col.format("Company", "Due", "Days", "Sent", "Status"))
    print("-" * 80)
    for r in rows:
        days_str = f"+{r['days']}d" if r["days"] >= 0 else f"{r['days']}d"
        sent_tag  = "[SENT]" if r["sent"] else ("[DUE]" if r["overdue"] else "      ")
        print(col.format(r["company"][:30], r["due"], days_str, sent_tag, r["status"]))
    print()
    if overdue_count:
        print("Commands:")
        for r in rows:
            if r["overdue"]:
                print(f"   career follow-up --slug {r['slug']}")
        print()
    return 0


def cmd_follow_up(args) -> int:
    """Generate a context-aware follow-up message, or mark one as sent."""
    # --list path: show all pending follow-ups
    if getattr(args, "list_mode", False):
        return cmd_follow_up_list(args)
    # require --slug for all non-list paths
    if not getattr(args, "slug", None):
        print("FAIL: --slug is required (or use --list to see all pending follow-ups)")
        return 1
    # --mark-sent path: write follow_up_sent:true without regenerating
    if getattr(args, "mark_sent", False):
        import datetime as _dt
        import yaml
        from pathlib import Path
        from runtime.kernel import load_kernel
        from agents._runner import run_script
        k = load_kernel(mint_run=True)
        app_dir = k.applications_dir() / args.slug
        ja_path = app_dir / "Job_Analysis.md"
        if not ja_path.is_file():
            print(f"FAIL: Job_Analysis.md not found for slug '{args.slug}'")
            return 1
        today = _dt.date.today().isoformat()
        updates = {
            "follow_up_sent": True,
            "follow_up_sent_date": today,
        }
        fm_res, _env = run_script(
            k, script="frontmatter_set",
            payload={"path": str(ja_path), "updates": updates},
            skill_name="frontmatter-set", step=1, agent="follow-up",
        )
        if fm_res.get("success"):
            print(f"[+] marked as sent  --  {args.slug}")
            print(f"   sent_date:   {today}")
            print(f"   slug:        {args.slug}")
            print()
            print("   follow_up_sent: true written to Job_Analysis.md")
            print("   Run `career funnel` to refresh the funnel view.")
        else:
            print(f"WARN: frontmatter-set failed: {fm_res.get('message')}")
        return 0

    # normal path: generate follow-up message
    from agents.follow_up.agent import run_follow_up
    result = run_follow_up(company_slug=args.slug)
    if not result.success:
        print("FAIL: Follow-up generation failed.")
        for m in result.messages: print("   " + m)
        return 1
    channel_tag = {"email": "[EMAIL]", "linkedin": "[LI]", "phone": "[PHONE]"}.get(
        result.best_channel or "", "[?]")
    print(f"[+] follow-up ready  --  {result.template_name}")
    print(f"   run_id:      {result.run_id}")
    print(f"   slug:        {result.company_slug}")
    print(f"   channel:     {channel_tag} {result.best_channel}")
    print(f"   send by:     {result.send_by_date}")
    if result.next_follow_up_date:
        print(f"   next check:  {result.next_follow_up_date}")
    if result.follow_up_path:
        print(f"   message:     {result.follow_up_path}")
    if result.cost_usd:
        print(f"   cost:        ${result.cost_usd:.4f}")
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    print()
    print("   Open follow-up.md, personalize if needed, then copy/send.")
    print(f"   Once sent, run: career follow-up --mark-sent --slug {result.company_slug}")
    return 0


def cmd_status(args) -> int:
    """Print a compact status dashboard for one application slug, or --all for table."""
    import datetime as _dt
    import re
    import yaml
    from pathlib import Path
    from runtime.kernel import load_kernel

    k = load_kernel(mint_run=False)

    # ── --all mode: summary table across every slug ─────────────────────────
    if getattr(args, "all_slugs", False):
        apps_dir = k.applications_dir()
        _FM_RE2  = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
        rows = []
        for slug_dir in sorted(apps_dir.iterdir()):
            if not slug_dir.is_dir():
                continue
            ja = slug_dir / "Job_Analysis.md"
            if not ja.is_file():
                continue
            try:
                text = ja.read_text(encoding="utf-8")
                m2   = _FM_RE2.match(text)
                fm2  = yaml.safe_load(m2.group(1)) if m2 else {}
            except Exception:
                fm2 = {}
            rows.append({
                "slug":    slug_dir.name,
                "company": (fm2.get("company") or slug_dir.name)[:24],
                "role":    (fm2.get("role")    or "—")[:20],
                "status":  fm2.get("status") or "—",
                "ats":     fm2.get("ats_score"),
                "hr":      (fm2.get("hr_verdict") or "—")[:8],
                "trust":   fm2.get("red_team_trust_score"),
                "applied": str(fm2.get("applied_date") or "—"),
                "followup":str(fm2.get("follow_up_date") or "—"),
                "fu_sent": bool(fm2.get("follow_up_sent", False)),
            })

        HDR = "{:<34}  {:<24}  {:<20}  {:>6}  {:>6}  {:>8}  {:>10}  {:>12}"
        print()
        print(HDR.format("Slug", "Company", "Role", "ATS", "Trust", "HR", "Applied", "Follow-up"))
        print("-" * 120)
        for r in rows:
            ats_s   = f"{r['ats']:.1f}" if r["ats"] else "—"
            trust_s = str(r["trust"]) if r["trust"] else "—"
            fu_tag  = "[sent]" if r["fu_sent"] else ""
            fu_s    = f"{r['followup']} {fu_tag}".strip()
            print(HDR.format(
                r["slug"][:33], r["company"], r["role"],
                ats_s, trust_s, r["hr"],
                r["applied"], fu_s[:12],
            ))
        print()
        print(f"  {len(rows)} applications.  Run [career status --slug <slug>] for full detail.")
        print()
        return 0

    # ── single-slug mode ─────────────────────────────────────────────────────
    if not args.slug:
        print("FAIL: provide --slug <slug> or --all")
        return 1
    app_dir = k.applications_dir() / args.slug
    if not app_dir.is_dir():
        print(f"FAIL: no application folder found for slug '{args.slug}'")
        return 1

    ja = app_dir / "Job_Analysis.md"
    if not ja.is_file():
        print(f"FAIL: Job_Analysis.md missing for '{args.slug}'")
        return 1

    _FM_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
    text = ja.read_text(encoding="utf-8")
    m = _FM_RE.match(text)
    fm = {}
    if m:
        try:
            fm = yaml.safe_load(m.group(1)) or {}
        except Exception:
            pass

    # File inventory
    expected = {
        "JD.md":               "JD",
        "resume-tailored.md":  "Resume (MD)",
        "resume-tailored.docx":"Resume (DOCX)",
        "resume-tailored.pdf": "Resume (PDF)",
        "cover-letter.md":     "Cover Letter (MD)",
        "cover-letter.docx":   "Cover Letter (DOCX)",
        "cover-letter.pdf":    "Cover Letter (PDF)",
        "ats-report.md":       "ATS Report",
        "hr-review.md":        "HR Review",
        "red-team-report.md":  "Red Team Report",
        "interview-prep.md":   "Interview Prep",
        "follow-up.md":        "Follow-Up Draft",
    }
    present   = {k: (app_dir / k).is_file() for k in expected}
    zip_files = list(app_dir.glob("*.zip"))

    today = _dt.date.today()

    print(f"\n[STATUS] {fm.get('company', args.slug)} — {fm.get('role', '')} ({args.slug})")
    print("=" * 70)

    # Core fields — plain label: value format ([ ] reserved for file checklist below)
    def _field(label, value, warn=False):
        warn_tag = "  [!]" if warn else ""
        print(f"  {label:<26}  {value}{warn_tag}")

    _field("Status",         fm.get("status") or "—")
    _field("ATS Score",      f"{fm.get('ats_score') or '—'} ({fm.get('ats_verdict') or '—'})")
    _field("Match Score",    str(fm.get("match_score") or "—"))
    _field("HR Verdict",     fm.get("hr_verdict") or "—")
    _field("Red Team",       f"{fm.get('red_team_verdict') or '—'} "
                             f"(trust={fm.get('red_team_trust_score') or '—'})")
    _field("Applied Date",   str(fm.get("applied_date") or "—"),
           warn=not fm.get("applied_date") and fm.get("status") == "🔵 Applied")
    _field("Follow-up Due",  str(fm.get("follow_up_date") or "—"))
    _field("Follow-up Sent", str(fm.get("follow_up_sent") or False))
    _field("Interview Date", str(fm.get("interview_date") or "—"))
    _field("Interview Ready",str(fm.get("interview_ready") or False))

    print()
    print("  Files:")
    for fname, label in expected.items():
        tick = "[x]" if present[fname] else "[ ]"
        print(f"    {tick} {label}")
    if zip_files:
        for z in zip_files:
            print(f"    [z] {z.name}  ({z.stat().st_size // 1024}KB)")

    # Next action suggestion
    status = fm.get("status") or ""
    print()
    print("  Next action:")
    suggestions = {
        "📋 Intake Complete": f"career apply --slug {args.slug}",
        "📝 Tailored":        f"career evaluate --slug {args.slug}",
        "🎯 Evaluated":       f"career apply --slug {args.slug}",
        "📦 Ready to Apply":  f"career hr-review --slug {args.slug}  (then submit)",
        "🔵 Applied":         f"career follow-up --slug {args.slug}  (if not sent)",
        "👤 Phone Screen":    f"career interview-prep --slug {args.slug}",
        "🔴 Interview":       f"career interview-prep --slug {args.slug}  (refresh)",
        "🤝 Offer":           f"career outcome --slug {args.slug} '<negotiation notes>'",
        "✅ Accepted":        "(complete)",
        "❌ Rejected":        f"career follow-up --slug {args.slug}  (after-rejection)",
    }
    print(f"    {suggestions.get(status, 'career funnel  (check pipeline)')}") 
    print()
    return 0


def cmd_export(args) -> int:
    """Export resume-tailored.md and/or cover-letter.md to .docx for a slug."""
    import subprocess
    import sys
    import json
    from pathlib import Path
    from runtime.kernel import load_kernel

    k = load_kernel(mint_run=False)
    app_dir = k.applications_dir() / args.slug
    if not app_dir.is_dir():
        print(f"FAIL: application folder not found for slug '{args.slug}'")
        return 1

    script = k.root / "bin" / "md_to_docx.py"
    if not script.is_file():
        print("FAIL: bin/md_to_docx.py not found")
        return 1

    export_resume = args.resume or (not args.cover_letter)   # default: export both
    export_cover  = args.cover_letter or (not args.resume)

    pdf_script = k.root / "bin" / "md_to_pdf.py"

    files = []
    if export_resume:
        files.append((app_dir / "resume-tailored.md",  app_dir / "resume-tailored.docx",
                       script, "resume"))
        if getattr(args, "pdf", False):
            files.append((app_dir / "resume-tailored.md",  app_dir / "resume-tailored.pdf",
                           pdf_script, "resume"))
    if export_cover:
        files.append((app_dir / "cover-letter.md",     app_dir / "cover-letter.docx",
                       script, "cover_letter"))
        if getattr(args, "pdf", False):
            files.append((app_dir / "cover-letter.md",     app_dir / "cover-letter.pdf",
                           pdf_script, "cover_letter"))

    rc = 0
    for src_md, dst_out, conv_script, doc_type in files:
        if not src_md.is_file():
            print(f"   SKIP {src_md.name} — not found")
            continue
        payload = json.dumps({"in": str(src_md), "out": str(dst_out), "title": ""})
        proc = subprocess.run(
            [sys.executable, str(conv_script)],
            input=payload, text=True, capture_output=True,
        )
        try:
            res = json.loads(proc.stdout.strip()) if proc.stdout.strip() else {}
        except json.JSONDecodeError:
            res = {"success": False, "message": proc.stdout or proc.stderr}
        if res.get("success"):
            size = res.get("data", {}).get("bytes") or dst_out.stat().st_size
            engine = res.get("data", {}).get("engine", "")
            engine_tag = f" [{engine}]" if engine else ""
            pages = res.get("data", {}).get("pages_estimate")
            pages_tag = f" ~{pages}p" if pages else ""
            for w in res.get("warnings") or []:
                print(f"   WARN {w}")
            print(f"   [+] {dst_out.name}  ({size} bytes{engine_tag}{pages_tag})")
        else:
            print(f"   FAIL {src_md.name} -> {dst_out.name}: {res.get('message')}")
            rc = 1

    if rc == 0:
        print(f"[+] export complete  --  {args.slug}")
    return rc


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="career",
        description="AI Career Companion v3 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            examples:
              career setup                        # first-run wizard
              career config models                # change model family
              career config show                  # show resolved config
              career intake --file ./jd.txt --source LinkedIn
              career intake --file ./jd.txt --skip-llm    # deterministic-only
              career tailor --slug acme-corp
              career evaluate --slug acme-corp            # ATS loop, up to 3 cycles
              career evaluate --slug acme-corp --no-retailor  # eval once, no loop
              career apply --slug acme-corp               # full pipeline on existing intake
              career apply --file ./jd.txt --source LinkedIn  # full pipeline from raw JD
              career apply --slug acme-corp --no-cover-letter --skip-llm
              career outcome --slug acme-corp "got phone screen Tuesday 2pm"
              career research --slug acme-corp --url https://acmefcu.org
              career funnel
              career director --save
              career doctor
              career audit --stale-days 21
              career lint
              career migrate                      # dry-run
              career migrate --apply              # actually move files
        """),
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    p_intake = sub.add_parser("intake", help="pasted JD -> Application folder")
    g = p_intake.add_mutually_exclusive_group()
    g.add_argument("--file", help="path to a JD text file")
    g.add_argument("--text", help="JD as a literal string")
    p_intake.add_argument("--source", default="Unknown",
                          choices=["LinkedIn", "Indeed", "JobRight", "Recruiter",
                                   "Direct", "Referral", "Other", "Unknown"])
    p_intake.add_argument("--url",     default=None)
    p_intake.add_argument("--contact", default=None, help="recruiter/contact person")
    p_intake.add_argument("--force",   action="store_true",
                          help="bypass salary gate")
    p_intake.add_argument("--skip-llm", action="store_true",
                          help="skip jd-keywords/skills-check (deterministic only)")
    p_intake.set_defaults(fn=cmd_intake)

    p_import = sub.add_parser("import", help="resume file -> vault/200-Profile/")
    p_import.add_argument("--file", required=True,
                          help="path to resume (.md / .txt / .docx / .pdf)")
    p_import.add_argument("--skip-llm", action="store_true",
                          help="read-only: parse the file but skip normalize-resume")
    p_import.add_argument("--overwrite", action="store_true", default=True,
                          help="overwrite existing Master_Resume.md (default: true)")
    p_import.add_argument("--no-overwrite", dest="overwrite", action="store_false",
                          help="refuse to overwrite an existing Master_Resume.md")
    p_import.set_defaults(fn=cmd_import)


    p_apply = sub.add_parser("apply",
                             help="full pipeline: (intake →) tailor → evaluate → cover-letter → package")
    apply_jd_grp = p_apply.add_mutually_exclusive_group()
    apply_jd_grp.add_argument("--slug",  default=None,
                              help="company_slug of an already-intaken application (skips intake)")
    apply_jd_grp.add_argument("--file",  default=None, help="path to a raw JD text file (runs intake)")
    apply_jd_grp.add_argument("--text",  default=None, help="raw JD as literal string (runs intake)")
    p_apply.add_argument("--source", default="Unknown",
                         choices=["LinkedIn", "Indeed", "JobRight", "Recruiter",
                                  "Direct", "Referral", "Other", "Unknown"])
    p_apply.add_argument("--url", default=None, help="JD URL (stored in Job_Analysis)")
    p_apply.add_argument("--no-cover-letter", action="store_true",
                         help="skip the cover-letter-write step")
    p_apply.add_argument("--no-package", action="store_true",
                         help="skip the package-application zip step")
    p_apply.add_argument("--skip-llm", action="store_true",
                         help="propagate --skip-llm to intake and evaluate (deterministic only)")
    p_apply.add_argument("--max-eval-cycles", type=int, default=3,
                         help="max evaluate->tailor cycles (default: 3)")
    p_apply.add_argument("--force", action="store_true", help="bypass salary gate in intake")
    p_apply.set_defaults(fn=cmd_apply)

    p_tailor = sub.add_parser("tailor", help="tailor Master_Resume against an intaken JD")
    p_tailor.add_argument("--slug", required=True,
                          help="company_slug (folder under vault/300-Applications/)")
    p_tailor.add_argument("--top-k", type=int, default=8,
                          help="number of top-ranked bullets sent to bullet-rewrite (default: 8)")
    p_tailor.add_argument("--drop-threshold", type=float, default=0.30,
                          help="bullets scoring below this in bullet-rank are dropped (default: 0.30)")
    p_tailor.add_argument("--skip-rewrite", action="store_true",
                          help="run bullet-rank only; skip Tier 2 rewrites")
    p_tailor.set_defaults(fn=cmd_tailor)

    p_evaluate = sub.add_parser("evaluate",
                                help="ATS scoring loop (Tier-0 keyword + Tier-1 LLM)")
    p_evaluate.add_argument("--slug", required=True,
                            help="company_slug (folder under vault/300-Applications/)")
    p_evaluate.add_argument("--max-cycles", type=int, default=3,
                            help="max evaluate->tailor cycles before stopping (default: 3)")
    p_evaluate.add_argument("--skip-llm", action="store_true",
                            help="skip the Tier-1 ats-score LLM pass (deterministic only)")
    p_evaluate.add_argument("--no-retailor", action="store_true",
                            help="evaluate once and stop -- never re-invoke tailor on FAIL")
    p_evaluate.set_defaults(fn=cmd_evaluate)

    p_outcome = sub.add_parser("outcome", help="record NL outcome (phone screen, rejection, offer, etc.)")
    p_outcome.add_argument("--slug", required=True,
                           help="company_slug (folder under vault/300-Applications/)")
    p_outcome.add_argument("message", help="natural-language outcome, e.g. 'got phone screen Tuesday 2pm'")
    p_outcome.set_defaults(fn=cmd_outcome)

    p_funnel = sub.add_parser("funnel", help="aggregate pipeline -> _funnel.md")
    p_funnel.set_defaults(fn=cmd_funnel)

    p_director = sub.add_parser("director", help="strategic pipeline review (funnel + Tier-2 brief)")
    p_director.add_argument("--save", action="store_true",
                            help="save the brief to vault/300-Applications/director-brief.md")
    p_director.set_defaults(fn=cmd_director)

    p_research = sub.add_parser("research", help="company research dossier -> Company_Research.md")
    p_research.add_argument("--slug", required=True,
                            help="company_slug (folder under vault/300-Applications/)")
    p_research.add_argument("--url", default=None,
                            help="company homepage or Glassdoor URL to fetch")
    p_research.add_argument("--skip-fetch", action="store_true",
                            help="skip web fetch; use JD context only")
    p_research.set_defaults(fn=cmd_research)

    p_hr_review = sub.add_parser("hr-review",
                                 help="three-persona panel review of tailored resume")
    p_hr_review.add_argument("--slug", required=True,
                             help="company_slug (folder under vault/300-Applications/)")
    p_hr_review.set_defaults(fn=cmd_hr_review)

    p_red_team = sub.add_parser("red-team",
                                help="FORCE adversarial audit of tailored resume")
    p_red_team.add_argument("--slug", required=True,
                            help="company_slug (folder under vault/300-Applications/)")
    p_red_team.set_defaults(fn=cmd_red_team)

    p_interview_prep = sub.add_parser("interview-prep",
                                      help="generate interview cheat sheet")
    p_interview_prep.add_argument("--slug", required=True,
                                  help="company_slug (folder under vault/300-Applications/)")
    p_interview_prep.set_defaults(fn=cmd_interview_prep)

    p_follow_up = sub.add_parser("follow-up",
                                 help="generate context-aware follow-up message")
    p_follow_up.add_argument("--slug",
                             help="company_slug (folder under vault/300-Applications/)")
    p_follow_up.add_argument("--mark-sent", action="store_true", dest="mark_sent",
                             help="mark the follow-up as sent (sets follow_up_sent:true in frontmatter)")
    p_follow_up.add_argument("--list", action="store_true", dest="list_mode",
                             help="list all applications with pending follow-up dates")
    p_follow_up.set_defaults(fn=cmd_follow_up)

    p_status = sub.add_parser("status", help="per-slug dashboard, or --all for full table")
    p_status.add_argument("--slug", default=None,
                          help="company_slug (folder under vault/300-Applications/)")
    p_status.add_argument("--all", dest="all_slugs", action="store_true",
                          help="print summary table for all slugs")
    p_status.set_defaults(fn=cmd_status)

    p_export = sub.add_parser("export", help="export resume/cover-letter to .docx")
    p_export.add_argument("--slug", required=True,
                          help="company_slug (folder under vault/300-Applications/)")
    p_export.add_argument("--resume", action="store_true",
                          help="export resume-tailored.md only")
    p_export.add_argument("--cover-letter", action="store_true", dest="cover_letter",
                          help="export cover-letter.md only")
    p_export.add_argument("--pdf", action="store_true",
                          help="also export PDF alongside DOCX")
    p_export.set_defaults(fn=cmd_export)

    p_tui = sub.add_parser("tui", help="launch the TUI dashboard")
    p_tui.add_argument("--light", action="store_true", help="use light theme")
    p_tui.set_defaults(fn=cmd_tui)

    p_doctor = sub.add_parser("doctor", help="self-diagnostic")
    p_doctor.add_argument("--fix", action="store_true", help="auto-install missing pip packages")
    p_doctor.set_defaults(fn=cmd_doctor)

    p_audit = sub.add_parser("audit", help="vault drift audit")
    p_audit.add_argument("--stale-days", type=int, default=14)
    p_audit.set_defaults(fn=cmd_audit)

    p_lint = sub.add_parser("lint", help="validate Job_Analysis frontmatter")
    p_lint.set_defaults(fn=cmd_lint)

    p_migrate = sub.add_parser("migrate", help="map v0 tree -> v3 vault")
    p_migrate.add_argument("--apply", action="store_true",
                           help="actually move files (default is dry-run)")
    p_migrate.set_defaults(fn=cmd_migrate)

    p_version = sub.add_parser("version", help="print version")
    p_version.set_defaults(fn=cmd_version)

    p_setup = sub.add_parser("setup", help="interactive first-run wizard")
    p_setup.add_argument("--force", action="store_true",
                         help="re-run even if setup_complete=true")
    p_setup.set_defaults(fn=cmd_setup)

    p_config = sub.add_parser("config", help="config sub-tools")
    csub = p_config.add_subparsers(dest="config_cmd", required=True)
    p_cm = csub.add_parser("models", help="re-run the model family question")
    p_cm.set_defaults(fn=cmd_config_models)
    p_cs = csub.add_parser("show", help="print resolved kernel config")
    p_cs.set_defaults(fn=cmd_config_show)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
