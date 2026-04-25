#!/usr/bin/env python3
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


def cmd_doctor(_args) -> int:
    import subprocess
    p = Path(__file__).parent / "bin" / "health_check.py"
    proc = subprocess.run([sys.executable, str(p)], input="", text=True, capture_output=True)
    try:
        result = json.loads(proc.stdout.strip())
    except json.JSONDecodeError:
        print("doctor: malformed output:", proc.stdout, proc.stderr, file=sys.stderr)
        return 2
    print(f"\nAI Career Companion — doctor")
    print(f"  {result.get('message')}")
    for c in result.get("data", {}).get("checks", []):
        icon = {"ok": "✅", "warn": "⚠️ ", "error": "❌"}.get(c["status"], "?")
        print(f"  {icon} {c['name']:<24} {c['detail']}")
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

    p_doctor = sub.add_parser("doctor", help="self-diagnostic")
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
