# ARCHITECTURE QUICK REFERENCE
### AI Career Companion v2

**For quick lookup during implementation and decision-making**

---

## 1. FOLDER STRUCTURE AT A GLANCE

```
ai-career-companion/
├── config/                 # YAML configs (source of truth)
├── profile/               # User data (identity, materials, preferences)
├── applications/          # Job applications (one folder per company)
├── skills/               # 18 atomic skills (input, analysis, gen, export)
├── agents/               # 5 sub-agents (orchestration)
├── scrapers/             # Optional website crawling
├── temp/                 # State files (auto-cleanup)
├── logs/                 # JSON structured logging
├── backups/              # Daily/weekly snapshots
├── docs/                 # Documentation
├── tests/                # Unit + integration tests
└── scripts/              # Utility scripts (setup, validate, backup)
```

---

## 2. ATOMIC SKILLS QUICK LOOKUP

| Skill | Purpose | Input | Output | Type | Cost |
|-------|---------|-------|--------|------|------|
| `parse-jd` | Extract JD metadata | Raw text | Parsed YAML | Python | Free |
| `parse-resume` | Extract resume content | DOCX/MD/PDF | Parsed YAML | Python | Free |
| `go-no-go` | Skills matching gate | JD + skills | Verdict | LLM T1 | $0.50 |
| `ats-eval` | Score resume vs JD | Resume + JD | Score 0-100 | LLM T1 | $1.50 |
| `bullet-filter` | Reorder by relevance | Bullets + JD | Filtered YAML | LLM T1 | $1.00 |
| `keyword-injector` | Inject JD keywords | Bullets + KWs | Injected YAML | Python | Free |
| `resume-format` | Format to markdown | Bullets + template | MD file | Python | Free |
| `cover-letter` | Write cover letter | JD + template | MD file | LLM T2 | $3.00 |
| `md-to-docx` | Markdown to Word | MD | DOCX | Python | Free |
| `md-to-pdf` | Markdown to PDF | MD | PDF | Python | Free |

**Full list:** See ARCHITECTURE_v2_BLUEPRINT.md (Part 2)

---

## 3. SUB-AGENTS WORKFLOW

```
User Input: Raw JD
    ↓
[INTAKE AGENT]
  parse-jd → metadata-extract → folder-init
  Output: applications/{slug}/
    ↓
[GO-NO-GO CHECK]
  Match JD vs skills → GO/NO-GO decision
  ↓
[TAILOR AGENT]
  bullet-filter → keyword-injector → resume-format
  Output: applications/{slug}/resume-tailored.md
    ↓
[EVALUATE AGENT] (Loop max 3x)
  ats-eval → feedback → re-tailor (if score < 85)
  Output: applications/{slug}/ats-report.yaml
    ↓
[APPLY AGENT] (Full pipeline)
  ↑ All of above ↑ + cover-letter → md-to-docx → package-export
  Output: Complete application package (.zip)
```

---

## 4. STATE-PASSING RULES

| Rule | Implementation | Example |
|------|---|---|
| **Single source of truth** | YAML files in `temp/` | `temp/jd-parsed.yaml` |
| **Atomic writes** | Each skill writes 1 file | `parse-jd` writes `jd-parsed.yaml` |
| **Immutable reads** | Read previous output; don't modify | `tailor-agent` reads `jd-parsed.yaml` |
| **Lock files** | Prevent concurrent execution | `temp/lock-files/parse-jd.lock` |
| **Serial execution** | No parallel skill runs | Max 1 skill per session |
| **Auto-cleanup** | Wipe `temp/` at session end | `session-close` runs archival |

---

## 5. PYTHON vs AI DECISION MATRIX (Simplified)

| Task Type | Use | Why |
|-----------|-----|-----|
| **File I/O, parsing, conversion** | Python | Deterministic, no hallucination |
| **Keyword matching, filtering** | LLM Tier 1 (Haiku) | Fast judgment calls |
| **Narrative, creativity** | LLM Tier 2 (Opus) | Nuance & context needed |
| **Validation, schema checking** | Python | Deterministic rule-based |
| **Web scraping** | Python | No LLM needed |

---

## 6. CONFIGURATION FILES QUICK REFERENCE

### `config/app.yaml`
```yaml
paths: { profile, applications, temp, logs, backups }
logging: { level, format, retention_days, files }
backups: { enabled, strategy, retention_days }
performance: { max_parallel_skills: 1, timeout_seconds }
features: { scrapers_enabled, first_run_wizard, schema_validation }
```

### `config/user.yaml`
```yaml
identity: { name, email, phone, location, timezone }
career: { target_roles, salary_floor, salary_aspiration, experience_years }
preferences: { tutorial_mode, language, theme }
setup_complete: true/false
```

### `config/models.yaml`
```yaml
tier_1: { provider, model, cost_per_1k_input, cost_per_1k_output, use_for: [...] }
tier_2: { provider, model, cost_per_1k_input, cost_per_1k_output, use_for: [...] }
fallback: { provider: "local", model: "ollama:mistral" }
token_budget: { daily_limit, warning_threshold, per_session_limit }
```

### `config/career.yaml`
```yaml
go_no_go:
  green_light: { skills, salary_min, description }
  yellow_light: { skills, salary_min, description }
  red_light: { skills, description }

strategic_framing:
  okta: { allowed, avoid, reason }
  iac: { allowed, avoid, reason }

resume_fabrication:
  allowed: [ list of allowed transformations ]
  not_allowed: [ list of NOT allowed changes ]
```

---

## 7. SKILLS REGISTRY (`config/skills.yaml`)

```yaml
skills:
  skill-name:
    description: "What it does"
    tier: "1 or 2"
    dependencies: [ "other-skills" ]
    impl: "python or ai"
    ai_tier: "1 or 2" (if impl: ai)
    timeout_seconds: 60
    cost_estimate: 1.50
    enabled: true
```

---

## 8. JSON SCHEMA FILES

Located in `config/schema/`:
- `user.schema.json` — Validates `config/user.yaml`
- `app.schema.json` — Validates `config/app.yaml`
- `job_analysis.schema.json` — Validates application analysis.md
- `resume.schema.json` — Validates resume structure
- `config.schema.json` — Meta-schema for all configs

---

## 9. STATE FILE FORMAT (Canonical YAML)

```yaml
# Header (required)
version: "1.0"
timestamp: "2026-04-24T10:30:00Z"
schema: "https://schema.example.com/jd-parsed.json"
skill: "parse-jd"
session_id: "sess-20260424-103000"

# Payload (varies by skill)
payload:
  field1: value1
  field2: value2
  # ... skill-specific fields ...

# Status (required)
status: "success"  # or "error", "warning"
duration_ms: 1250
tokens_used: 342
cost_usd: 0.35
error_message: null
warnings: []
```

---

## 10. APPLICATION FOLDER STRUCTURE

```
applications/
└── {company-slug}/
    ├── metadata.yaml                    # Company, role, salary, dates
    ├── jd-original.md                   # Raw JD (reference)
    ├── analysis.md                      # Go/No-Go analysis
    ├── resume-tailored.md               # Tailored resume (markdown)
    ├── resume-tailored.docx             # Tailored resume (Word)
    ├── cover-letter.md                  # Tailored cover letter
    ├── interview-guide.md               # STAR mapping + practice Qs
    ├── ats-report.yaml                  # ATS score + feedback
    └── status-log.yaml                  # Timeline: applied, interviewed, rejected
```

---

## 11. LOGGING STREAMS

| File | Purpose | Format | Rotation |
|------|---------|--------|----------|
| `logs/app.log` | All events | JSON Lines | Monthly |
| `logs/errors.log` | Errors/exceptions | JSON Lines | Monthly |
| `logs/ai-calls.log` | LLM API calls + costs | JSON Lines | Monthly |
| `logs/performance.log` | Timing metrics | JSON Lines | Monthly |

---

## 12. COST BREAKDOWN (Per Application)

| Component | Tier 1 Cost | Tier 2 Cost |
|-----------|---|---|
| `go-no-go` | $0.50 | - |
| `bullet-filter` | $1.00 | - |
| `ats-eval` | $1.50 | - |
| `interview-prep` | - | $3.00 |
| `cover-letter` | - | $3.00 |
| `resume-tailor` | $1.00 | $2.00 |
| **Total (Haiku)** | **$4.00** | - |
| **Total (Opus)** | **$1.00** | **$8.00** |
| **Mixed (Recommended)** | - | **~$10-12** |

**Monthly estimate:** 5-10 applications × $10 = $50-100  
**With optimization:** $20-40/month

---

## 13. UNIT TEST CHECKLIST

- [ ] `test_parse_jd.py` — Parser correctness + edge cases
- [ ] `test_parse_resume.py` — DOCX, MD, PDF support
- [ ] `test_ats_eval.py` — Scoring accuracy
- [ ] `test_go_no_go.py` — Gate logic
- [ ] `test_bullet_filter.py` — Relevance ranking
- [ ] `test_keyword_injector.py` — Deterministic injection
- [ ] `test_md_to_docx.py` — Conversion quality
- [ ] `test_config_validation.py` — Schema validation

---

## 14. INTEGRATION TEST CHECKLIST

- [ ] `test_intake_agent.py` — parse-jd → folder-init
- [ ] `test_tailor_agent.py` — bullet-filter → resume-format
- [ ] `test_evaluate_agent.py` — ats-eval loop (max 3 cycles)
- [ ] `test_apply_agent.py` — Full end-to-end pipeline

---

## 15. CLI COMMANDS (Typer)

```bash
# Setup
python main.py setup                    # First-run interactive setup

# Intake
python main.py intake --jd-file jd.txt  # Process JD

# Apply
python main.py apply --jd-file jd.txt   # Full pipeline

# Status
python main.py status                   # Show applications

# Export
python main.py export --company acme    # Export package

# Help
python main.py --help                   # Show all commands
```

---

## 16. MIGRATION FROM v0 STEPS

1. **Backup:** Copy old repo
2. **Setup:** `python scripts/setup.py`
3. **Config:** `python scripts/migrate-from-v0.py ../old-repo`
4. **Validate:** `python scripts/validate.py`
5. **Test:** Run `/setup`, `/apply` on test JD
6. **Done:** Delete old repo (or archive)

**Estimated time:** 2-4 hours

---

## 17. FIRST-RUN SETUP WIZARD

```
$ python scripts/setup.py

1. Dependency check ✅
2. Interactive interview
   - Name, email, phone
   - Target roles (3-5)
   - Salary floor/aspiration
   - Location/timezone
   - Professional persona
   - Tutorial mode? (yes/no)
3. Import existing resume? (optional)
4. Write config/user.yaml
5. Create profile/identity/
6. Success! ✅
```

---

## 18. HEALTH CHECK SCRIPT

```bash
python scripts/health-check.py

✅ config/app.yaml found
✅ config/user.yaml valid
✅ python-docx installed
⚠️  CLAUDE_API_KEY not set
✅ profile/ folder exists
✅ Applications folder writable
❌ 1 warning found
⚠️  Setup: export CLAUDE_API_KEY="..."
✅ Overall: System healthy
```

---

## 19. BACKUP STRATEGY

| Backup Type | Frequency | Retention | Location |
|-------------|-----------|-----------|----------|
| Daily | Every 24h | 30 days | `backups/daily/` |
| Weekly | Every 7 days | 12 weeks | `backups/weekly/` |
| Manual | On demand | Forever (manual) | `backups/manual/` |

**Restore:** `tar -xzf backups/daily/backup-2026-04-24.tar.gz -C /`

---

## 20. PERFORMANCE TARGETS

| Metric | Target | Acceptable |
|--------|--------|-----------|
| Setup wizard | < 2 min | < 5 min |
| Parse JD | < 5 sec | < 10 sec |
| Parse resume | < 3 sec | < 10 sec |
| Full apply pipeline | < 2 min | < 5 min |
| Memory usage | < 500MB | < 1GB |
| Disk space (all apps) | < 500MB | < 2GB |

---

## 21. KEY DECISIONS & RATIONALES

| Decision | Choice | Why |
|----------|--------|-----|
| **Architecture** | Modular (Option B) | Reusable, testable, scalable |
| **State Passing** | YAML files in temp/ | Deterministic, debuggable |
| **Python vs AI** | Hybrid (Python + LLM) | Cost-efficient, reliable |
| **Configuration** | YAML (centralized) | Version-controlled, readable |
| **Logging** | JSON Lines | Machine-parseable, queryable |
| **Model Routing** | Tier 1 (Haiku) + Tier 2 (Opus) | Cost-benefit optimized |
| **CLI Framework** | Typer + Rich | Modern, clean UX |
| **Testing** | Pytest (unit + integration) | Industry standard |

---

## 22. COMMON TASKS DURING DEVELOPMENT

### Add New Skill
1. Create `skills/{category}/{skill-name}/SKILL.md`
2. Implement `skills/{category}/{skill-name}/script.py` (or prompts.yaml for LLM)
3. Add entry to `config/skills.yaml`
4. Write unit test: `tests/unit/test_{skill_name}.py`
5. Test state file generation

### Add New Config
1. Create YAML file in `config/`
2. Create JSON schema in `config/schema/`
3. Update `scripts/validate.py`
4. Document in `docs/API.md`

### Debug State Passing
1. Check `temp/` folder for state files
2. Validate YAML syntax: `python -m yaml config/user.yaml`
3. Check timestamps (are they recent?)
4. Check lock files (is skill stuck?)
5. Review `logs/app.log` (search for ERROR)

---

## 23. RED FLAGS & TROUBLESHOOTING

| Issue | Check | Fix |
|-------|-------|-----|
| Setup wizard fails | `logs/errors.log` | Check API key env var |
| Parse JD returns empty | Input file size > 10MB? | Truncate and retry |
| Tailor agent hangs | Lock file stuck? | `rm temp/lock-files/*.lock` |
| Cost higher than expected | Review `logs/ai-calls.log` | Optimize prompts |
| Config validation fails | Check YAML syntax | Use `yamllint config/` |
| Backups not running | Check `logs/app.log` | Check disk space |

---

## 24. TIMELINE AT A GLANCE

| Week | Focus | Deliverable |
|------|-------|------------|
| 1-2 | Foundation | Config, schemas, setup wizard |
| 3-4 | Atomic Skills | 18 skills implemented |
| 5-6 | Sub-Agents | 5 agents orchestrating |
| 7-8 | UI & Migration | CLI + documentation |
| 9-10 | Polish | Errors, optimization, optional features |

**Total:** ~400-500 hours | **Team:** 1-2 engineers | **Timeline:** 10 weeks

---

## 25. SUCCESS CRITERIA CHECKLIST

- [ ] System is AI-model agnostic (can swap models via config)
- [ ] All config version-controlled (YAML files)
- [ ] All state deterministic (YAML in temp/)
- [ ] Cost reduced by 50-60% vs v0 ($5-8/month)
- [ ] 20+ reusable, testable skills
- [ ] Multi-user ready
- [ ] All architecture documented
- [ ] End-to-end pipeline tested
- [ ] Zero critical bugs
- [ ] Full documentation complete

---

## QUICK LINKS

- **Full Architecture:** See `ARCHITECTURE_v2_BLUEPRINT.md`
- **Implementation Checklist:** See `IMPLEMENTATION_CHECKLIST.md`
- **Code Examples:** See `docs/EXAMPLES.md` (in implementation)
- **API Reference:** See `docs/API.md` (in implementation)
- **Troubleshooting:** See `docs/TROUBLESHOOTING.md` (in implementation)

---

**Version:** 2.0.0  
**Last Updated:** April 24, 2026  
**Status:** Ready for Implementation
