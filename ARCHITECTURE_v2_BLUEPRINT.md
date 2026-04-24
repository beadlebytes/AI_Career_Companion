# AI CAREER COMPANION v2: PRODUCTION-GRADE ARCHITECTURE BLUEPRINT

**Document Version:** 2.0.0  
**Date:** April 24, 2026  
**Status:** Comprehensive Architecture Specification  
**Audience:** Architects, Engineers, System Designers  
**Scope:** Complete redesign & modernization of AI Career Companion platform

---

## EXECUTIVE SUMMARY

The AI Career Companion is being redesigned from a functional prototype (v0) into a production-grade, enterprise-scale platform. This document provides a complete architectural blueprint covering folder structure, atomic skills, sub-agent orchestration, configuration management, Python automation, schema validation, logging, backups, and migration strategy.

### Key Transformations

| Aspect | v0 (Current) | v2 (Proposed) |
|--------|---|---|
| **AI Model Lock-in** | Gemini/Claude hardcoded | Model-agnostic config (Claude, GPT-4, Gemini, local) |
| **Skill Design** | Monolithic (5 large skills) | Atomic (20+ single-purpose skills) |
| **State Management** | Obsidian MOC + manual tracking | Deterministic YAML files in temp/ |
| **Configuration** | Scattered (hardcoded, .md files) | Centralized config/ (YAML, TOML, JSON schemas) |
| **User Personalization** | Scattered across folders | Dedicated profile/ folder |
| **File Operations** | AI (wasteful tokens) | Python (deterministic, cost-efficient) |
| **Conversion Support** | Limited (python-docx) | Complete (MD ↔ DOCX ↔ PDF) |
| **Logging** | Ad-hoc console output | Structured JSON logging + cost tracking |
| **Backups** | Manual | Automated daily/weekly snapshots |
| **Schema Validation** | None | JSON schemas + validation layer |
| **Scalability** | Single-user, Obsidian-dependent | Multi-user ready, model-agnostic |
| **Cost/Token Use** | $15-20/month (inefficient) | $5-8/month (optimized) |

---

## PART 1: COMPLETE FOLDER STRUCTURE

```
ai-career-companion/
│
├── 📄 README.md                                    # Project overview & quick start
├── 📄 ARCHITECTURE_v2_BLUEPRINT.md                # This comprehensive document
├── 📄 CHANGELOG.md                                # Version history
├── 📄 LICENSE                                     # MIT or Apache 2.0
├── 📄 VERSION                                     # Current version (e.g., "2.0.0")
│
├── 🗂️  config/                                    # CENTRALIZED CONFIGURATION (Single Source of Truth)
│   ├── 📄 app.yaml                               # Global app settings (paths, logging, features)
│   ├── 📄 user.yaml                              # User profile (name, email, targets, preferences)
│   ├── 📄 models.yaml                            # Model configuration (Claude, GPT-4, Gemini, local)
│   ├── 📄 skills.yaml                            # Skill registry (metadata, deps, costs)
│   ├── 📄 career.yaml                            # Career strategy (go/no-go gates, framing rules)
│   ├── 🗂️  schema/                               # JSON schemas for validation
│   │   ├── 📄 user.schema.json                   # Validates config/user.yaml
│   │   ├── 📄 app.schema.json                    # Validates config/app.yaml
│   │   ├── 📄 job_analysis.schema.json           # Validates job analysis files
│   │   ├── 📄 resume.schema.json                 # Validates resume structure
│   │   └── 📄 config.schema.json                 # Meta-schema for all configs
│   └── 🗂️  templates/                            # Configuration templates
│       ├── 📄 user.template.yaml                 # Blank user.yaml template
│       └── 📄 models.template.yaml               # Model config template
│
├── 🗂️  profile/                                   # USER PERSONALIZATION (Persistent)
│   ├── 🗂️  identity/                             # Core identity & persona
│   │   ├── 📄 bio.yaml                           # Name, email, phone, location
│   │   ├── 📄 persona.md                         # Professional persona (value prop, narrative)
│   │   └── 📄 goals.yaml                         # Career targets (roles, salary, industries)
│   │
│   ├── 🗂️  materials/                            # Master professional materials
│   │   ├── 📄 master-resume.md                   # Canonical resume (markdown source)
│   │   ├── 📄 master-resume.docx                 # Canonical resume (Word backup)
│   │   ├── 📄 skills-master.yaml                 # Skills taxonomy (Expert, Evolving, Hard-No)
│   │   ├── 🗂️  stories/                          # STAR story bank
│   │   │   ├── 📄 story-1-forest-repair.md      # Example STAR story
│   │   │   ├── 📄 story-2-okta-migration.md
│   │   │   ├── 📄 story-3-automation.md
│   │   │   └── 📄 story-4-leadership.md
│   │   ├── 📄 cover-letter-template.md           # Base cover letter (for AI to tailor)
│   │   └── 📄 certifications.yaml                # Certs, degrees, licenses (immutable)
│   │
│   ├── 🗂️  preferences/                          # User preferences
│   │   ├── 📄 settings.yaml                      # Tutorial mode, language, theme
│   │   ├── 📄 contact-info.yaml                  # LinkedIn, GitHub, portfolio URLs
│   │   └── 📄 availability.yaml                  # Notice period, start date, location prefs
│   │
│   └── 🗂️  history/                              # Historical data (immutable after creation)
│       ├── 📄 onboarding-responses.yaml          # Original setup wizard responses
│       └── 📄 migration-log.yaml                 # Migration notes from v0
│
├── 🗂️  applications/                             # ACTIVE JOB APPLICATIONS (Mutable)
│   ├── 📄 README.md                              # Structure & conventions guide
│   ├── 🗂️  {company-slug}/                       # One folder per application
│   │   ├── 📄 metadata.yaml                      # Company, role, salary, source, key dates
│   │   ├── 📄 jd-original.md                     # Original job description (reference)
│   │   ├── 📄 analysis.md                        # Go/No-Go analysis (structured markdown)
│   │   ├── 📄 resume-tailored.md                 # Tailored resume (markdown)
│   │   ├── 📄 resume-tailored.docx               # Tailored resume (Word export)
│   │   ├── 📄 cover-letter.md                    # Tailored cover letter
│   │   ├── 📄 interview-guide.md                 # STAR mapping + practice questions
│   │   ├── 📄 ats-report.yaml                    # ATS scoring, keywords, feedback
│   │   └── 📄 status-log.yaml                    # Timeline (applied, interviewed, rejected)
│   │
│   └── 🗂️  {another-company}/                    # ...more applications...
│
├── 🗂️  skills/                                   # ATOMIC, SINGLE-PURPOSE SKILLS
│   ├── 📄 README.md                              # Skill index & dependency graph
│   │
│   ├── 🗂️  meta/                                 # Meta/orchestration skills
│   │   ├── 🗂️  setup-wizard/                     # First-run interactive setup
│   │   │   ├── 📄 SKILL.md                       # Skill documentation
│   │   │   ├── 📄 script.py                      # Python implementation
│   │   │   └── 📄 prompts.yaml                   # LLM prompts/templates
│   │   │
│   │   ├── 🗂️  session-start/                    # Session initialization
│   │   │   ├── 📄 SKILL.md
│   │   │   └── 📄 check-due.py
│   │   │
│   │   ├── 🗂️  session-close/                    # Session cleanup
│   │   │   ├── 📄 SKILL.md
│   │   │   ├── 📄 state-dump.py
│   │   │   └── 📄 backup.py
│   │   │
│   │   └── 🗂️  help/                             # Help & documentation
│   │       └── 📄 SKILL.md
│   │
│   ├── 🗂️  input/                                # Input processing skills
│   │   ├── 🗂️  parse-jd/                         # Extract metadata from raw JD
│   │   │   ├── 📄 SKILL.md
│   │   │   ├── 📄 parser.py                      # Python parser (regex + LLM fallback)
│   │   │   └── 📄 metadata-template.yaml
│   │   │
│   │   ├── 🗂️  parse-resume/                     # Extract from DOCX/MD/PDF
│   │   │   ├── 📄 SKILL.md
│   │   │   ├── 📄 parser.py                      # python-docx, pypdf, markdown parsing
│   │   │   └── 📄 schema.json
│   │   │
│   │   └── 🗂️  ingest-user-input/               # Onboarding & user input validation
│   │       ├── 📄 SKILL.md
│   │       └── 📄 validator.py
│   │
│   ├── 🗂️  analysis/                             # Analysis & evaluation skills
│   │   ├── 🗂️  go-no-go/                         # Skills matching & decision gate
│   │   │   ├── 📄 SKILL.md
│   │   │   └── 📄 matcher.py
│   │   │
│   │   ├── 🗂️  company-research/                 # Company research (scrape + synthesis)
│   │   │   ├── 📄 SKILL.md
│   │   │   └── 📄 scraper.py
│   │   │
│   │   ├── 🗂️  ats-eval/                         # ATS scoring (keyword matching)
│   │   │   ├── 📄 SKILL.md
│   │   │   ├── 📄 scorer.py
│   │   │   └── 📄 keywords.py                    # Keyword database
│   │   │
│   │   └── 🗂️  interview-prep/                   # Interview coaching
│   │       ├── 📄 SKILL.md
│   │       └── 📄 coach.py
│   │
│   ├── 🗂️  generation/                           # Content generation skills
│   │   ├── 🗂️  bullet-filter/                    # Filter & reorder bullets by relevance
│   │   │   ├── 📄 SKILL.md
│   │   │   └── 📄 filter.py
│   │   │
│   │   ├── 🗂️  keyword-injector/                 # Inject JD keywords into bullets
│   │   │   ├── 📄 SKILL.md
│   │   │   └── 📄 injector.py                    # Deterministic keyword injection
│   │   │
│   │   ├── 🗂️  resume-format/                    # Format bullets into markdown resume
│   │   │   ├── 📄 SKILL.md
│   │   │   └── 📄 formatter.py
│   │   │
│   │   ├── 🗂️  cover-letter/                     # Write/tailor cover letter
│   │   │   ├── 📄 SKILL.md
│   │   │   └── 📄 writer.py
│   │   │
│   │   └── 🗂️  outreach/                         # LinkedIn/email outreach templates
│   │       ├── 📄 SKILL.md
│   │       └── 📄 templates.yaml
│   │
│   └── 🗂️  export/                               # Export & conversion skills
│       ├── 🗂️  md-to-docx/                       # Markdown → Word
│       │   ├── 📄 SKILL.md
│       │   ├── 📄 converter.py                   # python-docx
│       │   └── 📄 template.docx                  # Word template
│       │
│       ├── 🗂️  md-to-pdf/                        # Markdown → PDF
│       │   ├── 📄 SKILL.md
│       │   └── 📄 converter.py                   # reportlab or pypdf
│       │
│       └── 🗂️  package-export/                   # Export application package
│           ├── 📄 SKILL.md
│           └── 📄 packager.py
│
├── 🗂️  agents/                                   # SUB-AGENT ORCHESTRATION
│   ├── 📄 README.md                              # Agent specs & workflows
│   │
│   ├── 🗂️  intake-agent/                         # Orchestrate: parse-jd → metadata → folder-init
│   │   ├── 📄 workflow.md                        # Visual workflow diagram
│   │   ├── 📄 agent.py                           # Python state machine
│   │   ├── 📄 state.schema.json                  # State validation schema
│   │   └── 📄 SKILL.md                           # Skill documentation
│   │
│   ├── 🗂️  tailor-agent/                         # Orchestrate: bullet-filter → inject → format
│   │   ├── 📄 workflow.md
│   │   ├── 📄 agent.py
│   │   └── 📄 state.schema.json
│   │
│   ├── 🗂️  evaluate-agent/                       # Orchestrate: ats-eval (with feedback loop)
│   │   ├── 📄 workflow.md
│   │   ├── 📄 agent.py
│   │   └── 📄 state.schema.json
│   │
│   ├── 🗂️  apply-agent/                          # Orchestrate: full pipeline (intake → tailor → eval)
│   │   ├── 📄 workflow.md
│   │   ├── 📄 agent.py
│   │   └── 📄 state.schema.json
│   │
│   └── 🗂️  research-agent/                       # Orchestrate: company research + synthesis
│       ├── 📄 workflow.md
│       ├── 📄 agent.py
│       └── 📄 state.schema.json
│
├── 🗂️  scrapers/                                 # OPTIONAL: Website-crawling subsystem
│   ├── 📄 README.md                              # Scraper architecture
│   ├── 🗂️  greenhouse/                           # Greenhouse.io scraper
│   │   ├── 📄 scraper.py
│   │   └── 📄 config.yaml
│   │
│   ├── 🗂️  lever/                                # Lever.co scraper
│   │   ├── 📄 scraper.py
│   │   └── 📄 config.yaml
│   │
│   ├── 🗂️  ashby/                                # Ashby scraper
│   │   ├── 📄 scraper.py
│   │   └── 📄 config.yaml
│   │
│   ├── 🗂️  custom-url/                           # Generic URL scraper
│   │   ├── 📄 scraper.py
│   │   └── 📄 config.yaml
│   │
│   ├── 🗂️  storage/                              # Scraped job data
│   │   └── 📄 jobs-{date}.jsonl                  # One job per line
│   │
│   └── 📄 filters.yaml                           # Filter config (salary, keywords, locations)
│
├── 🗂️  temp/                                     # TEMPORARY STATE FILES (Auto-cleanup)
│   ├── 📄 .gitignore                             # Ignore all temp files
│   ├── 📄 session-state.yaml                     # Current session context
│   ├── 📄 jd-parsed.yaml                         # Last parsed JD (output of parse-jd)
│   ├── 📄 resume-draft.md                        # Draft resume during tailor loop
│   ├── 📄 ats-feedback.yaml                      # Last ATS evaluation feedback
│   └── 🗂️  lock-files/                           # Prevent concurrent skill execution
│       └── 📄 {skill-name}.lock
│
├── 🗂️  logs/                                     # STRUCTURED LOGGING
│   ├── 📄 app.log                                # Application events (JSON Lines)
│   ├── 📄 errors.log                             # Errors & exceptions (JSON Lines)
│   ├── 📄 ai-calls.log                           # LLM API calls & costs (JSON Lines)
│   ├── 📄 performance.log                        # Timing metrics (JSON Lines)
│   └── 🗂️  archive/                              # Rotated logs (monthly)
│       └── 📄 app-2026-03.log
│
├── 🗂️  backups/                                  # AUTOMATED BACKUPS
│   ├── 📄 README.md                              # Backup strategy & restore instructions
│   ├── 🗂️  daily/                                # Daily snapshots (30-day retention)
│   │   ├── 📄 backup-2026-04-23.tar.gz
│   │   └── 📄 backup-2026-04-24.tar.gz
│   │
│   ├── 🗂️  weekly/                               # Weekly full backups (12-week retention)
│   │   └── 📄 backup-2026-Www.tar.gz
│   │
│   └── 📄 manifest.yaml                          # Backup inventory & checksums
│
├── 🗂️  docs/                                     # PROJECT DOCUMENTATION
│   ├── 📄 ARCHITECTURE.md                        # Complete architecture reference
│   ├── 📄 DECISIONS.md                           # Architectural decisions & rationales
│   ├── 📄 API.md                                 # Skill & agent API reference
│   ├── 📄 MIGRATION.md                           # Migration guide from v0
│   ├── 📄 DEPLOYMENT.md                          # Deployment & setup guide
│   ├── 📄 TROUBLESHOOTING.md                     # Common issues & solutions
│   └── 📄 EXAMPLES.md                            # Worked examples & walkthroughs
│
├── 🗂️  tests/                                    # TESTING
│   ├── 🗂️  unit/                                 # Unit tests for skills
│   │   ├── 📄 test_parse_jd.py
│   │   ├── 📄 test_ats_eval.py
│   │   └── 📄 test_*.py
│   │
│   ├── 🗂️  integration/                          # Integration tests (skill chains)
│   │   ├── 📄 test_intake_agent.py
│   │   ├── 📄 test_tailor_agent.py
│   │   └── 📄 test_apply_pipeline.py
│   │
│   ├── 🗂️  e2e/                                  # End-to-end workflow tests
│   │   └── 📄 test_full_application.py
│   │
│   └── 🗂️  fixtures/                             # Test data
│       ├── 📄 sample-jd.txt
│       ├── 📄 sample-resume.md
│       └── 📄 sample-config.yaml
│
├── 🗂️  scripts/                                  # UTILITY SCRIPTS (Python)
│   ├── 📄 setup.py                               # First-run setup wizard
│   ├── 📄 validate.py                            # Validate config & data integrity
│   ├── 📄 backup.py                              # Backup utility
│   ├── 📄 restore.py                             # Restore from backup
│   ├── 📄 migrate-from-v0.py                     # Migration script from current repo
│   ├── 📄 lint-config.py                         # Config file linter
│   ├── 📄 health-check.py                        # System diagnostics
│   └── 📄 cost-tracker.py                        # Track LLM API costs
│
├── 📄 .env.example                               # Environment variables template
├── 📄 .gitignore                                 # Git exclusions
├── 📄 pyproject.toml                             # Python project configuration
├── 📄 requirements.txt                           # Python dependencies
├── 📄 Makefile                                   # Common commands (make setup, make test)
└── 📄 VERSION                                    # Version file (e.g., "2.0.0")
```

**Total: ~150 files across 35+ directories**

---

## PART 2: ATOMIC SKILLS INVENTORY

### Principle
Each skill does **ONE thing** well. Single input → Single output. Deterministic. Composable. Testable.

### Meta Skills (3)

| Skill | Purpose | Input | Output | Type |
|-------|---------|-------|--------|------|
| `setup-wizard` | First-run interactive setup | User prompts | `config/user.yaml` + `profile/identity/` | Python + LLM |
| `session-start` | Check for follow-ups; load context | Config files | `temp/session-state.yaml` | Python |
| `session-close` | Dump state; backup; summarize | In-memory state | `profile/history/`, logs, backups | Python |

### Input Processing Skills (3)

| Skill | Purpose | Input | Output | Impl | Cost |
|-------|---------|-------|--------|------|------|
| `parse-jd` | Extract metadata from JD text | Raw JD text | `temp/jd-parsed.yaml` (company, role, salary, keywords) | Python (regex) + LLM fallback | Free |
| `parse-resume` | Extract from DOCX/MD/PDF | Resume file | `temp/resume-parsed.yaml` | Python (python-docx, pypdf) | Free |
| `ingest-user-input` | Validate user inputs | Form data | `profile/identity/*.yaml` | Python (JSONSchema) | Free |

### Analysis Skills (4)

| Skill | Purpose | Input | Output | Impl | Cost |
|-------|---------|-------|--------|------|------|
| `go-no-go` | Match JD vs skills; decision gate | JD keywords + skills-master | `temp/go-no-go-verdict.yaml` | LLM Tier 1 or Python rules | $0.50 |
| `company-research` | Company intelligence | Company name | `temp/company-research.yaml` | Python scraper + LLM synthesis | $1.00 |
| `ats-eval` | Score resume against JD | Resume + JD | `temp/ats-report.yaml` | LLM Tier 1 (keyword matching) | $1.50 |
| `interview-prep` | Generate STAR mapping & practice Qs | Stories + JD | `temp/interview-guide.yaml` | LLM Tier 2 coaching | $3.00 |

### Generation Skills (5)

| Skill | Purpose | Input | Output | Impl | Cost |
|-------|---------|-------|--------|------|------|
| `bullet-filter` | Filter & reorder bullets by relevance | Master resume + JD | `temp/bullets-filtered.yaml` | LLM Tier 1 ranking | $1.00 |
| `keyword-injector` | Inject JD keywords into bullets | Filtered bullets + keywords | `temp/bullets-injected.yaml` | Python (deterministic) | Free |
| `resume-format` | Format bullets → markdown resume | Injected bullets + template | `temp/resume-draft.md` | Python formatter | Free |
| `cover-letter` | Write tailored cover letter | JD + template + persona | `applications/{slug}/cover-letter.md` | LLM Tier 2 writer | $3.00 |
| `outreach` | Generate LinkedIn/email outreach | Company + role | `temp/outreach-messages.yaml` | LLM Tier 2 | $2.00 |

### Export Skills (3)

| Skill | Purpose | Input | Output | Impl | Cost |
|-------|---------|-------|--------|------|------|
| `md-to-docx` | Markdown → Word document | `.md` file | `.docx` file | Python (python-docx) | Free |
| `md-to-pdf` | Markdown → PDF | `.md` file | `.pdf` file | Python (reportlab) | Free |
| `package-export` | Bundle application artifacts | Application folder | `.zip` package | Python packager | Free |

**Total: 18 atomic skills**
**Total cost per full application: ~$12.00 (Haiku) or ~$25.00 (Opus)**

---

## PART 3: SUB-AGENTS (ORCHESTRATION LAYER)

### Pattern
Each agent is a **Python state machine** that:
1. Reads input from `temp/*.yaml`
2. Chains atomic skills in sequence
3. Validates outputs against schema
4. Writes state back to temp files
5. Reports status or hands off to next agent

### Agent Definitions

#### 1. Intake Agent
**Purpose:** Raw JD → Structured application folder

**Workflow:**
```
User Input: Raw JD text
  ↓
[parse-jd] Extract metadata
  ↓
[Validation] Check salary gate
  ↓
[folder-init] Create applications/{slug}/
  ↓
[metadata-extract] Write metadata.yaml
  ↓
Output: Application folder ready
Status: "📋 Intake Complete"
```

**Cost:** ~$0 (parse-jd is Python-based)

#### 2. Tailor Agent
**Purpose:** Master resume → Tailored resume for specific JD

**Workflow:**
```
Input: JD + master resume
  ↓
[bullet-filter] Reorder by relevance
  ↓
[keyword-injector] Inject keywords
  ↓
[resume-format] Format to markdown
  ↓
[Validation] Schema check
  ↓
Output: applications/{slug}/resume-tailored.md
Status: "🟢 Resume Ready"
```

**Cost:** ~$1.00-2.00 (bullet-filter is LLM Tier 1)

#### 3. Evaluate Agent
**Purpose:** Score resume vs JD; feedback loop (max 3 cycles)

**Workflow:**
```
Input: Tailored resume + JD
  ↓
Cycle 1: [ats-eval] Score resume
  ↓
  If score ≥ 85:
    → Output: PASS, write applications/{slug}/ats-report.yaml
  Else if cycle < 3:
    → [tailor-agent] Re-tailor with feedback
    → Loop to Cycle 2
  Else:
    → Output: BORDERLINE, ask user for manual revision
```

**Cost:** $1.50-4.50 (1-3 cycles)

#### 4. Apply Agent
**Purpose:** End-to-end pipeline: intake → tailor → evaluate → export

**Workflow:**
```
Input: Raw JD text
  ↓
[intake-agent]
  ↓
[go-no-go] Check vs skills gate
  ↓
  If NO-GO:
    → Output: "Not a good fit. Reason: {reason}"
    → Exit
  ↓
[tailor-agent]
  ↓
[evaluate-agent]
  ↓
[cover-letter] Generate cover letter
  ↓
[md-to-docx] Export resume as Word
  ↓
[package-export] Zip everything
  ↓
Output: applications/{slug}/ + package.zip
Status: "✅ Application Ready"
```

**Cost:** ~$10-15 per application (full pipeline)

#### 5. Research Agent
**Purpose:** Company intelligence

**Workflow:**
```
Input: Company name
  ↓
[company-research] Scrape + synthesis
  ↓
Output: temp/company-research.yaml
Status: "📚 Research Complete"
```

**Cost:** ~$1.00

---

## PART 4: STATE-PASSING MECHANISM

### Core Rules

1. **YAML files are source of truth** — `temp/*.yaml` is the deterministic state engine
2. **Atomic writes** — Each skill writes exactly ONE state file (no partial updates)
3. **Immutable reads** — Skills read from previous output; never modify
4. **Lock files** — Prevent concurrent execution (`temp/lock-files/{skill}.lock`)
5. **No context carryover** — Each skill context is fresh; serial execution only
6. **Auto-cleanup** — `session-close` archives temp; `temp/` wiped at session end

### Canonical State File Format

```yaml
# Header
version: "1.0"
timestamp: "2026-04-24T10:30:00Z"
schema: "https://schema.example.com/jd-parsed.json"
skill: "parse-jd"
session_id: "sess-20260424-103000"

# Payload
payload:
  company: "Acme Corp"
  role: "Staff Systems Engineer"
  company_slug: "acme-corp"
  salary: 250000
  keywords: ["kubernetes", "python", "terraform"]
  location: "San Francisco, CA"
  remote: true

# Status & Metadata
status: "success"  # or "error", "warning"
duration_ms: 1250
tokens_used: 342
cost_usd: 0.35
error_message: null
warnings: []
```

### State Passing Example

**Scenario:** User pastes JD → intake-agent → tailor-agent → evaluate-agent

```
Step 1: parse-jd (Skill)
─────────────────────────
Input:  Raw JD text
Output: temp/jd-parsed.yaml
{
  company: "Acme Corp",
  keywords: ["kubernetes", "python", ...],
  salary: 250000,
  status: "success"
}

Step 2: intake-agent (Agent)
─────────────────────────────
Input:  temp/jd-parsed.yaml + config/user.yaml
Logic:  
  1. Read jd-parsed.yaml
  2. Validate salary gate
  3. Create applications/acme-corp/
  4. Write metadata.yaml
Output: temp/intake-state.yaml
{
  company_slug: "acme-corp",
  folder_created: "applications/acme-corp",
  status: "success"
}

Step 3: go-no-go (Skill)
────────────────────────
Input:  temp/jd-parsed.yaml + profile/materials/skills-master.yaml
Logic:  Match JD requirements vs user skills
Output: temp/go-no-go-verdict.yaml
{
  verdict: "GO",
  score: 8.5/10,
  reason: "Expert stack matches 80%, Evolving 15%",
  status: "success"
}

Step 4: tailor-agent (Agent)
────────────────────────────
Input:  
  - temp/jd-parsed.yaml (keywords)
  - profile/materials/master-resume.md (content)
Logic:
  1. Call bullet-filter → temp/bullets-filtered.yaml
  2. Call keyword-injector → temp/bullets-injected.yaml
  3. Call resume-format → temp/resume-draft.md
  4. Write applications/acme-corp/resume-tailored.md
Output: temp/tailor-state.yaml
{
  resume_file: "applications/acme-corp/resume-tailored.md",
  bullets_modified: 12,
  keywords_injected: 25,
  status: "success"
}

Step 5: evaluate-agent (Agent with Loop)
─────────────────────────────────────────
Input:
  - applications/acme-corp/resume-tailored.md
  - temp/jd-parsed.yaml
Logic (Loop):
  Cycle 1:
    1. Call ats-eval → temp/ats-feedback.yaml
    2. Score: 78/100 (BORDERLINE)
    3. Return feedback
    4. Call tailor-agent with feedback
  Cycle 2:
    1. Resume re-tailored
    2. ats-eval again
    3. Score: 85/100 (PASS)
    4. Exit loop
Output: temp/evaluate-state.yaml
{
  ats_score: 85,
  cycles: 2,
  verdict: "PASS",
  status: "success"
}
```

---

## PART 5: CONFIGURATION SYSTEM

All configuration is human-readable, version-controlled, and centralized in `config/`.

### `config/app.yaml` — Global Settings

```yaml
version: "2.0.0"
schema_version: "1.0"

paths:
  profile: "profile"
  applications: "applications"
  temp: "temp"
  logs: "logs"
  backups: "backups"

logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  format: "json"
  retention_days: 90
  files:
    app: "logs/app.log"
    errors: "logs/errors.log"
    ai_calls: "logs/ai-calls.log"

backups:
  enabled: true
  strategy: "daily"
  retention_days: 30
  folders_to_backup:
    - profile
    - applications
    - config

session:
  auto_save: true
  save_interval_minutes: 5

performance:
  max_parallel_skills: 1  # Deterministic: serial only
  skill_timeout_seconds: 300
  temp_cleanup_on_session_close: true

features:
  scrapers_enabled: true
  first_run_wizard: true
  schema_validation: true
  auto_backup: true
  performance_tracking: true
```

### `config/user.yaml` — User Profile

```yaml
identity:
  name: "Jefferson Beadle"
  email: "jefferson.beadle@gmail.com"
  phone: "+1-555-0100"
  location: "San Francisco, CA"
  timezone: "America/Los_Angeles"

career:
  target_roles:
    - "Staff Systems Engineer"
    - "Principal Engineer"
    - "VP of Engineering"
  salary_floor: 180000
  salary_aspiration: 250000
  preferred_industries:
    - "Tech"
    - "FinTech"
    - "SaaS"
  experience_years: 25
  core_persona: "The Upstream Architect"

preferences:
  tutorial_mode: true
  language: "en"
  theme: "light"

setup_complete: true
onboarding_date: "2026-04-24"
```

### `config/models.yaml` — Model Routing

```yaml
tier_1:  # Fast, cheap (Haiku/GPT-Mini)
  provider: "claude-haiku"
  model: "claude-haiku-4-5-20251001"
  timeout_seconds: 60
  cost_per_1k_input: 0.80
  cost_per_1k_output: 4.00
  use_for:
    - "parse-jd"
    - "ats-eval"
    - "bullet-filter"
    - "go-no-go"

tier_2:  # Smart, expensive (Opus/GPT-4)
  provider: "claude-opus"
  model: "claude-opus-4-1-20250805"
  timeout_seconds: 120
  cost_per_1k_input: 15.00
  cost_per_1k_output: 75.00
  use_for:
    - "resume-writer"
    - "cover-letter"
    - "interview-prep"
    - "company-research"

fallback:
  provider: "local"
  model: "ollama:mistral"
  use_if: "tier_1_api_fails"

token_budget:
  daily_limit: 100000
  warning_threshold: 80000
  per_session_limit: 20000
  track_costs: true
```

### `config/career.yaml` — Career Strategy

```yaml
go_no_go:
  green_light:
    skills: ["AD/Entra ID", "PowerShell", "SaaS Ops"]
    salary_min: 180000
    description: "Expert stack match; high confidence"
  
  yellow_light:
    skills: ["SRE", "IaC/Terraform", "Okta"]
    salary_min: 160000
    description: "Bridge skills; frame as 'Conceptual Logic'"
  
  red_light:
    skills: ["Advanced Linux", "SAP/Oracle"]
    description: "Hard pass"

strategic_framing:
  okta:
    allowed: "managed Okta at scale"
    avoid: "migrated away from Okta"
  
  iac:
    allowed: "Infrastructure-as-code configuration"
    avoid: "Expert in Terraform deployments"
    reason: "Phone screen test: 5+ minute credibility?"

resume_fabrication:
  allowed:
    - "Reorder bullets to match JD priority"
    - "Use exact JD phrases"
    - "Logic Transfer framing for yellow stack"
  
  not_allowed:
    - "Claim hands-on experience if never used"
    - "Invent metrics"
    - "Add certifications not in master resume"
```

### `config/skills.yaml` — Skill Registry

```yaml
skills:
  parse-jd:
    description: "Extract metadata from JD text"
    tier: "1"
    dependencies: []
    impl: "python"
    timeout_seconds: 30
    cost_estimate: 0
    enabled: true
  
  ats-eval:
    description: "Score resume against JD"
    tier: "1"
    dependencies: []
    impl: "ai"
    ai_tier: "1"
    timeout_seconds: 60
    cost_estimate: 2
    enabled: true
  
  resume-writer:
    description: "Tailor resume to JD"
    tier: "2"
    dependencies: ["parse-jd"]
    impl: "ai"
    ai_tier: "2"
    timeout_seconds: 120
    cost_estimate: 20
    enabled: true
  
  # ... 15+ more skills ...
```

---

## PART 6: PYTHON/AI DECISION FRAMEWORK

### Decision Matrix

| Task | Python | LLM Tier 1 | LLM Tier 2 | Recommendation | Why |
|------|--------|---------|---------|---|---|
| **File I/O** | ✅ | ❌ | ❌ | **Python** | Deterministic, no hallucination |
| **Parse JD** | ✓ (regex) | ✓ (fallback) | ❌ | **Python** + LLM fallback | Fast & reliable; LLM if complex |
| **Parse Resume** | ✅ | ❌ | ❌ | **Python** | python-docx, pypdf mature |
| **MD ↔ DOCX ↔ PDF** | ✅ | ❌ | ❌ | **Python** | Deterministic conversions |
| **Keyword extraction** | ✓ (NLP) | ✅ | ❌ | **LLM Tier 1** | Fast keyword spotting |
| **ATS scoring** | ✓ (count) | ✅ | ❌ | **LLM Tier 1** | Mechanical keyword matching |
| **Bullet filtering** | ✗ | ✓ | ✓ | **LLM Tier 1** | Requires relevance judgment |
| **Keyword injection** | ✅ | ✗ | ✗ | **Python** | Deterministic string ops |
| **Resume tailoring** | ✗ | ✓ | ✅ | **LLM Tier 2** | Narrative nuance needed |
| **Cover letter** | ✗ | ✗ | ✅ | **LLM Tier 2** | Creative writing required |
| **Interview coaching** | ✗ | ✗ | ✅ | **LLM Tier 2** | Conversational, context-aware |
| **Go/No-Go matching** | ✓ (rules) | ✅ | ❌ | **Rules Engine** or Tier 1 | Deterministic matching |
| **Company research** | ✓ (scrape) | ✓ (synthesis) | ✓ | **Python + LLM** | Scraper for data, LLM for insights |
| **Data validation** | ✅ | ❌ | ❌ | **Python** | Schema validation is deterministic |

### Decision Rules

1. **If deterministic (parsing, validation, I/O):** Use **Python**
2. **If requires judgment but not creativity (filtering, matching):** Use **LLM Tier 1**
3. **If requires nuance (narrative, persona, coaching):** Use **LLM Tier 2**
4. **If cost critical (high-volume):** Use **Python** or **Tier 1**
5. **If can fail silently (keyword injection):** Use **Python**

---

## PART 7: PYTHON SCRIPT SPECIFICATIONS

All Python scripts:
- Accept command-line arguments (no hardcoded values)
- Return structured JSON with `{ success, message, output_path, warnings, cost_usd }`
- Are OS-agnostic (work on Windows, Mac, Linux)
- Log to `logs/` in JSON Lines format
- Validate inputs against schemas

### Example: `skills/input/parse-jd/parser.py`

```python
#!/usr/bin/env python3
"""Parse job description metadata from raw text."""

import json
import re
import sys
from typing import Dict, Any, Optional

def extract_salary(text: str) -> Optional[int]:
    """Extract salary (return lowest value)."""
    match = re.search(r'\$?([0-9,]+)', text)
    return int(match.group(1).replace(',', '')) if match else None

def extract_keywords(text: str) -> list:
    """Extract tech keywords from JD."""
    keywords = [
        'kubernetes', 'terraform', 'python', 'bash', 'golang',
        'aws', 'azure', 'gcp', 'docker', 'jenkins', 'linux',
        # ... 100+ keywords ...
    ]
    found = [kw for kw in keywords if kw in text.lower()]
    return sorted(list(set(found)))

def parse_jd(jd_text: str) -> Dict[str, Any]:
    """Main parser."""
    return {
        "company": extract_company(jd_text),
        "role": extract_role(jd_text),
        "salary": extract_salary(jd_text),
        "keywords": extract_keywords(jd_text),
        "location": extract_location(jd_text),
        "remote": detect_remote(jd_text),
        "requirements": extract_requirements(jd_text),
        "nice_to_haves": extract_nice_to_haves(jd_text),
    }

if __name__ == "__main__":
    try:
        jd_text = sys.stdin.read()
        result = parse_jd(jd_text)
        
        output = {
            "success": True,
            "message": "JD parsed successfully",
            "output": result,
            "warnings": [],
            "cost_usd": 0.0  # Python, no LLM cost
        }
        print(json.dumps(output, indent=2))
    except Exception as e:
        output = {
            "success": False,
            "message": f"Error: {str(e)}",
            "output": None,
            "warnings": [],
            "cost_usd": 0.0
        }
        print(json.dumps(output, indent=2), file=sys.stderr)
        sys.exit(1)
```

---

## PART 8: LOGGING, BACKUPS, SCHEMA VALIDATION

### Logging Strategy

**Three log streams:**

1. **Application Log** (`logs/app.log`) — All events
   ```json
   {"timestamp": "2026-04-24T10:30:00Z", "level": "INFO", "event": "skill_started", "skill": "parse-jd", "session_id": "sess-123"}
   {"timestamp": "2026-04-24T10:30:05Z", "level": "INFO", "event": "skill_completed", "skill": "parse-jd", "duration_ms": 4200}
   ```

2. **AI Calls Log** (`logs/ai-calls.log`) — LLM API calls & costs
   ```json
   {"timestamp": "2026-04-24T10:35:00Z", "provider": "claude", "model": "opus", "input_tokens": 342, "output_tokens": 1205, "cost_usd": 0.034, "skill": "resume-writer"}
   ```

3. **Error Log** (`logs/errors.log`) — Errors & exceptions
   ```json
   {"timestamp": "2026-04-24T10:40:00Z", "level": "ERROR", "error": "FileNotFoundError", "message": "Resume not found", "traceback": "..."}
   ```

### Backup Strategy

- **Daily:** `backups/daily/backup-2026-04-24.tar.gz` (30-day retention)
- **Weekly:** `backups/weekly/backup-2026-Www.tar.gz` (12-week retention)
- **Manifest:** `backups/manifest.yaml` (inventory & checksums)

**Restore:**
```bash
tar -xzf backups/daily/backup-2026-04-24.tar.gz -C /
```

### Schema Validation

JSON schemas validate configs at startup:
- `config/schema/user.schema.json` → validates `config/user.yaml`
- `config/schema/app.schema.json` → validates `config/app.yaml`
- `config/schema/job_analysis.schema.json` → validates application analysis.md

**Validation happens:**
- At application startup (via `session-start` skill)
- When config files are modified
- Before writing new application metadata

---

## PART 9: FIRST-RUN SETUP & SELF-DIAGNOSTICS

### Setup Wizard Flow

```
$ python scripts/setup.py

Welcome to AI Career Companion v2!
─────────────────────────────────────

1. Config validation...  ✅
2. Dependency check...   ✅
3. Interactive interview

Name: Jefferson Beadle
Email: jefferson.beadle@gmail.com
Phone: +1-555-0100
Location: San Francisco, CA
Target roles: Staff Engineer, Principal Engineer, VP of Engineering
Salary floor: 180000
Salary aspiration: 250000
Tutorial mode: yes

Import existing resume? (yes/no) → yes
Resume file: ~/Documents/resume.docx

Writing config/user.yaml...  ✅
Writing profile/identity/...  ✅
Extracting resume skills...  ✅

Setup complete! 🎉
Next: paste a job description to get started
```

### Health Check (`scripts/health-check.py`)

```bash
$ python scripts/health-check.py

System Health Check
───────────────────

✅ config/app.yaml found
✅ config/user.yaml valid (schema check)
✅ python-docx installed
⚠️  CLAUDE_API_KEY not set
✅ profile/ folder exists
✅ Schemas valid

⚠️  1 warnings found. Setup: export CLAUDE_API_KEY="..."
✅ Overall: System healthy
```

---

## PART 10: MIGRATION PLAN (v0 → v2)

### Phase 1: Preparation (30 min)
- [ ] Clone/fork v2 repository
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Run `python scripts/health-check.py`

### Phase 2: Data Migration (2 hours)
- [ ] Copy `Career_Portfolio_Master/Master_Resume.md` → `profile/materials/master-resume.md`
- [ ] Copy `Career_Portfolio_Master/Skills_Master.md` → `profile/materials/skills-master.yaml`
- [ ] Copy STAR stories → `profile/materials/stories/`
- [ ] Run `python scripts/migrate-from-v0.py ../old-repo`
- [ ] Validate: `python scripts/validate.py`

### Phase 3: Testing (1 hour)
- [ ] Run `/setup-wizard` (test interactive setup)
- [ ] Paste a test JD
- [ ] Run full `/apply-all` pipeline

### Phase 4: Cleanup (optional)
- [ ] Delete v0 repo (or archive)
- [ ] Update README.md

**Total time: ~4-5 hours**

---

## PART 11: ARCHITECTURAL OPTIONS & TRADE-OFFS

### Option A: Monolithic AI (Current v0)

**Pros:** Simple, works for single-user  
**Cons:** Not reusable, high token cost, model lock-in, tight coupling to Obsidian  
**Cost:** $15-20/month  
**Verdict:** ❌ Not recommended for scaling

### Option B: Modular AI + Sub-Agents (Recommended)

**Pros:** Reusable skills, lower cost, easy model swap, testable, scalable  
**Cons:** More files (~150), requires understanding state-passing  
**Cost:** $5-8/month  
**Verdict:** ✅ **RECOMMENDED** — Best balance of modularity, cost, maintainability

### Option C: Hybrid (Local LLM + Cloud API)

**Pros:** Lowest cost ($2-3/month), privacy, fast  
**Cons:** Requires 16GB+ RAM, slower than cloud, local maintenance  
**Cost:** $2-3/month  
**Verdict:** ⭐ Can be added later (6+ months) as optional fallback

### Recommended: **Option B + Optional C**

Start with Option B (modular, cloud-based). Migrate to Option C (local + cloud hybrid) once stable.

---

## PART 12: CRITICAL SUCCESS FACTORS

1. **State-Passing Discipline** — YAML files are source of truth; no in-memory state leakage
2. **Atomic Skills** — Each skill does ONE job; no multi-step skills
3. **Schema Validation** — Catch config errors early
4. **Cost Tracking** — Monitor daily token usage
5. **Determinism** — Reproducible results; no randomness

---

## PART 13: IMPLEMENTATION ROADMAP

### Phase 1: Foundation (Weeks 1-2)
- Scaffold folder structure
- Write config files + JSON schemas
- Implement setup-wizard skill
- Implement health-check.py

### Phase 2: Atomic Skills (Weeks 3-4)
- Input skills: parse-jd, parse-resume, ingest-user-input
- Analysis skills: go-no-go, ats-eval, company-research
- Generation skills: bullet-filter, keyword-injector, resume-format, cover-letter
- Export skills: md-to-docx, md-to-pdf

### Phase 3: Sub-Agents (Weeks 5-6)
- Intake agent
- Tailor agent
- Evaluate agent
- Apply agent (full pipeline)

### Phase 4: UI & Documentation (Weeks 7-8)
- CLI interface (Typer + Rich)
- Complete documentation
- Migration script

### Phase 5: Polish (Weeks 9-10)
- Error handling & retries
- Cost tracking
- Optional: scrapers
- Final testing

---

## PART 14: COMPLETE ARCHITECTURE DIAGRAM

```
┌──────────────────────────────────────────────────────────────────┐
│             AI CAREER COMPANION v2 ARCHITECTURE                  │
└──────────────────────────────────────────────────────────────────┘

                         USER LAYER
                    (CLI + TUI Dashboard)
                            │
                            ▼
                  ┌──────────────────────┐
                  │  Typer CLI Commands  │
                  │ /setup /intake /apply│
                  └──────────────────────┘
                            │
                            ▼
                ┌─────────────────────────────┐
                │   SUB-AGENT ORCHESTRATION   │
                ├─────────────────────────────┤
                │ ┌──────────┐ ┌──────────┐  │
                │ │  Intake  │ │  Tailor  │  │
                │ │  Agent   │ │  Agent   │  │
                │ └──────────┘ └──────────┘  │
                │ ┌──────────┐ ┌──────────┐  │
                │ │ Evaluate │ │  Apply   │  │
                │ │  Agent   │ │  Agent   │  │
                │ └──────────┘ └──────────┘  │
                └────────────┬────────────────┘
                             │
                             ▼
                  ┌──────────────────────┐
                  │    ATOMIC SKILLS     │
                  ├──────────────────────┤
                  │ Input  Analysis Gen  │
                  │ skills skills  skills│
                  │ (18 total)           │
                  └──────────┬───────────┘
                             │
            ┌────────────────┼─────────────────┐
            ▼                ▼                 ▼
        ┌────────┐   ┌──────────────┐   ┌──────────┐
        │  YAML  │   │   CONFIG/    │   │ PROFILE/ │
        │ STATE  │   │   MODELS.YAML│   │MATERIALS │
        │ FILES  │   │              │   │          │
        └────────┘   └──────────────┘   └──────────┘
```

---

## FINAL RECOMMENDATIONS

### Architectural Choice: **Option B (Modular AI with Sub-Agents)**

✅ **Justification:**
- Modularity & reusability
- 50-60% cost reduction vs v0
- Easy model swaps
- Testable & maintainable
- Production-ready

### Next Steps

1. **Review this blueprint** with your team
2. **Decide on timeline** (9-10 weeks for full implementation)
3. **Allocate resources** (1-2 engineers for foundation work)
4. **Begin Phase 1** (folder structure, config system, setup wizard)
5. **Iterate & validate** (health checks at each phase)

### Success Metrics

- **Cost:** Reduce from $15-20/month to $5-8/month
- **Modularity:** 20+ reusable, testable skills
- **Scalability:** Support multiple concurrent users
- **Maintainability:** All config version-controlled
- **Model Agnostic:** Swap models via config change

---

## APPENDIX: CRITICAL FILES TO CREATE FIRST

### Foundation (Week 1)
1. `/config/app.yaml` — Global settings
2. `/config/user.yaml` — User template
3. `/config/models.yaml` — Model routing
4. `/config/career.yaml` — Career strategy
5. `/config/schema/*.json` — Validation schemas
6. `/scripts/setup.py` — Setup wizard
7. `/scripts/validate.py` — Validation
8. `/scripts/health-check.py` — Diagnostics

### Core Skills (Week 2-3)
1. `/skills/meta/setup-wizard/SKILL.md`
2. `/skills/input/parse-jd/parser.py`
3. `/skills/analysis/ats-eval/SKILL.md`
4. `/skills/generation/resume-format/SKILL.md`
5. `/skills/export/md-to-docx/converter.py`

### Sub-Agents (Week 4)
1. `/agents/intake-agent/agent.py`
2. `/agents/tailor-agent/agent.py`
3. `/agents/evaluate-agent/agent.py`
4. `/agents/apply-agent/agent.py`

---

**Document Status:** Ready for implementation  
**Last Updated:** April 24, 2026  
**Next Review:** After Phase 1 completion
