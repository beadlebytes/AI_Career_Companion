# Getting Started — AI Career Companion v3.0.0-alpha.1

This is the round-1 hands-on slice. Foundation + working `intake` path. Everything
runs locally, no API key needed for the deterministic path.

## What's wired up in round 1

- `runtime/` — kernel, two-tier state (canonical + scratch), JSONL logging,
  budget guardrails, lockfile (graceful on Windows-mounted FSes), model adapters
  (mock + claude; openai/gemini stubs ready to add).
- `bin/` — deterministic scripts: `parse_jd`, `folder_init`,
  `frontmatter_get`, `frontmatter_set`, `vault_lint`, `vault_audit`,
  `health_check`, `migrate_v0_to_v3`, `md_to_docx`, `md_to_pdf`,
  `snapshot_vault`. Every script obeys the stdin/stdout JSON contract from
  the blueprint §10.
- `agents/intake/agent.py` — orchestrator: `parse-jd` -> salary gate ->
  `folder-init` -> `frontmatter-set` (records the run in `run_history`).
- `career.py` — top-level CLI with subcommands: `intake`, `doctor`,
  `audit`, `lint`, `migrate`, `version`, `setup`.
- `config/` — six YAML files + four JSON schemas. Every config-read goes
  through the kernel; nothing reads YAML directly.
- `vault/` — Obsidian-native vault structure (the canonical memory backend).
- `assets/resume-styles/default/style.css` — first usable resume style for
  MD→HTML→PDF.
- `tests/fixtures/jds/` — two sample JDs (one passes salary gate, one
  triggers it).

## Try it (sanity loop)

```bash
# 1. Health check
python career.py doctor

# 2. Run an intake on a sample JD
python career.py intake --file tests/fixtures/jds/sample_identity_engineer.txt --source LinkedIn

# 3. Try the salary gate (this JD is below your floor, should be blocked)
python career.py intake --file tests/fixtures/jds/sample_underpaid.txt
# (expect: "Salary gate triggered")

# 4. Validate vault frontmatter against the schema
python career.py lint

# 5. Drift / orphan / follow-up audit
python career.py audit

# 6. Look at what landed in the vault
ls vault/300-Applications/
cat vault/300-Applications/acme-federal-credit-union/Job_Analysis.md

# 7. Look at the run state files (your scratch tier)
ls .runs/
ls .runs/run-*/   # one yaml per skill step
```

## What's NOT wired yet (round 2+)

- LLM-bound skills (`jd-keywords`, `skills-check`, `bullet-rank`,
  `bullet-rewrite`, `cover-letter`, `interview-prep`, etc.). The kernel can
  resolve adapters today; we just need to build the agent steps that call
  them. You can stub-test today with the `mock` provider.
- Setup wizard (`career setup` is a stub). For now, edit `config/user.yaml`
  directly and flip `setup_complete: true`.
- TUI (Textual). Roadmap §13 says blueprint-month-2.
- `verify-output` drift skill. The structural pieces exist
  (`bin/snapshot_vault.py`, `bin/vault_audit.py`); the comparison-after-write
  skill is round 2.
- Real WeasyPrint testing — install `weasyprint` and `markdown` from
  `requirements.txt` to enable.

## File-by-file mapping (what was built this round)

```
config/
  app.yaml              # paths, logging, locks, backups, validation, features
  user.yaml             # identity, career, salary, prefs, profile pointers
  models.yaml           # tier1/tier2 routing + provider catalogue
  career.yaml           # Go/No-Go rules, framing, fabrication rules, statuses
  skills.yaml           # skill -> tier -> provider bindings + budget caps
  portals.yaml          # scraping subsystem (feature-flagged off)
  schema/
    app.schema.json
    user.schema.json
    job-analysis.schema.json
    state-envelope.schema.json
runtime/
  kernel.py             # config loading, paths, run-id, model resolution
  state.py              # scratch envelope + canonical frontmatter helpers
  logger.py             # JSONL structured logging (4 channels)
  budget.py             # per-run + per-day cost guardrails
  lockfile.py           # per-application run locks (graceful failure)
  adapters/
    base.py             # ModelCall / ModelResponse contract
    factory.py          # picks adapter from config
    mock.py             # offline / test provider (free)
    claude.py           # real anthropic SDK adapter
bin/                    # deterministic Python scripts (script contract §10)
  _script_contract.py
  parse_jd.py
  folder_init.py
  frontmatter_get.py
  frontmatter_set.py
  vault_lint.py
  vault_audit.py
  health_check.py
  snapshot_vault.py
  migrate_v0_to_v3.py
  md_to_docx.py
  md_to_pdf.py
agents/
  _runner.py            # subprocess + state-envelope shim
  intake/agent.py       # parse-jd -> gate -> folder-init -> frontmatter-set
career.py               # top-level CLI
tests/
  fixtures/jds/sample_identity_engineer.txt
  fixtures/jds/sample_underpaid.txt
  unit/test_parse_jd.py
  unit/test_kernel.py
assets/resume-styles/default/style.css
```

## Configuration knobs you'll touch first

In `config/user.yaml`:
- `setup_complete: true`
- `salary.floor` / `salary.aspiration`
- `career.target_roles`, `career.persona`, `career.experience_years`

In `config/models.yaml`:
- `default_provider: "mock"` keeps everything free; switch to `claude-haiku`
  once you've set `ANTHROPIC_API_KEY`.

## Known quirks (Windows-mounted dev VM)

- Lockfile cleanup occasionally fails with `EPERM` on unlink. The lockfile
  module already degrades gracefully — same-PID re-entry reclaims, and
  stale-after-30-min auto-clears.
- Doctor's `writable_dirs` will report `rw/no-unlink` instead of
  `rw/clean` on the same FS. That's expected and not an error.
