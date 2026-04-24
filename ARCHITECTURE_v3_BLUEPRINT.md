# AI Career Companion v3 — Production Architecture Blueprint

**Version:** 3.1.0-draft
**Date:** 2026-04-24
**Author:** Claude (Opus) — full redesign pass
**Supersedes:** `ARCHITECTURE_v2_BLUEPRINT.md` (Haiku draft, kept for reference)
**Status:** Implementable blueprint, ready for review and phased build

**Revision history:**
- v3.0 — initial Opus pass: Obsidian as memory backend, strict skill/script/agent contracts, two-tier state, real TUI evaluation, conversion section, scraping, self-eval, migration plan.
- v3.1 — follow-up: TUI promoted to **primary interface** (§13 expanded; §13.5 added on TUI vs GUI vs local web app); document conversion rewritten around MD→HTML→PDF with two-page enforcement (§11 expanded); **output validation & drift detection** added (new §14.5) with `verify-output` skill, `vault audit` script, and a "trust but verify" loop after every agent mutation.

---

## 0. How v3 differs from the v2 (Haiku) draft

The v2 draft is structurally fine, but it makes four decisions that I think are wrong given how you actually work. v3 corrects those, then keeps everything in v2 that survives critical review.

| Topic | v2 (Haiku) | v3 (this doc) | Why it matters |
|---|---|---|---|
| **Obsidian** | Treated as a liability. v2 explicitly lists "tight coupling to Obsidian" as a v0 *con* and tries to abstract it away into YAML state files. | First-class memory backend. The vault **is** the data layer; YAML state files are *transient* glue, not the source of truth. | You explicitly use Obsidian — Properties, Bases, Dataview, Canvas, MOCs. Throwing that away costs you the whole "Career OS" UX. |
| **What a "skill" is** | Conflated. Some skills are Python scripts, some are LLM prompts, some are both, with no clear contract. | Strict trichotomy: **Skill** = LLM prompt-doc + optional script reference; **Script** = pure-Python deterministic worker; **Agent** = orchestrator that chains skills/scripts. Each has a fixed I/O contract. | Without a clear contract you can't unit-test, swap models, or chain reliably. |
| **TUI** | "Typer + Rich" (which is a CLI library, not a TUI), with no real comparison. | Real evaluation of five candidate stacks (Bubble Tea, Textual, Ratatui, Ink, Charm Huh). Recommendation with rationale + escape hatch. | You explicitly asked for this and it's a 1-2 month commitment. |
| **State-passing** | YAML in `temp/` + lock files, no concurrency model, no error/rollback story. | Two-tier state: **canonical** (vault frontmatter, durable) + **scratch** (`.runs/<run-id>/*.yaml`, ephemeral, idempotent, restartable). Explicit contracts, schema-versioned. | A run that crashes mid-pipeline must be resumable without re-burning Tier-2 tokens. |

Also addressed in v3 and missing or thin in v2: real Playwright design with auth/anti-bot/rate-limit notes; an explicit AI-vs-Python decision tree with worked edge cases; a proper self-evaluation including unknown unknowns; a migration plan that *respects* your existing vault rather than rebuilding it.

---

## 1. Foundational principles

Eleven rules that the rest of this document derives from. If a later section ever conflicts with one of these, the principle wins.

1. **The Obsidian vault is the memory layer.** Everything durable lives there as Markdown + YAML frontmatter. Bases/Dataview/Canvas are first-class views on this data. Anything outside the vault is either configuration, code, ephemeral state, or logs.
2. **Markdown + frontmatter is the universal format.** It is human-readable, diff-able, AI-readable, Obsidian-renderable, and Git-friendly. Tooling reads/writes the same files Obsidian does.
3. **Model-agnostic by convention, not by abstraction.** Skills are written in plain Markdown with no Claude-specific syntax (no `<*>`, no `.claude/`). A thin adapter layer (`runtime/adapters/`) handles per-provider quirks.
4. **Atomic skills, single-purpose scripts, orchestrating agents.** A skill does one judgment task. A script does one deterministic task. An agent chains them. Nothing else.
5. **Determinism wins where it can.** Anything that can be done with a regex, parser, or schema check is a Python script. LLM tokens are spent only where judgment, narrative, or open-ended reasoning is required.
6. **State is explicit, versioned, and idempotent.** Every step has typed inputs and outputs. Re-running a step with the same inputs produces the same outputs. Failed runs are resumable.
7. **Cost is a budget, not an afterthought.** Every skill declares its tier (1/2) and an estimated token range. Daily/per-run budgets are enforced by the runtime.
8. **Configuration is centralized and schema-validated.** One `config/` tree, YAML/TOML, JSON Schema validation at startup. No magic.
9. **The user's data is portable.** Profile, applications, stories, and settings can be tarballed and moved. No proprietary database.
10. **Optional features stay optional.** Scraping, local LLMs, scheduled crawls, web UI — all behind feature flags so a fresh user gets a clean minimum.
11. **Honest framing.** The system enforces the resume-fabrication rules and the "phone screen test" already in `SHARED_PROTOCOL.md`. This stays a system property, not a vibe.

---

## 2. Mental model — three layers

```
┌────────────────────────────────────────────────────────────┐
│  Layer 3 — INTERFACE (how the human talks to the system)    │
│  ─ Obsidian vault (primary view: Bases, Canvas, Dataview)   │
│  ─ TUI (orchestration & long-running ops)                   │
│  ─ AI chat client (Claude / GPT / Gemini / local)           │
└──────────────────┬─────────────────────────────────────────┘
                   │
┌──────────────────▼─────────────────────────────────────────┐
│  Layer 2 — REASONING (what does the work)                   │
│  ─ Agents      (orchestrators, in `agents/`)                │
│  ─ Skills      (LLM prompt-docs, in `skills/`)              │
│  ─ Scripts     (pure-Python deterministic workers, `bin/`)  │
│  ─ Runtime     (adapter, scheduler, budget, logger)         │
└──────────────────┬─────────────────────────────────────────┘
                   │
┌──────────────────▼─────────────────────────────────────────┐
│  Layer 1 — MEMORY (what the system knows)                   │
│  ─ Vault       (profile/, applications/, journal/, MOCs)    │
│  ─ Config      (config/*.yaml, schemas, templates)          │
│  ─ Scratch     (.runs/<run-id>/, ephemeral)                 │
│  ─ Logs        (logs/ — JSONL)                              │
└────────────────────────────────────────────────────────────┘
```

The strict layering rule: **Layer 2 only mutates Layer 1 through declared writers.** No skill scribbles random files. Every write is one of: a declared vault writer, a script that returns `{success, output_path, ...}`, or a log append. This is what makes the system testable.

---

## 3. Folder structure

The directory tree below is the v3 target. It is model-agnostic (no `.claude/` or `.gemini/`), Obsidian-native (the vault sits at the top so opening this folder in Obsidian works), and separates **vault** (durable user data), **system** (code/config/skills), and **scratch** (ephemeral) cleanly.

```
ai-career-companion/
│
├── 00_Home.md                              ← Vault entry MOC (Obsidian renders this first)
├── README.md                               ← Project README (GitHub-facing)
├── CLAUDE.md / GEMINI.md / AGENTS.md       ← Per-model bootstrap (one-liner: "read vault/SYSTEM_ENTRYPOINT.md")
├── VERSION                                 ← e.g. "3.0.0"
├── CHANGELOG.md
├── LICENSE
│
├── 📂 vault/                               ← THE OBSIDIAN VAULT (memory layer)
│   ├── 000-Home.md                         ← Top-level dashboard MOC
│   ├── SYSTEM_ENTRYPOINT.md                ← Single doc the AI reads first; points to everything else
│   ├── _meta/                              ← Vault-internal config (Obsidian only sees this)
│   │   ├── obsidian-config.json            ← Pinned obsidian settings (community-plugin list, hotkeys)
│   │   ├── tags.md                         ← Canonical tag taxonomy
│   │   └── property-schema.md              ← Frontmatter property dictionary
│   │
│   ├── 100-Strategy/                       ← Career strategy MOC + deep notes
│   │   ├── 100-Strategy-MOC.md
│   │   ├── persona.md
│   │   ├── target-roles.md
│   │   └── go-no-go-rules.md
│   │
│   ├── 200-Profile/                        ← USER PERSONALIZATION (formerly Career_Portfolio_Master)
│   │   ├── 200-Profile-MOC.md
│   │   ├── master-resume.md                ← Canonical Markdown resume
│   │   ├── master-resume.docx              ← Word backup, regenerated by md-to-docx
│   │   ├── skills-master.md                ← Skills taxonomy w/ frontmatter (Expert/Evolving/Hard-No)
│   │   ├── certifications.md
│   │   ├── stories/                        ← STAR story bank (one file each)
│   │   │   ├── _stories.base               ← Obsidian Base: filterable story DB
│   │   │   ├── story-forest-repair.md
│   │   │   ├── story-okta-migration.md
│   │   │   └── ...
│   │   └── outreach-templates/
│   │
│   ├── 300-Applications/                   ← One folder per application
│   │   ├── 300-Applications-MOC.md
│   │   ├── _applications.base              ← Obsidian Base — pipeline view (replaces Job_Tracker)
│   │   ├── _funnel.canvas                  ← Visual funnel
│   │   └── {company-slug}/
│   │       ├── job-analysis.md             ← Frontmatter is the canonical state for this app
│   │       ├── jd.md                       ← Raw JD verbatim
│   │       ├── resume-tailored.md
│   │       ├── resume-tailored.docx
│   │       ├── cover-letter.md
│   │       ├── interview-guide.md
│   │       ├── ats-report.md               ← ATS scoring + feedback
│   │       └── timeline.md                 ← Status-change log (append-only)
│   │
│   ├── 400-Recruiters/                     ← Networking CRM (kept from v0)
│   │   ├── 400-Recruiters-MOC.md
│   │   └── _contacts.base
│   │
│   ├── 500-Journal/                        ← Daily/weekly notes (Obsidian Daily Notes plugin)
│   │   └── 2026/04/2026-04-24.md
│   │
│   └── 900-Archive/                        ← Closed applications, old configs
│
├── 📂 config/                              ← CENTRALIZED CONFIG (system, not vault)
│   ├── app.yaml                            ← Global runtime settings
│   ├── user.yaml                           ← Soft pointers into vault/200-Profile (no PII duplication)
│   ├── models.yaml                         ← Model routing (tier-1, tier-2, fallback, local)
│   ├── skills.yaml                         ← Skill registry (auto-generated; can be hand-edited)
│   ├── career.yaml                         ← Go/No-Go gates, framing rules (mirrors SHARED_PROTOCOL)
│   ├── portals.yaml                        ← Scraping config (see §12)
│   ├── budget.yaml                         ← Cost/token/run budgets
│   ├── schema/                             ← JSON Schemas (one per config + per state file)
│   │   ├── app.schema.json
│   │   ├── user.schema.json
│   │   ├── job-analysis.schema.json
│   │   ├── resume.schema.json
│   │   ├── portals.schema.json
│   │   └── state-envelope.schema.json
│   └── templates/                          ← Default templates copied at first-run
│       ├── user.template.yaml
│       ├── portals.template.yaml
│       └── job-analysis.template.md
│
├── 📂 skills/                              ← LLM PROMPT-DOCS (one folder each)
│   ├── README.md
│   ├── _skill.schema.md                    ← Authoring contract for every skill
│   │
│   ├── meta/
│   │   ├── setup-wizard/SKILL.md
│   │   ├── session-start/SKILL.md
│   │   ├── session-close/SKILL.md
│   │   ├── verify-output/SKILL.md         ← post-mutation drift check (§14.5)
│   │   └── help/SKILL.md
│   │
│   ├── input/
│   │   ├── parse-jd/SKILL.md               ← LLM fallback (script handles common case)
│   │   ├── extract-jd-fields/SKILL.md
│   │   └── normalize-resume/SKILL.md
│   │
│   ├── analysis/
│   │   ├── go-no-go/SKILL.md
│   │   ├── ats-score/SKILL.md
│   │   ├── company-research/SKILL.md
│   │   ├── red-team-audit/SKILL.md
│   │   └── hr-review/SKILL.md
│   │
│   ├── generation/
│   │   ├── bullet-rank/SKILL.md            ← Rank, no rewrite
│   │   ├── bullet-rewrite/SKILL.md         ← Rewrite for keywords (separate from rank!)
│   │   ├── resume-assemble/SKILL.md        ← Pure layout — Python preferred
│   │   ├── cover-letter-write/SKILL.md
│   │   ├── outreach-draft/SKILL.md
│   │   ├── interview-prep/SKILL.md
│   │   └── follow-up-draft/SKILL.md
│   │
│   ├── obsidian/
│   │   ├── obsidian-master/SKILL.md        ← (kept from v0)
│   │   ├── frontmatter-update/SKILL.md     ← Surgical YAML edits via librarian script
│   │   └── moc-refresh/SKILL.md
│   │
│   └── pipeline/
│       └── outcome-process/SKILL.md
│
├── 📂 agents/                              ← ORCHESTRATORS
│   ├── README.md
│   ├── _agent.schema.md
│   ├── intake/                             ← raw JD → application folder ready
│   ├── tailor/                             ← master resume → tailored markdown
│   ├── evaluate/                           ← ATS loop (≤3 cycles)
│   ├── apply/                              ← end-to-end pipeline
│   ├── research/                           ← company research dossier
│   ├── outcome/                            ← parse outcome → update vault
│   ├── director/                           ← strategic oversight (replaces Career Director spec)
│   └── funnel/                             ← weekly analytics
│
├── 📂 bin/                                 ← DETERMINISTIC PYTHON WORKERS
│   ├── parse_jd.py                         ← regex/NLP parser, LLM-free
│   ├── md_to_docx.py
│   ├── docx_to_md.py
│   ├── md_to_pdf.py
│   ├── frontmatter_get.py                  ← read YAML key from a vault note
│   ├── frontmatter_set.py                  ← surgical YAML write (preserves body)
│   ├── vault_lint.py                       ← schema-validate every note's frontmatter
│   ├── vault_audit.py                      ← walks vault, drift + sentinel + freshness checks (§14.5)
│   ├── ats_keyword_score.py                ← deterministic keyword overlap scorer
│   ├── keyword_inject.py                   ← inject keywords w/o rewriting
│   ├── package_application.py              ← zip up an application folder
│   ├── crawl.py                            ← Playwright entry point
│   ├── backup.py
│   ├── restore.py
│   ├── health_check.py
│   ├── doctor.py                           ← interactive diagnostics + repair suggestions
│   └── migrate_v0_to_v3.py
│
├── 📂 runtime/                             ← THE KERNEL (the only "framework" code)
│   ├── adapters/                           ← Per-provider AI clients
│   │   ├── claude.py
│   │   ├── openai.py
│   │   ├── gemini.py
│   │   └── local_ollama.py
│   ├── kernel.py                           ← skill invocation, state envelope, budget enforcement
│   ├── state.py                            ← read/write `.runs/<run-id>/` with schema validation
│   ├── budget.py                           ← token/cost guard
│   ├── logger.py                           ← JSONL structured logging
│   ├── lockfile.py                         ← run-level locks (no concurrent agents per app)
│   └── tui_bridge.py                       ← bridge for the TUI (see §13)
│
├── 📂 tui/                                 ← THE TUI (see §13 for stack rationale)
│   ├── README.md
│   ├── go.mod                              ← if Bubble Tea
│   ├── cmd/career/main.go
│   └── internal/
│       ├── views/
│       ├── models/
│       └── ipc/                            ← talks to runtime via JSON over stdio
│
├── 📂 assets/                              ← STYLES & RESOURCES
│   └── resume-styles/                      ← Paired CSS (PDF) + DOCX templates
│       ├── default/
│       │   ├── resume.css                  ← @page rules, typography, fit knobs
│       │   ├── resume.html.j2              ← Jinja: MD AST → semantic HTML
│       │   └── resume.docx                 ← Word template with named styles
│       ├── compact/
│       ├── classic-serif/
│       └── tech-modern/
│
├── 📂 themes/                              ← TUI THEMES (Textual CSS)
│   ├── dark.tcss
│   ├── light.tcss
│   ├── solarized.tcss
│   ├── nord.tcss
│   └── high-contrast.tcss
│
├── 📂 scrapers/                            ← OPTIONAL (feature-flagged)
│   ├── README.md
│   ├── greenhouse/
│   │   ├── scraper.py
│   │   └── selectors.yaml
│   ├── lever/
│   ├── ashby/
│   ├── custom/
│   ├── _common/
│   │   ├── browser.py                      ← Playwright fixture (rate-limit, UA rotation)
│   │   ├── auth.py                         ← Optional, encrypted creds via OS keyring
│   │   └── filters.py                      ← Apply portals.yaml filters
│   └── storage/
│       └── jobs-{date}.jsonl
│
├── 📂 .runs/                               ← EPHEMERAL SCRATCH (one folder per run, gitignored)
│   ├── 2026-04-24T103000Z__intake_acme/
│   │   ├── 00_input.yaml
│   │   ├── 01_parse-jd.yaml
│   │   ├── 02_go-no-go.yaml
│   │   └── _manifest.yaml
│   └── _last → symlink to most recent
│
├── 📂 logs/                                ← STRUCTURED LOGS (JSONL, gitignored)
│   ├── app.log
│   ├── errors.log
│   ├── ai-calls.log                        ← Tokens, latency, cost per call
│   ├── runs.log                            ← One line per agent run
│   └── archive/
│
├── 📂 backups/                             ← Auto-rotated tar.gz of vault + config
│   ├── daily/
│   ├── weekly/
│   └── manifest.yaml
│
├── 📂 docs/
│   ├── ARCHITECTURE.md                     ← This document, distilled
│   ├── DECISIONS.md                        ← ADRs
│   ├── SKILL_AUTHORING.md
│   ├── AGENT_AUTHORING.md
│   ├── MIGRATION_v0_v3.md
│   └── TROUBLESHOOTING.md
│
├── 📂 tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   └── fixtures/
│       ├── jds/                            ← 30+ real JDs for regression
│       ├── resumes/
│       └── golden/                         ← Golden output snapshots
│
├── .env.example
├── .gitignore                              ← excludes vault?  no — vault is committed; .runs/, logs/, backups/, secrets are excluded
├── .obsidian/                              ← Obsidian per-vault config (committed; pinned plugins)
├── pyproject.toml
├── requirements.txt
├── Makefile                                ← `make doctor`, `make apply COMPANY=...`, `make backup`
└── .gitattributes
```

**Why this differs from v2 in shape:** v2 split the user's data across `profile/` and `applications/` and treated the vault as something on top. v3 puts those *inside* `vault/` so the entire user-facing surface is one Obsidian-openable folder. v2 had `temp/` at the top level; v3 uses `.runs/` (named for what it actually is — one folder per orchestrated run) and gitignores it.

**Why no `.claude/`:** model-agnostic. Each provider gets a one-line bootstrap file (`CLAUDE.md`, `GEMINI.md`, `AGENTS.md`) at the root that points to `vault/SYSTEM_ENTRYPOINT.md`. The interesting content lives in the vault.

---

## 4. Configuration system

All config lives in `config/`, in YAML, validated by JSON Schema at every read. Config files are *system* config — they don't contain identity data (that lives in the vault). This separation matters: you can give someone the system without giving them your career data.

### `config/app.yaml`

```yaml
version: "3.0.0"
schema_version: 1
paths:
  vault: "vault"
  scratch: ".runs"
  logs: "logs"
  backups: "backups"
logging:
  level: INFO
  format: json
  retention_days: 90
session:
  auto_close_on_exit: true
  default_run_timeout_seconds: 600
features:
  scrapers: false
  scheduled_runs: false
  local_llm: false
  tui: true
budget:
  daily_usd_cap: 5.00
  per_run_usd_cap: 2.00
  warn_at_pct: 80
```

### `config/user.yaml`

User-facing knobs only. PII (name/email/etc.) is *not* duplicated here — it lives once in `vault/200-Profile/master-resume.md` frontmatter and is read by the runtime. This avoids the "two sources of truth" bug.

```yaml
profile_path: "vault/200-Profile/master-resume.md"   # canonical PII source
preferences:
  tutorial_mode: true
  language: en
  default_export_format: docx
  preferred_persona: "Upstream Architect"
career:
  salary_floor: 110000
  salary_target: 180000
  preferred_industries: [tech, fintech, saas, federal]
  preferred_locations: [remote, bay-area]
  exclude_industries: [crypto, gambling]
setup_complete: false
```

### `config/models.yaml`

```yaml
tiers:
  tier_1:    # cheap, fast — extraction, scoring, ranking
    primary:   { provider: claude, model: claude-haiku-4-5-20251001 }
    fallback:  { provider: openai, model: gpt-4o-mini }
  tier_2:    # smart, expensive — narrative, reasoning, coaching
    primary:   { provider: claude, model: claude-opus-4-6 }
    fallback:  { provider: openai, model: gpt-4o }
  local:     # offline, optional
    primary:   { provider: ollama, model: llama3.1:8b-instruct }
routing:
  default_tier: tier_1
  per_skill_overrides:
    cover-letter-write: tier_2
    interview-prep:     tier_2
    resume-bullet-rewrite: tier_2
    ats-score:          tier_1
budget:
  fail_closed_on_cap: true
```

### `config/career.yaml` (excerpt)

Mirrors the rules in `SHARED_PROTOCOL.md` so the runtime can enforce them without round-tripping through the LLM.

```yaml
go_no_go:
  green_skills: [Entra ID, Active Directory, PowerShell, SaaS Ops, Endpoint Management, NOC]
  yellow_skills: [Terraform, Okta, SRE, Kubernetes]
  red_skills:    [SAP, Oracle DBA, advanced BGP/OSPF, AIX]
  salary_floor: 110000
framing_rules:
  - { tool: Okta,      allow: "managed Okta at scale",          deny: "migrated away from Okta" }
  - { tool: Terraform, allow: "Infrastructure-as-code logic",   deny: "expert in Terraform" }
fabrication_rules:
  phone_screen_test: enforce
  forbid: [invent_metrics, claim_unverified_certs, future_tense]
```

### `config/skills.yaml` (auto-generated, hand-editable)

Generated by walking `skills/` and reading each `SKILL.md` frontmatter. Hand-edit only to disable a skill or override a tier.

```yaml
parse-jd:
  path: skills/input/parse-jd
  impl: hybrid                  # script first, LLM fallback
  tier: tier_1
  est_input_tokens: 1500
  est_output_tokens: 600
  enabled: true
ats-score:
  path: skills/analysis/ats-score
  impl: ai
  tier: tier_1
  est_input_tokens: 4000
  est_output_tokens: 1200
  enabled: true
```

---

## 5. User personalization — vault-resident, not duplicated

In v2 the user profile lived in `profile/`. That created the duplication problem (`profile/identity/bio.yaml` vs whatever frontmatter the master resume already has).

In v3, the user's data has *one* home: `vault/200-Profile/`. Everything else points into it. The mapping:

| Data | Lives in | Format |
|---|---|---|
| Name, email, phone, location | `master-resume.md` frontmatter | YAML |
| Master resume (canonical) | `master-resume.md` body | Markdown |
| Skills (Expert/Evolving/Hard-No) | `skills-master.md` frontmatter + body | YAML+MD |
| STAR stories | `stories/story-*.md` (one file each) | MD with frontmatter (`tags`, `outcome`, `metric`) |
| Certifications | `certifications.md` frontmatter list | YAML |
| Persona / value prop | `vault/100-Strategy/persona.md` | MD |
| Career targets | `vault/100-Strategy/target-roles.md` + `config/user.yaml` (numeric knobs) | MD + YAML |
| Outreach templates | `200-Profile/outreach-templates/*.md` | MD |
| Onboarding answers | `200-Profile/onboarding-history.md` (immutable) | MD |

**Why frontmatter, not separate YAML files:** Obsidian Properties, Bases, and Dataview all read frontmatter. Putting facts in standalone YAML in v2 made them invisible to the vault tooling. In v3 the same field is a Property, a Base column, and a Dataview source — for free.

---

## 6. Atomic skill decomposition

A reading of your existing `skills/` shows several that combine multiple judgments. The classic offender: `resume-writer` does *both* "decide which bullets are relevant" *and* "rewrite bullets to include keywords" *and* "format the document." Splitting them lets you test each independently and route them to different model tiers.

### Decomposition rules

A skill should be split if any of these is true:
- It produces more than one type of output (e.g. a list AND a formatted document).
- Different parts have different cost profiles (e.g. cheap ranking vs. expensive rewriting).
- One part is deterministic (a Python script can do it) and another is judgment-based (only an LLM can).
- One part is reusable in another agent and the other is not.

### v0 → v3 skill mapping

| v0 skill | v3 decomposition | Why |
|---|---|---|
| `intake-jd` | `parse-jd` (script) → `extract-jd-fields` (LLM, fallback) → frontmatter writer (script) → `go-no-go` (separate skill) | Salary gate + folder creation is deterministic. Fields extraction needs LLM only when regex fails. Go/No-Go is a separate decision worth keeping standalone. |
| `skills-check` | `go-no-go` (LLM judgment over rules in `career.yaml`) | Keeps as one skill but routes the rules through config, not prose. |
| `company-research` | `company-research` (LLM) + `web-fetch` script (deterministic fetch) | Fetching is not a judgment task. |
| `resume-writer` | `bullet-rank` (LLM tier-1) + `bullet-rewrite` (LLM tier-2) + `keyword-inject` (script) + `resume-assemble` (script) | Four very different cost profiles. Ranking is cheap; rewriting needs Opus; injection and assembly are deterministic. |
| `ats-eval` | `ats-keyword-score` (script, mechanical overlap) + `ats-score` (LLM, semantic match) | Mechanical and semantic are different. Run script first; only invoke LLM if borderline. Saves ~60% of ATS tokens. |
| `cover-letter` | `cover-letter-write` (LLM tier-2) | Already atomic. |
| `hr-review` | `hr-review` (LLM) | Already atomic — kept. |
| `red-team-audit` | `red-team-audit` (LLM) | Already atomic — kept. |
| `interview-prep` | `interview-prep` (LLM) + `star-match` (script that filters story bank by JD keywords) | Filtering is mechanical; coaching is judgment. |
| `follow-up-templates` | `follow-up-draft` (LLM) | Renamed for verb consistency. |
| `convert-resume` | `md-to-docx` script + `docx-to-md` script + `md-to-pdf` script | Pure deterministic — moves out of `skills/` into `bin/`. Not a "skill." |
| `resume-import` | `parse-resume` (script) + `extract-skills-and-stories` (LLM) | Parsing is `python-docx`/`pypdf`. Skill/story extraction is judgment. |
| `onboarding` | `setup-wizard` (LLM-driven interview) + `bin/health_check.py` + `bin/vault_lint.py` | Wizard is a real skill. Diagnostic is a script. |
| `session-close` | `session-close` skill (LLM-summarized) + `bin/backup.py` + `frontmatter-update` skill | Summary is judgment; backup is a script. |
| `tutorial` | `help` skill (deterministic content lookup, no LLM needed) | Move to a script that prints a chosen Markdown doc. |

### Atomic skill inventory (v3)

| Skill | Layer | Impl | Tier | Est. cost | Inputs | Outputs |
|---|---|---|---|---|---|---|
| `setup-wizard` | meta | LLM | t1 | $0.05 | user answers | `config/user.yaml` + `200-Profile/*` |
| `session-start` | meta | script + LLM | t1 | $0.01 | vault, prev `.runs/` | run plan |
| `session-close` | meta | LLM | t1 | $0.05 | run history | journal entry, backup |
| `parse-jd` | input | hybrid | t1 | $0.00–0.05 | raw JD text | `01_parse-jd.yaml` |
| `extract-jd-fields` | input | LLM | t1 | $0.05 | parsed JD | structured fields |
| `normalize-resume` | input | script + LLM | t1 | $0.02 | resume.docx/md/pdf | `master-resume.md` draft |
| `go-no-go` | analysis | LLM | t1 | $0.05 | JD + skills-master | verdict |
| `ats-score` | analysis | LLM | t1 | $0.10 | resume + JD | score + feedback |
| `company-research` | analysis | LLM + script | t1 | $0.10 | company name | dossier |
| `red-team-audit` | analysis | LLM | t2 | $0.30 | application package | risk list |
| `hr-review` | analysis | LLM | t2 | $0.30 | application package | review notes |
| `bullet-rank` | gen | LLM | t1 | $0.05 | bullets + JD | ordered list |
| `bullet-rewrite` | gen | LLM | t2 | $0.40 | top-N bullets + keywords | rewritten bullets |
| `resume-assemble` | gen | script | – | $0 | bullets + template | `resume-tailored.md` |
| `cover-letter-write` | gen | LLM | t2 | $0.30 | JD + persona + materials | `cover-letter.md` |
| `outreach-draft` | gen | LLM | t1 | $0.05 | role + contact | message |
| `interview-prep` | gen | LLM | t2 | $0.40 | JD + stories | guide |
| `star-match` | gen | script | – | $0 | JD keywords + stories | ranked stories |
| `follow-up-draft` | gen | LLM | t1 | $0.05 | thread context | message |
| `outcome-process` | pipeline | LLM + script | t1 | $0.05 | natural-language outcome | frontmatter updates |
| `frontmatter-update` | obsidian | script wrapper | – | $0 | path, kv pairs | mutated file |
| `moc-refresh` | obsidian | script | – | $0 | MOC path | regenerated MOC |
| `obsidian-master` | obsidian | LLM | t1 | varies | vault question | answer |
| `help` | meta | script | – | $0 | topic | doc body |
| `verify-output` | meta | hybrid (script + opt LLM) | t1 | $0.00–0.05 | before/after + intent | verification report |

That's 25 atomic skills. The total v0 → v3 atomicity ratio: 12 → 25 (roughly 2× finer-grained), but no skill is unique without justification. Each tier-2 skill is justified by *narrative quality* and is invoked only after cheaper skills have done their work. `verify-output` runs as the last step of every mutating agent (see §14.5).

---

## 7. Sub-agents — what they actually are

In v2 sub-agents were "Python state machines" that *also* did LLM reasoning. That's confused. In v3:

- An **agent** is a deterministic Python orchestrator (`agents/<name>/agent.py`) plus a workflow document (`workflow.md`). It does no judgment of its own. It reads state, decides which skill or script to invoke next *based on declared rules*, and writes new state.
- The **skill** does the judgment, in its own fresh LLM context.
- The **runtime kernel** mediates: it loads the skill prompt, packages the relevant context, calls the model adapter, validates the output against a schema, writes it to scratch, and returns to the agent.

This separation matters because:

1. **Each LLM call is fresh.** No accidental context bleeding between skills. Token budget is predictable.
2. **Agents are unit-testable.** Mock the kernel; agent logic becomes pure Python.
3. **You can swap models per skill** without touching the agent.
4. **The agent can pause and resume.** State on disk; agents are restartable from the last completed step.

### Agent inventory

| Agent | Inputs | Skill chain | Output |
|---|---|---|---|
| `intake` | raw JD text + source | `parse-jd` → (LLM `extract-jd-fields` if needed) → script `frontmatter-set` | `vault/300-Applications/{slug}/job-analysis.md` with status `📋 Intake Complete` |
| `tailor` | `job-analysis.md` + master resume | `bullet-rank` → `bullet-rewrite` → `keyword-inject` script → `resume-assemble` script → `md-to-docx` | `resume-tailored.md` + `.docx` |
| `evaluate` | tailored resume + JD | `ats-keyword-score` script → (if borderline) `ats-score` LLM → loop back to `tailor` with feedback (≤3) | `ats-report.md` + verdict |
| `apply` | raw JD | `intake` → `go-no-go` → if GO: `tailor` → `evaluate` → `cover-letter-write` → `package-application` script | full application folder + zip |
| `research` | company name | `web-fetch` script → `company-research` skill → `frontmatter-set` | dossier section in `job-analysis.md` |
| `outcome` | NL message ("got phone screen at Acme Tuesday 2pm") | `outcome-process` skill → `frontmatter-set` script → maybe `interview-prep` if requested | updated frontmatter + suggested next step |
| `director` | command "review my pipeline" | reads all `300-Applications/*/job-analysis.md` via `bin/` script, runs `funnel` agent, returns synthesis (LLM tier-2) | strategic brief |
| `funnel` | all applications | script aggregates → LLM `funnel-analyze` skill (tier-1) | `vault/300-Applications/_funnel.md` |

### Agent contract (every agent)

```python
# agents/<name>/agent.py
def run(run_id: str, inputs: dict) -> AgentResult:
    state = State(run_id)
    state.write("00_input.yaml", inputs)
    # ... orchestration ...
    return AgentResult(success=True, outputs=..., cost_usd=..., warnings=[])
```

The agent never calls an LLM directly. It calls `kernel.invoke_skill("bullet-rank", inputs={...})` and the kernel handles model selection, retries, budget enforcement, and schema validation.

---

## 8. State-passing — two tiers

This is the most subtle piece. v2 conflated two different storage problems.

### Canonical state — durable, lives in the vault

Every application's state lives in the YAML frontmatter of `vault/300-Applications/{slug}/job-analysis.md`. This is the source of truth. Bases/Dataview/Canvas read it directly. The user reads/edits it in Obsidian. Frontmatter schema is JSON-Schema-validated (`config/schema/job-analysis.schema.json`).

```yaml
---
type: job_analysis
schema_version: 1
company: "Acme Corp"
company_slug: acme-corp
role: "Staff Systems Engineer"
salary_min: 220000
salary_max: 280000
location: "Remote"
remote: true
source: linkedin
url: "https://..."
status: "🟢 Resume Ready"
tier: 1
verdict: "GO"
match_score: 82
ats_score: 87
ats_cycles: 2
applied_date: null
follow_up_date: null
last_updated: "2026-04-24T10:32:11Z"
last_run_id: "2026-04-24T103000Z__apply_acme-corp"
tags: [job_analysis, application]
---
```

Frontmatter changes go through one of three writers:
1. `bin/frontmatter_set.py path key=value` — surgical, preserves body.
2. The `frontmatter-update` skill — wraps the above with optional LLM-driven validation.
3. The `outcome` agent — for natural-language updates.

Direct LLM frontmatter writes are forbidden. The kernel rejects skill outputs that try.

### Scratch state — ephemeral, lives in `.runs/<run-id>/`

Every agent run gets a fresh folder under `.runs/`. Each step writes one numbered YAML file. The folder is gitignored, archived on session-close, and purged after N days.

```
.runs/2026-04-24T103000Z__apply_acme-corp/
├── _manifest.yaml          ← run metadata: agent, started_at, status, total_cost_usd
├── 00_input.yaml           ← what the agent was called with
├── 01_parse-jd.yaml        ← output of parse-jd skill
├── 02_go-no-go.yaml
├── 03_bullet-rank.yaml
├── 04_bullet-rewrite.yaml
├── 05_resume-assemble.yaml
├── 06_ats-score.yaml
├── 07_cover-letter.yaml
└── _final.yaml             ← agent's return value
```

### State envelope (every scratch file)

```yaml
envelope_version: 1
run_id: "2026-04-24T103000Z__apply_acme-corp"
step: "01"
skill: "parse-jd"
schema: "config/schema/parse-jd.output.schema.json"
started_at: "2026-04-24T10:30:11Z"
finished_at: "2026-04-24T10:30:14Z"
duration_ms: 3120
status: success                   # success | partial | failed
warnings: []
cost:
  input_tokens: 1420
  output_tokens: 580
  usd: 0.0095
  model: "claude-haiku-4-5-20251001"
payload:
  company: "Acme Corp"
  role: "Staff Systems Engineer"
  # ...
```

### State-passing rules (enforced by the kernel)

1. **Append-only.** A step writes its file once and never modifies it.
2. **Schema-validated on write.** Skill output schema is declared in `SKILL.md` frontmatter; kernel validates before writing.
3. **Idempotent.** Re-running step `04_bullet-rewrite` with the same inputs and the same model+seed produces the same output (within model determinism limits — we record the seed for reproducibility).
4. **Resumable.** If a run crashes after step 3, the agent restart picks up at step 4 by reading `_manifest.yaml`. No re-paying for completed Tier-2 calls.
5. **One run-lock per application.** `runtime/lockfile.py` takes `vault/300-Applications/{slug}/.lock` for the duration of a run. Concurrent runs against the same app fail fast with a clear error.
6. **Promotion is explicit.** Scratch never becomes canonical implicitly. The agent's last step is a deliberate write to vault frontmatter via the librarian script.
7. **No cross-run reads.** A skill cannot read another run's scratch. (Explicitly: skills receive only the inputs the kernel hands them.)

### Worked example: tailor agent, mid-run crash

1. Agent starts. Kernel acquires `vault/300-Applications/acme-corp/.lock`.
2. Step 01–03 succeed. Costs logged.
3. Step 04 (`bullet-rewrite`, Tier-2) succeeds.
4. Step 05 (`resume-assemble`, script) crashes — Pandoc not installed.
5. Kernel writes `_manifest.yaml` with `status: failed, last_completed: 04`. Lock released.
6. User runs `make resume COMPANY=acme-corp` again. Kernel finds the manifest, replays from step 05. **No second Tier-2 call.**

This single property makes the system production-grade.

---

## 9. AI vs Python — decision framework

The single most important architectural lever. Misallocating tasks across the boundary either burns tokens (Python work done by an LLM) or produces fragile garbage (judgment work done by a regex).

### Decision tree

```
                  ┌────────────────────────────────────────┐
                  │  Is the answer mechanically derivable  │
                  │  from the input?                       │
                  └─────────────┬──────────────────────────┘
                  yes           │            no
        ┌─────────▼─────────┐   │   ┌────────▼──────────────┐
        │  Use Python       │   │   │ Does it require       │
        │  (a script in     │   │   │ creative narrative or │
        │   bin/)           │   │   │ persona simulation?   │
        └───────────────────┘   │   └────┬──────────────────┘
                                │   yes  │  no
                                │   ┌────▼─────┐ ┌──────▼──────┐
                                │   │ Tier-2   │ │ Tier-1 LLM  │
                                │   │ LLM      │ │ (rank, score│
                                │   │ (rewrite,│ │  classify,  │
                                │   │  coach,  │ │  extract)   │
                                │   │  letter) │ └─────────────┘
                                │   └──────────┘
```

### Tasks → owner

| Task | Owner | Rationale |
|---|---|---|
| Read/write a Markdown file | Python | Token waste otherwise. |
| Surgical YAML frontmatter edit | Python (`bin/frontmatter_set.py`) | Preserves body byte-for-byte; LLM rewrites are lossy. |
| Parse JD: company, salary, location | Python (regex + spaCy NER) → LLM only on regex-fail | Deterministic 90% of the time. |
| Parse JD: "what do they actually want?" | Tier-1 LLM | Inference required. |
| Decide Go/No-Go vs config rules | Tier-1 LLM (rules in prompt context) | Rules are concise; LLM does the matching. |
| ATS keyword overlap score | Python (`bin/ats_keyword_score.py`) | Pure mechanical overlap. |
| ATS semantic match | Tier-1 LLM | Synonyms and conceptual overlap. |
| Rank bullets by JD relevance | Tier-1 LLM | Cheap; needs judgment. |
| Rewrite bullets for keywords | Tier-2 LLM | Voice and persona matter. |
| Inject keyword into a bullet | Python | If the LLM has already chosen the keyword, putting it in is a string op. |
| Assemble resume from bullets + template | Python | Layout is deterministic. |
| Convert MD → DOCX | Python (`python-docx` or pandoc) | Deterministic. |
| Write cover letter | Tier-2 LLM | Pure narrative. |
| Coach interview answers | Tier-2 LLM | Conversational nuance. |
| Decide which STAR story to map to a question | Python pre-filter (script) → Tier-1 LLM final pick | Cheap shortlist; cheap LLM choice. |
| Validate config files | Python | JSON Schema. |
| Detect duplicates in tracker | Python | Set membership. |
| Summarize a session | Tier-1 LLM | Compression task. |
| Decide whether to apply (overall judgment) | Human, surfaced by `director` agent | The system's job is to inform, not to decide. |

### Worked edge cases

**"Should the JD parser be Python or LLM?"** Both. `bin/parse_jd.py` runs first — it succeeds on most clean JDs (regex for salary, NER for company/location, structured-list parsing for requirements). On failure or ambiguity, the agent falls back to `extract-jd-fields` (Tier-1 LLM). Cost: $0 most of the time, $0.05 when needed. Net savings vs LLM-always: 70-80%.

**"Why isn't bullet-injection an LLM task?"** Because by step 3 of the tailor agent, an LLM has already decided *which* keywords to inject. Step 4 is "find the bullet about Active Directory and append `(Entra ID, hybrid identity)` if not already present." That is a string operation. Asking an LLM to do it costs tokens, risks rewording the rest of the bullet, and is non-deterministic.

**"Can a script do the whole resume?"** No. Bullet rewriting requires preserving voice, dovetailing with the persona, and choosing which 5 of 12 bullets to include. That's judgment. But the surrounding 80% (assembly, conversion, frontmatter update, packaging) is mechanical and shouldn't pay LLM tokens.

---

## 10. Python script specification

Every script in `bin/` follows the same contract. This makes them composable from the TUI, agents, and the shell.

### Contract

- **Invocation:** `python bin/<name>.py [args] [--flag]`. Args are positional or `--key=value`. No environment-variable surprises (env vars only for secrets like API keys).
- **Stdin/Stdout:** When the script consumes a document (e.g. `parse_jd.py`), it reads the document from stdin. When it produces structured data, it emits a single JSON object to stdout. Logs go to stderr.
- **OS-agnostic:** Path manipulation via `pathlib`. No shell-outs to OS-specific binaries unless behind a feature flag (e.g. `pandoc` is optional).
- **Exit codes:** `0` success, `1` user error (bad input), `2` system error (missing dep), `3` validation error.
- **Output schema (every script):**

```json
{
  "success": true,
  "message": "JD parsed",
  "output_path": "vault/300-Applications/acme-corp/job-analysis.md",
  "data": { "...structured payload..." },
  "warnings": ["salary not found, gate skipped"],
  "cost_usd": 0.0,
  "duration_ms": 142,
  "tool_version": "3.0.0"
}
```

### Reference scripts (with concrete spec)

#### `bin/md_to_docx.py`

- **Args:** `--input PATH --output PATH [--template PATH] [--format ats-friendly|standard]`
- **Behavior:** Uses `python-docx`. The template is a styled `.docx` — script substitutes content into named ranges. ATS-friendly format strips fancy text boxes, uses sans-serif, plain bullets.
- **Errors:** Returns exit 3 if Markdown parsing fails. Returns exit 2 if `python-docx` not installed (and prints `pip install` hint).
- **Followup:** Agent prompts user: *"Resume saved to {path}. Open and verify formatting? (Y/n)"* — a real eyes-on check before submission, since DOCX rendering varies.

#### `bin/docx_to_md.py`

- **Args:** `--input PATH --output PATH`
- **Behavior:** `python-docx` for structure + `mammoth` for fidelity if available. Preserves headings, lists, bold/italic. Drops images (warning) since resumes shouldn't have them.

#### `bin/md_to_pdf.py`

- **Args:** `--input PATH --output PATH [--engine weasyprint|reportlab|pandoc]`
- **Behavior:** Default engine is `weasyprint` (CSS-driven, deterministic). Falls back to `reportlab` if weasyprint missing. Pandoc is opt-in (heavy dep).

#### `bin/frontmatter_set.py`

- **Args:** `--path PATH --set key1=val1 key2=val2 ... [--unset key3 key4]`
- **Behavior:** Reads the file, parses frontmatter via `python-frontmatter`, applies edits, writes back. Validates against the schema declared in the frontmatter's `type` field. Preserves body bytes exactly.
- **Why this exists:** Without it, every frontmatter edit is an LLM round-trip and a chance to corrupt the file.

#### `bin/parse_jd.py`

- **Stdin:** raw JD text.
- **Args:** `--source linkedin|indeed|... [--strict]`
- **Behavior:** Regex for salary ranges, currency-aware. spaCy NER for company/role/location. Heuristic section detection for "Requirements" / "Nice to have." Returns confidence scores. `--strict` causes exit 3 if any field's confidence < 0.7 — caller can then escalate to LLM.

#### `bin/ats_keyword_score.py`

- **Args:** `--resume PATH --jd PATH [--top-n 50]`
- **Behavior:** Tokenizes both. Extracts unigrams + bigrams. Filters by stopwords + a domain dictionary. Computes weighted overlap score (0-100). Reports missing high-priority keywords.
- **Why it exists:** ATSes do literal matching. A Python score gives a free baseline; the LLM is invoked only when the script's score is borderline.

#### `bin/vault_lint.py`

- **Args:** `[--fix]`
- **Behavior:** Walks `vault/`, validates every `.md` frontmatter against schemas based on the `type:` field. Reports broken `[[wikilinks]]`, missing tags, status codes outside the legend. `--fix` does safe repairs (canonicalize tag casing, fill missing `last_updated`).

#### `bin/health_check.py`

- **No args.** Prints a diagnostic table: Python version, required deps, optional deps (Playwright, Ollama, pandoc), API keys present, vault structure validation, scratch dir writable, last successful run.

#### `bin/doctor.py`

- Interactive. Calls `health_check`, then for each warning offers a fix (`pip install`, `playwright install`, etc.). Logs all actions.

---

## 11. Document conversion (MD ↔ DOCX ↔ PDF)

The conversion layer has three jobs: produce a polished PDF that looks professional under recruiter and ATS scrutiny, produce a parallel DOCX that ATS parsers prefer, and **enforce a two-page limit** without silently mangling content. Conversions are scripts (§10), not skills — but the *page-fit policy* lives in the agent so it can ask for human input.

### 11.1 Engine strategy: MD → HTML → PDF

A direct MD → PDF (e.g. `reportlab`) gives you almost no layout control. A staged **MD → HTML → PDF** path gives you full CSS — fonts, spacing, page breaks, widow/orphan control, kerning — and is fully deterministic.

```
master-resume.md  ──►  resume.html  ──►  resume.pdf
                  │              │
                  │              └─ WeasyPrint (CSS Paged Media)
                  └─ Markdown-it-py + custom renderer (sectioned HTML)

master-resume.md  ──►  resume.docx
                  │
                  └─ python-docx + styled template (Heading/Body/Bullet styles)
```

**Why WeasyPrint (Python) over alternatives:**

| Engine | Pros | Cons | Use? |
|---|---|---|---|
| `reportlab` | Pure Python | Layout via primitives, no CSS | Fallback only |
| `WeasyPrint` | CSS Paged Media spec, deterministic, no headless browser, real `@page` rules, footnote/widow control | Slightly heavier install | **Default** |
| `pandoc` + `wkhtmltopdf` | Familiar | Two binary deps; rendering varies by version | Opt-in |
| `Playwright` (Chromium → PDF) | Browser-grade fidelity | 300+ MB; security surface; overkill | Opt-in for high-end portfolio |
| LaTeX (via `pandoc`) | Typographic apex | Steep learning curve; LaTeX install; over-styled | Opt-in for academia/finance |

WeasyPrint is the default; the others are opt-in via `config/app.yaml` → `conversion.pdf_engine`.

### 11.2 Style system

Resume styling is *configuration*, not code. A new top-level folder:

```
assets/resume-styles/
├── README.md
├── default/
│   ├── resume.css                  ← @page rules, typography, spacing
│   ├── resume.html.j2              ← Jinja template (Markdown sections → HTML structure)
│   └── resume.docx                 ← Word template w/ named styles matching the CSS
├── compact/
├── classic-serif/
└── tech-modern/
```

Each style provides a `.css` for PDF and a `.docx` for Word. They are *paired* — the named styles in the DOCX template match the CSS classes (`Heading 1` ↔ `h1`, `Body` ↔ `p`, `Bullet` ↔ `li`). The user selects via `config/user.yaml` → `preferences.resume_style: default`.

**Critical CSS bits** (excerpt of `default/resume.css`):

```css
@page {
  size: Letter;
  margin: 0.55in 0.65in 0.55in 0.65in;
  /* defines the printable area for two-page enforcement */
}
:root {
  --font-body:    "Source Sans 3", "Helvetica Neue", Arial, sans-serif;
  --font-heading: "Source Sans 3", "Helvetica Neue", Arial, sans-serif;
  --fs-body:    10.5pt;
  --fs-h1:      18pt;
  --fs-h2:      12pt;
  --lh-body:    1.30;
  --gap-section: 0.45em;
}
body { font: var(--fs-body)/var(--lh-body) var(--font-body); }
h1   { font-size: var(--fs-h1); margin: 0 0 0.1em; letter-spacing: -0.01em; }
h2   { font-size: var(--fs-h2); text-transform: uppercase; letter-spacing: 0.06em;
       border-bottom: 0.6pt solid #444; margin: var(--gap-section) 0 0.25em; }
ul   { margin: 0.1em 0 var(--gap-section) 1.05em; padding: 0; }
li   { break-inside: avoid; orphans: 2; widows: 2; }
.role-line { display: flex; justify-content: space-between; }
@media print { a { color: inherit; text-decoration: none; } }
```

The CSS variables are the **knobs** the page-fit algorithm tunes (§11.3).

### 11.3 Two-page enforcement

This is non-trivial. Aggressive auto-shrinking produces unreadable resumes; aggressive content cuts produce dishonest ones. The right algorithm tries *typographic* compression first, then asks the human.

```
┌─────────────────────────────────────────────────────────┐
│  Render resume.pdf with default style.                  │
│  Use pypdf or weasyprint API to count pages.            │
└──────────────────────┬──────────────────────────────────┘
                       │
                  pages == 2?
                  /         \
               yes           no
                │             │
                ▼             ▼
            ✓ done       pages == 1?
                          /         \
                       yes           no (>2)
                        │             │
                        ▼             ▼
                ┌──────────────┐   ┌─────────────────────────────┐
                │ Acceptable.  │   │ Compress in stages, re-render│
                │ Optionally   │   │ until ≤2 pages or stage 4.   │
                │ pad spacing. │   └──────────────┬──────────────┘
                └──────────────┘                  │
                                                  ▼
                              ┌──────────────────────────────────────┐
                              │ Stage 1: tighten line-height 1.30→1.22│
                              │ Stage 2: -0.5pt body font (10.5→10)   │
                              │ Stage 3: -0.05in margins              │
                              │ Stage 4: -0.5pt again (10→9.5)        │
                              │ — STOP at minimums (9.5pt, 0.45in,   │
                              │   line-height 1.18)                   │
                              └──────────────┬───────────────────────┘
                                             │
                                       still >2?
                                          /  \
                                       yes    no
                                        │      │
                                        ▼      ▼
                          ┌──────────────────┐ ✓ done, log compression level
                          │ Surface to user. │
                          │ Show page-3      │
                          │ overflow.        │
                          │ Suggest cuts     │
                          │ (lowest-ranked   │
                          │ bullets first).  │
                          └──────────────────┘
```

**Implementation:** `bin/md_to_pdf.py --max-pages 2 --auto-fit`. The script renders at progressively tighter CSS-variable values (overriding the variables via inline `<style>` injection — no edits to user CSS files), counts pages after each render, and stops at the first fit. Output JSON includes `compression_stage: 0..4` and `final_metrics: {fs_body, line_height, margins}` so the agent can log it. If stage 4 still overflows, the script returns `success: false, reason: "overflow_after_max_compression", overflow_lines: [...]` and the agent escalates to a human-in-the-loop prompt that lists the lowest-ranked bullets (using output from `bullet-rank`) as cut candidates.

**One-page mode** is the same algorithm with `--max-pages 1` for entry-level/junior versions. The system supports both.

### 11.4 DOCX path

Markdown → DOCX uses `python-docx` with a *style-bound template* (`assets/resume-styles/default/resume.docx`). The script never writes raw paragraphs — it walks the Markdown AST and applies the matching named style for each node. This is what makes the DOCX look like the PDF.

For more flexible templating (variable substitution, conditional sections), `docxtpl` (Jinja for DOCX) is supported as an opt-in path.

**ATS-safe DOCX rules** baked into the template and `bin/md_to_docx.py`:

- No text boxes, no tables for layout (tables are OK for actual tabular data).
- No headers/footers with content (some ATSes drop them).
- Bullets use Word's native list style, not "•" + tab.
- Hyperlinks rendered as Word hyperlinks (clickable in the docx, plain-text in ATS extraction).
- One font family across the document (some ATSes mishandle font switches).
- No images (icons, photos) in the master template.

### 11.5 Pre-submission preview

After every conversion, the TUI surfaces a **preview pane** before the agent reports success. The preview reads:

> *Resume rendered: 2 pages, compression stage 1 (line-height tightened from 1.30 → 1.22). Visual preview: [P]review PDF in default app, [O]pen DOCX, [D]iff vs master, [A]ccept, [R]eject and re-tailor.*

This is the "ask the user for feedback after conversions" requirement from your original prompt, wired into the TUI rather than buried in a Yes/No prompt.

### 11.6 Round-trip and import

- **DOCX → MD** uses `mammoth` for fidelity (preserves headings/lists) with `python-docx` fallback.
- The system **never round-trips the master resume through DOCX.** The DOCX is always a *derivative* regenerated from `master-resume.md`. Editing the DOCX directly is not supported (the next agent run will overwrite it).
- The `normalize-resume` skill runs once during onboarding to import an external DOCX into a clean Markdown master; thereafter, master is the source of truth.

---

## 12. Website-crawling subsystem

Optional (`features.scrapers: false` by default). Designed to be safely ignored at first install.

### Stack

Playwright (Python — keeps the rest of the system in one language). Three reasons over Node Playwright: shared deps with the rest of `bin/`; cleaner integration with our state envelope; `playwright-stealth` plugin available.

### Architecture

```
config/portals.yaml            ← user config
   │
   ▼
scrapers/_common/browser.py    ← Playwright fixture (rate-limit, stealth, retry)
   │
   ├── scrapers/greenhouse/scraper.py  → greenhouse-specific selectors
   ├── scrapers/lever/scraper.py
   ├── scrapers/ashby/scraper.py
   └── scrapers/custom/scraper.py      → falls back to readability + LLM extraction
   │
   ▼
scrapers/storage/jobs-2026-04-24.jsonl  ← one job per line, dedup'd
   │
   ▼
agents/intake (per job, in batch)       ← user reviews, picks, applies
```

### `config/portals.yaml`

```yaml
enabled: false                           # master switch
schedule: { enabled: false, cron: "0 9 * * *" }   # optional cron via system cron / Task Scheduler
rate_limit:
  requests_per_minute: 10
  jitter_seconds: [2, 8]
user_agent_pool:
  - "Mozilla/5.0 ... rotation A"
  - "Mozilla/5.0 ... rotation B"
respect_robots_txt: true
portals:
  greenhouse:
    enabled: true
    boards:
      - { company: stripe,  slug: stripe }
      - { company: anthropic, slug: anthropic }
    filters:
      title_includes: ["staff", "principal", "engineer", "manager"]
      title_excludes: ["software", "ML"]
      salary_min: 180000
      remote_only: false
  lever:
    enabled: false
  ashby:
    enabled: false
  custom_urls:
    enabled: true
    urls:
      - "https://example.com/careers"
auto_apply:
  enabled: false                        # this should default off forever
  require_confirm: true
auth:
  enabled: false                        # most boards don't need login
  credential_store: keyring             # OS keyring (macOS Keychain / Windows Credential Manager / Secret Service)
```

### Anti-bot, ethics, and safety

- **`respect_robots_txt: true`** by default. The scraper aborts on disallow.
- **Rate limit + jitter:** never burst. Default 10 req/min, with 2-8s jitter.
- **No login by default.** Optional credential storage is OS-keyring only — never plaintext on disk.
- **Auto-apply is permanently OFF in defaults.** Even when enabled, it requires user confirmation per submission. The system is a sourcing tool, not a spammer.
- **Scraped data sits in `scrapers/storage/jobs-*.jsonl`** for the user to review. Promotion to an Application requires explicit `intake` agent invocation.

### Failure modes addressed

- **Selector drift:** Each portal scraper version-pins selectors in `selectors.yaml`. On extraction failure, the scraper writes the raw HTML to `scrapers/storage/_failed/` and falls back to readability + LLM extraction (tier-1).
- **Captcha:** if detected, abort and notify. We do not solve captchas.
- **Bot detection:** stealth plugin enabled by default; if a portal banner appears, sleep + back off. If repeated, disable that portal automatically.

---

## 13. TUI — primary user interface

In v3.0 the TUI was an "orchestration surface." In v3.1 it is the **primary user interface**: integrated AI chat, drill-down navigation, hotkey-driven skill/script invocation, theming, inline charts, and live run progress. The Obsidian vault remains the rich data view (and is unmatched for note editing/linking), but the TUI is where you spend the working session.

### 13.1 Framework choice — five evaluated

| Framework | Lang | Rendering | Strengths | Weaknesses | Fit here |
|---|---|---|---|---|---|
| **Bubble Tea** (charmbracelet) | Go | Elm-style MVU | Beautiful out-of-box; static binary; great component lib (Bubbles, Lipgloss) | Go isn't the rest of your stack; harder data sharing across IPC | Strong candidate if you can accept a polyglot codebase |
| **Textual** | Python | CSS-driven, async, mouse, **`textual serve` to browser** | Same language as the rest; reactive; can render the same UI in a real browser for free; widget ecosystem | Slower cold start than Go; needs a modern terminal | **Recommended** |
| **Ratatui** | Rust | Immediate-mode | Fastest; tiniest binary | Rust learning curve; smaller ecosystem | Overkill unless you want Rust elsewhere |
| **Ink** | Node/JS | React for terminal | Familiar to web devs | Adds Node runtime; perf is mediocre | Skip |
| **Charm Gum** | Go | Forms only | Best-in-class wizard prompts in 5 lines | Not a full TUI — just prompts | **Use alongside** for wizards |

**Recommendation: Textual**, for three reasons that matter given how you want to use it:

1. **Same language end-to-end.** A button press in the TUI is a Python function call into `runtime.kernel.invoke_agent(...)`. No serialization layer, no protocol drift, shared types and validators.
2. **Browser fallback for free.** `textual serve` exposes the same UI as a local web app accessible from your phone or another laptop. This is the bridge to your "should we use a web app instead" question — see §13.5.
3. **CSS-driven theming.** Themes are CSS files. You can ship `themes/dark.tcss`, `themes/light.tcss`, `themes/solarized.tcss`, `themes/nord.tcss` and switch at runtime. Easy to extend.

Use **Charm Gum** (Go binary, 12 MB, vendored) for the setup wizard only — its prompt UX is best-in-class and the wizard is one-shot.

### 13.2 Application layout

The TUI is a four-zone layout. Same layout in TUI mode and `textual serve` browser mode.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Career Companion v3   ◐ dark   $0.42/$5.00 today   [F1] help  [F10] quit   │← 1: status bar
├────────────────┬─────────────────────────────────────────┬───────────────────┤
│                │                                         │                   │
│  ▸ Dashboard   │                                         │  💬 Chat          │
│  ▸ Pipeline    │     ┌─ Pipeline (12 active) ─────────┐ │  ─────────────    │
│  ▾ Companies   │     │ acme-corp   🟢 Resume Ready 87 │ │  > what should   │
│    ▸ acme-corp │     │ stripe      🟡 Skills Approved │ │   I work on?      │
│    ▸ stripe    │     │ netflix     ⏳ Awaiting Resp.  │ │                   │
│    ▸ netflix   │     │ ...                             │ │  3 follow-ups    │
│  ▸ Inbox       │     └────────────────────────────────┘ │  due this week.   │
│  ▸ Stories     │                                         │                   │
│  ▸ Skills      │     [n] new intake  [a] apply  [r]     │  Want me to       │
│  ▸ Stats       │     research  [/] search  [?] more     │  draft them?      │
│  ▸ Scrape      │                                         │                   │
│  ▸ Settings    │     ┌─ Funnel (last 30d) ────────────┐ │  [Y] yes  [n] no │
│                │     │ Apl→PS  20% ███▌                │ │                   │
│  ─────────     │     │ PS→Tch  50% █████               │ │                   │
│  📊 $4.18 wk   │     │ Tch→Off 20% ▌                   │ │                   │
│  🪙 12k toks   │     └────────────────────────────────┘ │  ─── chat ───────│
│                │                                         │  > _              │
├────────────────┴─────────────────────────────────────────┴───────────────────┤
│  ⏵ apply acme-corp  step 4/8 bullet-rewrite  ███████░░  $0.18  12s elapsed │← 4: run progress
└──────────────────────────────────────────────────────────────────────────────┘
   ↑ 2: nav (drill-down)         ↑ 3: main (context-sensitive)         ↑ 3b: chat
```

The four zones:

1. **Status bar** (top) — theme toggle, today's spend vs cap, global hotkeys.
2. **Navigation tree** (left) — drill-down into Companies → `<slug>` → actions; also Inbox (scraped jobs awaiting triage), Stories, Skills, Stats, Scrape, Settings.
3. **Main pane** (center) — context-sensitive view depending on nav selection. Shows tables, charts, file previews, agent-run consoles.
4. **Chat panel** (right, collapsible) — always-available conversation with the configured model. Routed through `runtime/adapters/`. The chat has *tool access* to all skills and scripts: when you ask "rewrite the third bullet for the Acme resume," it doesn't just talk back — it invokes `bullet-rewrite` and shows the diff.
5. **Run progress strip** (bottom) — visible whenever an agent is running. Shows current step, model, cost-so-far, elapsed.

### 13.3 Drill-down navigation

The nav tree is a real tree, not a flat list. Selecting a node opens a context-aware action menu. Example for a company:

```
▾ Companies
  ▾ acme-corp                     ← selected
      📄 Job Analysis           [enter]
      📝 Tailored Resume        [r]
      💌 Cover Letter           [c]
      🎤 Interview Guide        [i]
      📊 ATS Report             [a]
      ─────────────
      Actions:
      [w] Write/refresh resume
      [e] Re-evaluate ATS
      [l] Draft cover letter
      [u] Update outcome (NL: "got phone screen for Tuesday")
      [p] Package & export
      [d] Delete (archive)
```

Each action either invokes an agent (`apply`, `evaluate`, `outcome`) or opens an editor pane. The hotkey letters are configurable in `config/app.yaml` → `tui.keymaps`.

### 13.4 The chat panel

This is the part most users will use most. Design properties:

- **Model-agnostic.** Routes through `runtime/adapters/` per `config/models.yaml`. You can switch model mid-conversation via `[F2]`.
- **Context-aware.** When the cursor is on `acme-corp` in the nav, the chat injects that company's `job-analysis.md`, the JD, and the current resume into the system context (token-budgeted — the kernel truncates if needed).
- **Tool-using.** The chat is a *thin agent*. The model can call any registered skill or script as a tool and the result lands in the chat as an inline result card (PDF preview, frontmatter diff, score chart). This is what makes the TUI feel alive vs. a glorified prompt.
- **Conversation memory.** Each chat session is saved to `vault/500-Journal/<date>/chat-<id>.md` so you can go back and reference what you said.
- **Cost-visible.** Each turn shows running cost (`+$0.04`). Exceeds the per-run cap → kernel refuses, chat surfaces the dialog.
- **Slash commands.** `/apply acme`, `/intake`, `/audit`, `/theme nord`. Slash commands route directly to agents, bypassing the LLM.

### 13.5 Theming

Textual themes are CSS files. The system ships:

- `themes/dark.tcss` (default)
- `themes/light.tcss`
- `themes/solarized.tcss`
- `themes/nord.tcss`
- `themes/high-contrast.tcss` (accessibility)

Switch via `[F3]` or `/theme <name>`. Custom themes go in `vault/_meta/themes/` and are auto-discovered. Theme variables (`$primary`, `$accent`, `$success`, etc.) are documented so you can fork.

### 13.6 Charts and data visualization in the terminal

Three tiers, depending on how rich the chart needs to be:

| Tier | Tech | What it does | When |
|---|---|---|---|
| Inline | Sparklines + Rich progress bars + bar gauges (`█▌▎`) | Funnel %, ATS scores, daily spend | Always |
| Mid | `textual-plotext` (plotext-based ANSI plots) — line, bar, scatter, histogram | Conversion-over-time, cycle-cost histograms | When the dashboard or stats view is open |
| High | `textual serve` → browser → real Plotly/Chart.js charts | Funnel breakdowns, time-to-response heatmaps, anything print-worthy | When you want a screenshot-quality chart |

The same `Stats` data source feeds all three. `runtime/stats.py` computes the data; the TUI picks the renderer that fits the available space.

For genuinely rich graphics inside a terminal, `kitty`/`iTerm2`/`WezTerm` support inline images via the Kitty Graphics Protocol; `textual-image` opt-in renders matplotlib PNGs inline if your terminal supports it. This is the "want a beautiful chart in the TUI" path. For *consistent* beauty across machines, use `textual serve`.

### 13.7 Run progress UX

When an agent runs, the bottom strip shows live progress and the main pane (if you're on that company's view) shows the live step log. Each step writes to `.runs/<run-id>/<NN>_<step>.yaml`; the TUI tails the run via Textual reactive bindings on the runtime's event bus. Crash → progress strip turns red, click for traceback. Resume → kernel sees the manifest and continues; TUI shows "resumed at step 5/8."

### 13.8 Command surface

```
career                       launch full TUI
career chat                  chat-only mode (no nav, just AI)
career setup                 first-run wizard (Gum)
career apply <slug>          run apply agent (works with or without TUI; emits same events)
career intake                paste JD (TUI modal in interactive mode, stdin in pipe mode)
career outcome <slug> "..."  NL outcome update
career audit                 vault drift audit (§14.5)
career doctor                self-diagnostic
career export <slug>         package application
career scrape                run enabled scrapers
career stats                 print pipeline stats (no TUI)
career theme <name>          switch theme
```

All of these are thin wrappers around the same Python entry points the TUI uses — so an automation user can pipe shell commands without touching the UI.

### 13.9 Accessibility and graceful degradation

- Pure-keyboard workflow always available; mouse is optional.
- The TUI degrades to a non-interactive mode if `stdout` is not a TTY (running under cron, CI, etc.) — the run still produces the same artifacts.
- Logs are JSONL so screen readers can read them through any text-friendly viewer.
- The high-contrast theme passes WCAG AA contrast.

---

## 13.5 TUI vs GUI vs Local Web App — long-term path

This is the "is it worth looking into a self-contained GUI app or local web server instead?" question. The answer depends on what you optimize for. Here's the tradeoff space:

| Option | Build cost | Polish ceiling | Cross-device | Charts/PDF preview | Distribution | Best fit |
|---|---|---|---|---|---|---|
| **TUI (Textual)** | low (~30-50 hrs MVP) | medium — terminal limits | terminal only | ASCII good, real charts via `textual serve` browser | `pipx install` | You today |
| **TUI + `textual serve`** | low + 5 hrs | medium-high — browser rendering | yes (LAN) | real Plotly, real PDF preview | same install | You in a few weeks (recommended bridge) |
| **Native GUI** (PyQt6 / Tauri / wxPython) | high (~150-300 hrs MVP) | very high — pixel-perfect, native widgets | one machine | full | platform installer | Eventually if you ship to non-tech users |
| **Local web app** (FastAPI + HTMX or Svelte) | medium (~100-200 hrs MVP) | very high — every CSS trick available | yes (LAN, mobile) | full + native PDF embed | `docker run` or `pipx run` | Likely your endpoint |
| **Web app + native shell** (Tauri wrapping the web app) | medium-high | very high | one machine + LAN | full | platform installer | If you ever distribute |

### Recommendation: a 3-stage path

```
Stage 1   ─►   Stage 2   ─►   Stage 3 (optional)
  TUI         TUI + serve     Local web app (FastAPI)
  ─────       ──────────      ────────────────────
  weeks 1-8   month 3-4       month 6+
```

**Stage 1 — TUI (Textual).** Get the whole agent layer working. Live with terminal-grade UI. This is the v3.1 plan as written.

**Stage 2 — `textual serve` browser mode.** Free upgrade. Opens the door to richer charts and a phone-accessible dashboard. Same code.

**Stage 3 — Promote to FastAPI + a real frontend.** Only do this if you find Stage 2 limiting (you want pixel-perfect resume preview, you want to click into a PDF and see it inline, you want to run it on a server and access it from anywhere). The agent layer doesn't change at all — only the interface layer does. You'd add `runtime/web/` (FastAPI routes that wrap the same `kernel.invoke_agent`) and a thin frontend (HTMX is the lowest-effort path; Svelte is the highest-polish-per-line-of-code path). Tauri-wrap it later if you want a single desktop binary.

### Why I don't recommend starting with a web app

- Auth and CSRF for a *local* app are a tax. Your TUI has none of this overhead.
- A web frontend is a real frontend project — even with HTMX it's days of work that the TUI gets for free.
- Once an LLM is involved, streaming partial output to a browser is a real engineering effort. Textual's reactive bindings handle it natively.
- You can always promote later. None of the agent or skill code changes.

### Why I don't recommend a native GUI ever, unless you distribute

For a personal tool, native GUIs cost a lot for very little marginal value over the TUI + browser combo. The exception is if you ship to non-tech family members or coworkers, in which case Tauri-wrapping the web app is the right answer.

### Decision triggers — when to advance

You're ready for Stage 2 when: the TUI works, you wish you could see the resume PDF inline, you want to check the dashboard from your phone.
You're ready for Stage 3 when: `textual serve` feels too constrained (you want polished charts, multi-user access, OAuth callbacks for portals).

---

## 14. Logging, backups, schema validation

### Logging

JSONL, four streams, gitignored:

| File | Stream | Example |
|---|---|---|
| `logs/app.log` | All events | `{"ts":"...","level":"INFO","event":"agent_start","agent":"apply","run_id":"..."}` |
| `logs/ai-calls.log` | Every LLM call | `{"model":"...","skill":"bullet-rewrite","input_tokens":3200,"output_tokens":1100,"cost_usd":0.18}` |
| `logs/runs.log` | One line per agent run | `{"run_id":"...","agent":"apply","status":"success","total_cost_usd":1.42,"duration_s":92}` |
| `logs/errors.log` | Errors with traceback | `{"error":"...","traceback":"..."}` |

Rotation: daily, 90-day retention. Archived to `logs/archive/` monthly.

### Backups

- **Daily snapshot:** `backups/daily/vault-2026-04-24.tar.gz` (vault + config). 30-day retention.
- **Weekly full:** `backups/weekly/full-2026-W17.tar.gz` (vault + config + applications + logs). 12-week retention.
- **Pre-mutation snapshot:** before the migration script and before any `vault_lint.py --fix` run, an explicit one-shot backup is taken.
- **Restore:** `python bin/restore.py --backup PATH [--dry-run]` extracts to a sibling temp dir first, diffs against current, asks for confirmation.

### Schema validation

All schemas in `config/schema/` (JSON Schema draft 2020-12). Validation happens at:

- App startup (config/*.yaml)
- Vault entry on every read by the runtime (frontmatter)
- Every skill output (kernel rejects invalid)
- Every script output (`success: bool, ...` envelope)
- `bin/vault_lint.py` for batch validation

Schema errors are explicit (path + expected + actual) and recovery suggestions are printed when possible.

---

## 14.5 Output validation & drift detection

**The problem.** LLMs drift. Even with `temperature: 0`, the same prompt can produce subtly different output across runs. Worse: an output that *passes* schema validation can still be semantically wrong — bullets renamed, sections silently dropped, a metric in the master resume rewritten in a way the user wouldn't approve. Without an explicit validation layer, drift accumulates over weeks until the master resume no longer matches reality. This section adds the safety net.

### 14.5.1 The four classes of drift

| Class | Example | Detection |
|---|---|---|
| **Structural drift** | Frontmatter `status` field deleted; H2 heading hierarchy broken; bullet count drops from 12 → 8 silently | Schema check + structural diff |
| **Sentinel drift** | User's name, email, phone, or canonical job titles altered | Sentinel-content check |
| **Semantic drift** | A bullet's metric reworded ("38%" → "significantly"); a tool name "softened" ("Okta" → "identity provider") | LLM-as-judge against master |
| **Promotion drift** | Scratch state that should have been promoted to the vault wasn't (or vice versa) | Manifest reconciliation |

### 14.5.2 The `verify-output` skill

Every agent's last step is a fresh-context invocation of the `verify-output` skill. It receives:

- The expected output schema and the actual file just written.
- The "before" snapshot of the file (from `.runs/<run-id>/snapshots/`).
- A list of sentinels (canonical strings that must remain unchanged — pulled from `vault/200-Profile/master-resume.md` frontmatter and `config/career.yaml`).
- The agent's stated intent (e.g., "Tailor resume for acme-corp; preserve all metrics; re-rank bullets; inject keywords [...]").

It returns:

```yaml
verified: true | false
checks:
  - { name: schema_valid,           passed: true }
  - { name: sentinel_strings,       passed: true,  notes: "name, email, 5 metrics intact" }
  - { name: structural_consistency, passed: true,  notes: "12 bullets retained" }
  - { name: heading_hierarchy,      passed: true }
  - { name: diff_size_guard,        passed: true,  notes: "47 lines changed (≤ 80% threshold)" }
  - { name: semantic_intent_match,  passed: true,  notes: "all rewrites map to declared intent" }
warnings: []
errors: []
suggested_action: accept | revert | ask_user
```

If `verified: false`, the kernel **does not promote scratch to vault.** It reverts to the snapshot, writes the diff and verification report to `.runs/<run-id>/verification-failure.md`, and the agent surfaces a TUI dialog: *"verify-output flagged 2 issues. [V]iew diff, [O]verride and accept, [R]evert and re-run, [E]dit manually."*

### 14.5.3 Validation tiers

Not every check needs an LLM. Most don't.

| Tier | Check | Owner | Cost |
|---|---|---|---|
| 0 | File written, non-empty, parseable | Python | $0 |
| 1 | Frontmatter schema valid | Python (jsonschema) | $0 |
| 2 | Sentinel strings present (name, email, key metrics) | Python (substring match) | $0 |
| 3 | Structural invariants (heading count, bullet count within range, list integrity) | Python | $0 |
| 4 | Diff size guard (block "rewrite of more than X% of file") | Python | $0 |
| 5 | Semantic intent match — does the change reflect the agent's stated intent? | Tier-1 LLM, $0.02-0.05 | only if 0-4 pass and the change is "tier-2 sourced" |

Tiers 0-4 are mandatory after every write. Tier 5 is conditional: it runs only when a Tier-2 LLM produced the change (because Tier-2 changes are higher-stakes and worth the cheap follow-up validation). For purely script-driven mutations (frontmatter set, keyword inject, format), Tier 0-4 are enough.

This means typical verification adds **$0.00** to most operations and **$0.02-0.05** to a tailor run — versus an unbounded cost of corrupted master resume.

### 14.5.4 The vault audit (`career audit`)

`bin/vault_audit.py`. Runs on demand (TUI key, slash command) and optionally on schedule (Sunday 6pm by default). Walks the entire vault and produces a report:

```
$ career audit

Vault audit — 2026-04-24 19:02
─────────────────────────────────────────────────────────────────────
✓ 47 markdown files scanned
✓ 47/47 frontmatter schema valid
✓ Master resume sentinels intact (name, email, 12 metrics)
✓ Skills master tier rules consistent with config/career.yaml
✗ 2 issues found:

  [WARN] vault/300-Applications/lvt/job-analysis.md
         status: "🟡 Skills Approved" but ats_score not set after 7 days.
         Suggest: re-run evaluate or archive.

  [ERROR] vault/300-Applications/asm/resume-tailored.md
         Missing canonical bullet "Forest Repair" (sentinel from master).
         Last run: 2026-04-22 (apply agent, completed).
         Suggest: revert from .runs/2026-04-22T...__apply_asm/snapshots/, or accept and update master.

Cost: $0.00 (no LLM checks needed)
Run time: 3.4s
```

The audit is deterministic and free. It catches drift that slipped past `verify-output` (e.g., because the user manually edited a vault note in Obsidian and then a later agent run propagated the change into a derivative).

### 14.5.5 Snapshots & reverts

Before every write to the vault, the agent's wrapper (in the kernel) takes a snapshot to `.runs/<run-id>/snapshots/<path-with-slashes>.before`. Snapshots are kept for the run's lifetime and archived with the run when sessions close. Reverts are mechanical:

```
career revert <run-id> [--paths PATH ...]
```

Restores the snapshot to its original location. The TUI offers this as a one-key option after a verify-output failure.

### 14.5.6 Why this is in the architecture, not bolted on

Because drift is the failure mode that quietly destroys trust in the system. If you can't trust that "tailor resume" actually preserved your real metrics, you have to manually re-read the output every time — at which point the system has no leverage. The `verify-output` skill + `vault audit` + snapshots make the system **trust-but-verify by default.** The user can disable verification (`config/app.yaml` → `verification.enabled: false`) but it's on by default and worth its very small cost.

### 14.5.7 Skill and agent inventory updates

Adds to §6:

| Skill | Layer | Impl | Tier | Est. cost | Inputs | Outputs |
|---|---|---|---|---|---|---|
| `verify-output` | meta | hybrid (script tiers 0-4, LLM tier 5) | t1 | $0.00–0.05 | before/after files + intent | verification report |

Adds to §7 — every agent's last step before promotion is `verify-output`. The agent contract becomes:

```python
def run(run_id: str, inputs: dict) -> AgentResult:
    state = State(run_id)
    state.write("00_input.yaml", inputs)
    # ... orchestration steps ...
    self.verify_and_promote(state, target_paths=[...])
    return AgentResult(...)
```

Adds `bin/vault_audit.py` to §10 (specification: walks vault, validates, optional `--llm` flag for tier-5 checks, JSON output).

---

## 15. First-run wizard + self-diagnostic

### First-run flow

```
$ career setup
┌────────────────────────────────────────────────────────────┐
│  AI Career Companion v3 — First-time setup                 │
└────────────────────────────────────────────────────────────┘

[1/6] Diagnostic check...
  Python 3.11.9                                          ✓
  python-docx, weasyprint, frontmatter                   ✓
  Optional: pandoc                                       ⚠ not found (install? [y/N])
  Optional: Playwright                                   ⚠ not installed (skipping)
  Optional: Ollama (local LLM)                           ⚠ not installed (skipping)
  Anthropic API key (env CLAUDE_API_KEY)                 ✓
  OpenAI API key (env OPENAI_API_KEY)                    ⚠ not set (Tier-1 fallback unavailable)

[2/6] Vault check...
  vault/ exists                                          ✓
  vault/200-Profile/ has master-resume.md                ✗ missing
  → Import an existing resume? [Y/n]
    Path to .md/.docx/.pdf: ~/Documents/resume.docx
    Importing... (running normalize-resume skill)        ✓

[3/6] Identity & targets... (Gum prompts)
  Name:                Jefferson Beadle
  Email:               jefferson.beadle@gmail.com
  Persona archetype:   Upstream Architect | Stabilizer | (custom)
  Target roles:        Staff Engineer, Principal Engineer, ...
  Salary floor:        110000
  Salary target:       180000
  Tutorial mode:       [Y/n]

[4/6] Models...
  Default Tier-1: claude-haiku-4-5
  Default Tier-2: claude-opus-4-6
  Override? [N/y]

[5/6] Optional features...
  Scrapers (Playwright):     [n/Y]    n
  Scheduled runs:            [n/Y]    n
  Local LLM fallback:        [n/Y]    n

[6/6] Writing config and vault scaffolding...
  config/user.yaml                                       ✓
  vault/100-Strategy/persona.md                          ✓
  vault/200-Profile/master-resume.md                     ✓ (imported)
  vault/200-Profile/skills-master.md                     ✓ (extracted from resume)
  vault/300-Applications/_applications.base              ✓

Setup complete. Try: career intake
```

### Self-diagnostic (`career doctor`)

Same output as `health_check.py`, but interactive: for each failed/warning row, offers a one-keystroke fix.

```
career doctor

✓  Python 3.11.9
✓  python-docx
✗  pandoc                  → install via brew/apt? [y]   running...   ✓
⚠  CLAUDE_API_KEY missing  → paste key? [y]              saved to ~/.config/career/secrets
✓  vault/ valid
✗  vault/.../job-analysis.md schema error: status not in legend
   → repair? [y]                                          fixed
```

---

## 16. Architectural options & trade-offs

### Option A — Single-language Python monorepo

Everything in Python. Textual for TUI, Playwright (Python) for scraping, FastAPI later for web.

- **Pros:** One language. Shared types. Easy to test. Lowest cognitive load.
- **Cons:** Slower startup than Go binaries. Not a static binary. Slightly more memory.
- **Best for:** You. **Recommended.**

### Option B — Polyglot (Go TUI + Python core)

Bubble Tea TUI as a separate binary, talks to Python core via JSON-over-stdio.

- **Pros:** Beautiful TUI, single static binary distribution.
- **Cons:** Two languages. IPC complexity. Harder to share validation logic.
- **Best for:** Eventual distribution to non-technical users.
- **Verdict:** Defer. The TUI layer in v3 is swappable; if you ever ship publicly, port the front-end.

### Option C — Hybrid local + cloud LLM

Add Ollama as a fallback tier. All Tier-1 work goes local; Tier-2 stays cloud.

- **Pros:** ~70% cost reduction. Privacy. Offline-capable extraction/scoring.
- **Cons:** Quality drop on Tier-1 tasks (especially go-no-go and ats-score). Hardware cost (16+ GB RAM, ideally GPU).
- **Best for:** Once the system is stable, as an opt-in via `models.yaml`.
- **Verdict:** Not now. Add behind `features.local_llm: true` after 2-3 months of cloud-only operation lets you measure quality regressions.

### Option D — Web app instead of TUI

FastAPI + React + Postgres.

- **Pros:** Beautiful UI, multi-device, shareable.
- **Cons:** Big surface to build/maintain. Auth, hosting, security. Departs from "Obsidian-as-UI."
- **Verdict:** No. The whole point is Obsidian *is* the rich UI. The TUI is for orchestration.

### Recommendation

**Option A**, with a clean swap path to Option B if/when you distribute. Plan for Option C as a future tier-1 cost optimization.

---

## 17. Self-evaluation — risks, smells, unknown unknowns

I asked: what would I criticize about this design if I were reviewing it for someone else?

### Smells worth naming

1. **State envelope adds friction.** Every skill must declare an output schema. New skills are slower to author. Mitigation: a generator (`career new-skill bullet-rerank`) that scaffolds SKILL.md + schema + a test fixture.
2. **Two writers to the vault (script vs skill) creates a fork.** If a skill writes through the kernel and a script writes directly, who owns the file? Mitigation: rule that *scripts* are vault writers, *skills* go through scripts via the librarian wrapper. Enforced by the kernel forbidding raw file writes from skill outputs.
3. **`.runs/` proliferation.** A run can produce 8-12 files. After a month, `.runs/` has hundreds of folders. Mitigation: `_last` symlink for convenience, automatic compression of runs older than 7 days into `.runs/_archive/<month>.tar.gz`.
4. **Idempotency is hard with non-deterministic models.** Even with `temperature: 0`, model output drifts run-to-run. Mitigation: cache hashed (skill, inputs, model) → output for 24h. Lets you re-run an agent without re-burning tokens during development.
5. **"Phone screen test" is a vibe rule.** The system enforces it via prompt instructions, but the LLM might still produce a borderline rewrite. Mitigation: `red-team-audit` skill explicitly checks every claim against `master-resume.md` and `skills-master.md` and flags anything that wouldn't survive 5 minutes of probing.
6. **Schema evolution.** Frontmatter schemas will change. Mitigation: every frontmatter has `schema_version: 1`; migrations live in `bin/migrate_v0_to_v3.py` and `bin/migrate_v<n>_to_v<n+1>.py` and run automatically on read when versions don't match.

### Things you didn't explicitly ask for that I think you'll want

| Missing | Why you'll want it |
|---|---|
| **Cost/budget guard with hard cap** | One bad prompt loop can rack up $30. `runtime/budget.py` enforces daily/per-run caps; the kernel refuses to invoke a skill that would exceed the cap. |
| **Run cache (24h)** | Lets you re-run an agent during dev without re-paying. Cache key = `(skill, inputs_hash, model)`. |
| **A "dry-run" mode for `apply`** | Generate the plan, estimate cost, ask for confirmation before running Tier-2 calls. |
| **A "diff" view of frontmatter changes before write** | Vault notes are precious; a YAML write should show what changed. `frontmatter_set.py` does this in interactive mode. |
| **A reproducibility seed** | Captured in every state envelope. Lets you re-run a step deterministically (within model limits) for debugging. |
| **Vault git hook** | Pre-commit runs `vault_lint.py`. Catches frontmatter drift before it gets pushed. |
| **A guard against Obsidian-side edits during a run** | If you edit `job-analysis.md` in Obsidian while `apply` is running, the agent's lock prevents concurrent writes — but the human edit silently overwrites. Mitigation: the agent reads-then-locks-then-rereads, and aborts cleanly if it detects external mtime change. |
| **An "outbox" for outreach drafts** | LLM-drafted messages should sit in `vault/400-Recruiters/outbox/` for human review, not auto-send. |
| **Per-application budget** | $2 per `apply` run is the per-run cap; if you tend to apply to 5 jobs/week that's $40/month worst case. Visible in the dashboard. |
| **Test fixtures from real JDs** | `tests/fixtures/jds/` should hold 30+ anonymized real JDs to regression-test skill changes. |
| **A "pin model" toggle per skill** | When a tier-2 model upgrades and outputs change in subtle ways, you want the option to pin a skill to the previous model until you re-validate. |

### Genuine unknown unknowns

These are speculative, but flagging because they bite real systems:

- **LLM provider deprecation.** A model gets sunset mid-job-search. `models.yaml` makes the swap easy in *theory*, but each tier-2 skill has prompt patterns that may behave differently under a new model. Have a regression suite ready.
- **Obsidian sync conflicts.** If you sync the vault between machines (iCloud/Dropbox/Obsidian Sync), concurrent edits on `job-analysis.md` will produce `_conflict_*` files. The runtime needs to detect and surface these.
- **YAML frontmatter encoding edge cases.** Smart-quotes, em-dashes, emoji. The status legend uses emoji. Confirm `python-frontmatter` round-trips them; add tests.
- **Long context window inflation.** As the vault grows, naive "load relevant context" can blow context limits. Build a thin retrieval layer early (vault file list + frontmatter only by default; bodies on demand).
- **Anti-bot escalation.** Greenhouse/Lever change defenses periodically. The scraper layer needs an `--health` mode that periodically validates each portal still works without manual intervention.
- **Model output schema drift.** A model "improves" and starts adding fields. JSON Schema validation must be strict (`additionalProperties: false`) on outputs you parse, or you'll hit silent semantic drift.

---

## 18. Migration plan — v0 → v3

The vault already has real data (master resume, skills, applications, STAR stories). The migration must preserve everything and convert in place rather than rebuild.

### Phase 0 — Prepare (30 min)

```
git checkout -b v3-migration
python bin/backup.py --full --label pre-v3
```

### Phase 1 — Rebuild the shell (1 hour)

- Create `config/`, `runtime/`, `bin/`, `agents/`, `tui/`, `.runs/`, `logs/`, `backups/`, `docs/`, `tests/`, `scrapers/` directories.
- Drop in the schemas (`config/schema/*.json`).
- Drop in the runtime kernel scaffold (`runtime/kernel.py`, adapters, state, budget, logger).

### Phase 2 — Move existing data into the v3 vault (1-2 hours)

The current layout has `_AI_Hub/`, `Career_Portfolio_Master/`, `Applications/`, `_templates/`, `skills/`, `scripts/`. The migration script does:

| From | To | Transform |
|---|---|---|
| `Career_Portfolio_Master/Master_Resume.md` | `vault/200-Profile/master-resume.md` | Add v3 frontmatter (`type: master_resume`, `schema_version: 1`, identity fields) |
| `Career_Portfolio_Master/Skills_Master.md` | `vault/200-Profile/skills-master.md` | Move tier rules into `config/career.yaml`; keep narrative in vault |
| `Career_Portfolio_Master/Extracted_STAR_Stories_Master.md` | split into `vault/200-Profile/stories/story-*.md` | One file per story; add frontmatter `tags`, `outcome_metric`, `tools` |
| `Career_Portfolio_Master/Jefferson_Beadle_NETFLIX_Resume.{md,docx}` | `vault/300-Applications/netflix/resume-tailored.{md,docx}` | Recreate folder w/ minimal `job-analysis.md` |
| `Applications/avadian-credit-union/` | `vault/300-Applications/avadian-credit-union/` | Move files; convert frontmatter to v3 schema |
| `_AI_Hub/USER_CONFIG.md` | `config/user.yaml` (numeric knobs) + `vault/100-Strategy/persona.md` (narrative) | Split numeric vs narrative |
| `_AI_Hub/SESSION_TRACKER.md` | `vault/500-Journal/...` | Convert into daily-note format |
| `_AI_Hub/Job_Tracker.md` | `vault/300-Applications/_applications.base` | Replace with a Base file (Dataview-equivalent native to Obsidian) |
| `_AI_Hub/AGENT_SPECS.md` | `docs/agents.md` (reference only) | Spec stays, but real agents are in `agents/` |
| `_templates/Job_Analysis_TEMPLATE.md` | `config/templates/job-analysis.template.md` | Same content, schema-validated |
| `skills/intake-jd/` etc. | `skills/input/parse-jd/` etc. | Per the §6 mapping; delete subsumed combined skills |
| `skills/obsidian-master/` | `skills/obsidian/obsidian-master/` (kept) | Untouched |
| `scripts/convert_resumes.py` | `bin/md_to_docx.py` | Refactor to v3 contract |
| `scripts/convert_docx_to_md.py` | `bin/docx_to_md.py` | Refactor |
| `CLAUDE.md` / `GEMINI.md` | one-line bootstrap each | Both point to `vault/SYSTEM_ENTRYPOINT.md` |
| `SHARED_PROTOCOL.md` | `vault/SYSTEM_ENTRYPOINT.md` (narrative parts) + `config/career.yaml` (rules) | Split: narrative for the LLM, rules for the runtime |

The migration script (`bin/migrate_v0_to_v3.py`) does this with `--dry-run` and `--apply` modes. Every move is logged; failures are recoverable from the Phase-0 backup.

### Phase 3 — Validate (30 min)

```
python bin/vault_lint.py
python bin/health_check.py
career doctor
```

Fix any frontmatter validation errors. Open the vault in Obsidian and confirm the Bases render.

### Phase 4 — Build skills/agents incrementally (weeks 2-6)

Don't try to ship all 24 skills at once. Critical path:

1. **Week 2:** `parse-jd`, `frontmatter-update` script, `go-no-go`, `intake` agent.
2. **Week 3:** `bullet-rank`, `bullet-rewrite`, `keyword-inject`, `resume-assemble`, `tailor` agent.
3. **Week 4:** `ats-keyword-score` script, `ats-score` skill, `evaluate` agent.
4. **Week 5:** `cover-letter-write`, `apply` agent, `package-application` script.
5. **Week 6:** Director, funnel, outcome, polish.

### Phase 5 — Optional features (later)

Scrapers, scheduled runs, local LLM fallback. Each behind a feature flag.

### Total realistic effort

If you're doing this evenings/weekends as one person: **6-8 weeks calendar time** for a complete v3 with the optional features deferred. Far less if you're full-time.

---

## 19. Architecture diagram (text)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│                          AI CAREER COMPANION v3                              │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘

  ╔══════════════ HUMAN INTERFACES (read/write the same data) ═══════════════╗
  ║                                                                          ║
  ║   ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ║
  ║   │   OBSIDIAN      │    │   TUI (Textual) │    │   AI CHAT UI    │    ║
  ║   │   ─ Bases       │    │   ─ Pipeline    │    │   ─ Claude /    │    ║
  ║   │   ─ Canvas      │    │   ─ Run apply   │    │     GPT /       │    ║
  ║   │   ─ Dataview    │    │   ─ Doctor      │    │     Gemini      │    ║
  ║   │   ─ Properties  │    │   ─ Setup       │    │   ─ "/apply X"  │    ║
  ║   └────────┬────────┘    └────────┬────────┘    └────────┬────────┘    ║
  ║            │                      │                       │              ║
  ╚════════════│══════════════════════│═══════════════════════│══════════════╝
               │                      │                       │
               ▼                      ▼                       ▼
  ╔══════════════════════════ KERNEL (runtime/) ═════════════════════════════╗
  ║                                                                          ║
  ║   ┌─────────────┐  ┌──────────┐  ┌────────────┐  ┌──────────────────┐  ║
  ║   │  invoke()   │→ │ adapter  │→ │  budget    │→ │  schema validate │  ║
  ║   │  (kernel)   │  │ (claude/ │  │  + retry   │  │  + state write   │  ║
  ║   │             │  │  openai/ │  │            │  │  (.runs/<id>/)   │  ║
  ║   └─────────────┘  │  gemini) │  └────────────┘  └──────────────────┘  ║
  ║                    └──────────┘                                          ║
  ╚══════════════════════════════════════════════════════════════════════════╝
                              │
            ┌─────────────────┼─────────────────┬─────────────────┐
            │                 │                 │                 │
            ▼                 ▼                 ▼                 ▼
       ┌─────────┐       ┌─────────┐       ┌─────────┐       ┌──────────┐
       │ AGENTS  │       │ SKILLS  │       │ SCRIPTS │       │ SCRAPERS │
       │         │       │         │       │         │       │ (opt)    │
       │ intake  │ uses  │ parse-  │       │ md→docx │       │ green-   │
       │ tailor  │──────▶│ jd      │       │ docx→md │       │ house    │
       │ apply   │       │ ats-    │       │ md→pdf  │       │ lever    │
       │ evaluate│       │ score   │       │ frontmtr│       │ ashby    │
       │ outcome │       │ cover-  │       │ vault-  │       │ custom   │
       │ director│       │ letter  │       │ lint    │       │          │
       │ funnel  │       │ ...     │       │ parse-  │       │          │
       │ research│       │         │       │ jd      │       │          │
       └────┬────┘       └────┬────┘       └────┬────┘       └────┬─────┘
            │                 │                 │                 │
            └────────┬────────┴─────────────────┴────────┬────────┘
                     │                                   │
                     ▼                                   ▼
  ╔════════════ DATA (memory) ═══════════════╗  ╔════ EPHEMERAL ════════╗
  ║                                          ║  ║                       ║
  ║   ┌────────────────────────────────┐     ║  ║   .runs/<run-id>/     ║
  ║   │  vault/  ← THE OBSIDIAN VAULT  │     ║  ║   logs/*.log (JSONL)  ║
  ║   │   100-Strategy/                │     ║  ║   backups/            ║
  ║   │   200-Profile/                 │     ║  ║                       ║
  ║   │   300-Applications/            │     ║  ╚═══════════════════════╝
  ║   │   400-Recruiters/              │     ║
  ║   │   500-Journal/                 │     ║  ╔════ CONFIG ═══════════╗
  ║   └────────────────────────────────┘     ║  ║                       ║
  ║                                          ║  ║   config/             ║
  ║   (every change is a Markdown +          ║  ║    *.yaml (system)    ║
  ║    YAML frontmatter file in Git)         ║  ║    schema/*.json      ║
  ║                                          ║  ║    templates/         ║
  ╚══════════════════════════════════════════╝  ╚═══════════════════════╝
```

---

## 20. Phased roadmap (compressed)

| Week | Theme | Done when |
|---|---|---|
| 1 | Migration + scaffolding | Vault opens cleanly; `vault_lint.py` passes; `career doctor` green |
| 2 | Intake path | `career intake` produces a valid `job-analysis.md` for any of 5 sample JDs |
| 3 | Tailor path | Tailored resume comes out of `career apply --dry-run` for sample JDs |
| 4 | Evaluate loop | ATS score loop converges on ≥85 in ≤3 cycles for 4/5 sample JDs |
| 5 | Apply pipeline | `career apply <slug>` produces complete application package end-to-end |
| 6 | Director + outcome | Pipeline view, NL outcome processing |
| 7 | TUI polish + docs | Real human can use it without reading source |
| 8 | Optional: scrapers, local LLM | Gated behind feature flags; default install ignores them |

---

## Appendix A — Skill authoring contract

Every `skills/*/SKILL.md` has this structure:

```markdown
---
name: bullet-rank
description: Rank resume bullets by relevance to a JD. Returns ordered list.
tier: tier_1
impl: ai
inputs_schema: ../../config/schema/bullet-rank.input.schema.json
outputs_schema: ../../config/schema/bullet-rank.output.schema.json
est_input_tokens: 2500
est_output_tokens: 400
---

# Skill: bullet-rank

## Role
You are a resume strategist ranking bullets by JD relevance.

## Input
A JSON object validated by inputs_schema:
{
  "jd_keywords": ["..."],
  "bullets": [{ "id": "b1", "text": "..." }, ...]
}

## Process
... step by step ...

## Output
A JSON object validated by outputs_schema:
{ "ranked_bullet_ids": ["b3", "b7", "b1", ...], "rationale_summary": "..." }

## Anti-patterns
Do not rewrite bullets. Do not invent new bullets. Output only IDs.

## Acceptance
Every input bullet ID appears exactly once in `ranked_bullet_ids`.
```

The kernel reads the frontmatter, packages the user message + system prompt, calls the model, validates the response against `outputs_schema`, retries up to 2× on schema failure, escalates to the next-tier model on 2× failure, fails the run if escalation also fails.

---

## Appendix B — Example state file

```yaml
# .runs/2026-04-24T103000Z__apply_acme-corp/04_bullet-rewrite.yaml
envelope_version: 1
run_id: "2026-04-24T103000Z__apply_acme-corp"
step: "04"
agent: "apply"
skill: "bullet-rewrite"
schema: "config/schema/bullet-rewrite.output.schema.json"
schema_version: 1
started_at: "2026-04-24T10:30:31Z"
finished_at: "2026-04-24T10:30:48Z"
duration_ms: 16820
status: success
warnings: []
inputs_hash: "sha256:b3f1c2..."
cache:
  hit: false
  key: "bullet-rewrite|sha256:b3f1c2|claude-opus-4-6"
cost:
  model: "claude-opus-4-6"
  input_tokens: 3422
  output_tokens: 1180
  usd: 0.183
payload:
  bullets:
    - id: b3
      original: "Migrated 12,000 users from on-prem AD to Azure AD..."
      rewritten: "Led hybrid identity migration of 12,000 users to Entra ID, reducing helpdesk tickets 38% via Zero-Touch Provisioning..."
      keywords_injected: ["Entra ID", "hybrid identity", "Zero-Touch Provisioning"]
    - id: b7
      original: "Managed Okta deployment for ..."
      rewritten: "Managed Okta at scale across 14 SaaS applications, including SCIM provisioning..."
      keywords_injected: ["Okta", "SCIM"]
```

---

## Appendix C — Portal config schema (excerpt)

```yaml
$schema: https://json-schema.org/draft/2020-12/schema
$id: portals.schema.json
type: object
properties:
  enabled: { type: boolean }
  schedule:
    type: object
    properties:
      enabled: { type: boolean }
      cron:    { type: string }
  rate_limit:
    type: object
    properties:
      requests_per_minute: { type: integer, minimum: 1, maximum: 60 }
      jitter_seconds:      { type: array, items: { type: integer }, minItems: 2, maxItems: 2 }
  portals:
    type: object
    additionalProperties:
      type: object
      properties:
        enabled: { type: boolean }
        boards:  { type: array }
        filters:
          type: object
          properties:
            title_includes: { type: array, items: { type: string } }
            title_excludes: { type: array, items: { type: string } }
            salary_min:     { type: integer, minimum: 0 }
            remote_only:    { type: boolean }
required: [enabled, portals]
```

---

## Final note

This document is the design. It is *not* the build. The build will surface things the design didn't anticipate — that's expected and fine. The migration plan in §18 starts with a backup and proceeds in small reversible steps for that reason.

If anything in here clashes with how you actually work (especially Obsidian conventions you've already established or the rules in `SHARED_PROTOCOL.md`), tell me and I'll revise. The architecture serves your workflow, not the other way around.
