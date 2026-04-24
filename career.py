#!/usr/bin/env python3
"""career — top-level CLI for AI Career Companion v3.

Subcommands (round 1):
  intake          Pasted JD -> Application folder
  doctor          Self-diagnostic
  audit           Vault drift audit (orphans, stale, follow-ups)
  lint            Validate Job_Analysis frontmatter against schema
  migrate         Map v0 tree onto v3 vault (dry-run by default)
  version         Print version
  setup           (stub for round 2 — opens user.yaml in $EDITOR)

Run `python career.py <cmd> --help` for details.
"""
from __future__ import annotations

import argparse
import json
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
    if result.messages:
        print("   notes:")
        for m in result.messages: print("     - " + m)
    print()
    print("   next steps:")
    print("     - skills-check    (Go/No-Go)")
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


def cmd_setup(_args) -> int:
    print("Setup wizard is round-2 work. For now, edit config/user.yaml directly:")
    print("   1. set salary.floor / aspiration")
    print("   2. set career.target_roles, persona, experience_years")
    print("   3. flip setup_complete: true")
    print("Then run: python career.py doctor")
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
              career intake --file ./samplejd.txt --source LinkedIn --url https://...
              career doctor
              career audit --stale-days 21
              career lint
              career migrate              # dry-run
              career migrate --apply      # actually move files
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

    p_setup = sub.add_parser("setup", help="setup wizard (stub)")
    p_setup.set_defaults(fn=cmd_setup)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
