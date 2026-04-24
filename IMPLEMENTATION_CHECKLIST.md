# IMPLEMENTATION CHECKLIST: AI Career Companion v2

**Timeline:** 9-10 weeks | **Team:** 1-2 engineers | **Effort:** ~400-500 hours

---

## PHASE 1: FOUNDATION (Weeks 1-2)

### Week 1: Infrastructure & Configuration

#### Day 1-2: Folder Structure
- [ ] Create root directories: `config/`, `profile/`, `applications/`, `skills/`, `agents/`, `temp/`, `logs/`, `backups/`, `docs/`, `tests/`, `scripts/`
- [ ] Create subdirectories for each skill category
- [ ] Add `.gitignore` files (especially `temp/*` and `logs/*`)
- [ ] Create `VERSION` file with `2.0.0`

#### Day 3-4: Configuration Files
- [ ] Write `config/app.yaml` (global settings)
- [ ] Write `config/user.yaml` (user profile template)
- [ ] Write `config/models.yaml` (model routing)
- [ ] Write `config/career.yaml` (career strategy & go/no-go gates)
- [ ] Write `config/skills.yaml` (skill registry)
- [ ] Validate all YAML syntax

#### Day 5: JSON Schemas
- [ ] Create `config/schema/user.schema.json`
- [ ] Create `config/schema/app.schema.json`
- [ ] Create `config/schema/job_analysis.schema.json`
- [ ] Create `config/schema/resume.schema.json`
- [ ] Test schema validation on sample configs
- [ ] Create `config/schema/config.schema.json` (meta-schema)

#### Day 6-7: Python Scripts Infrastructure
- [ ] Create `scripts/setup.py` (first-run setup wizard)
- [ ] Create `scripts/validate.py` (config validation)
- [ ] Create `scripts/health-check.py` (system diagnostics)
- [ ] Create `scripts/backup.py` (backup automation)
- [ ] Create `scripts/restore.py` (restore from backup)
- [ ] Create `scripts/migrate-from-v0.py` (migration script)
- [ ] Test all scripts on your system

#### Deliverables
- ✅ Complete folder structure
- ✅ All config files (YAML)
- ✅ All JSON schemas
- ✅ All utility scripts (Python)
- ✅ System passes health-check

### Week 2: Setup Wizard & Documentation

#### Day 8-9: Setup Wizard Skill
- [ ] Create `skills/meta/setup-wizard/SKILL.md`
- [ ] Create `skills/meta/setup-wizard/script.py`
- [ ] Create `skills/meta/setup-wizard/prompts.yaml`
- [ ] Test interactive setup on fresh install
- [ ] Ensure it populates `config/user.yaml` + `profile/identity/`

#### Day 10: Session Management Skills
- [ ] Create `skills/meta/session-start/SKILL.md`
- [ ] Create `skills/meta/session-start/check-due.py`
- [ ] Create `skills/meta/session-close/SKILL.md`
- [ ] Create `skills/meta/session-close/state-dump.py`
- [ ] Create `skills/meta/session-close/backup.py`

#### Day 11-13: Documentation
- [ ] Write `README.md` (project overview & quick start)
- [ ] Write `docs/API.md` (skill & agent reference)
- [ ] Write `docs/DEPLOYMENT.md` (setup guide)
- [ ] Write `.env.example` (environment template)
- [ ] Create `CHANGELOG.md` (version history)
- [ ] Create `LICENSE` file (MIT or Apache 2.0)

#### Day 14: Testing & Validation
- [ ] Test setup-wizard end-to-end
- [ ] Test health-check on fresh installation
- [ ] Test config validation with invalid inputs
- [ ] Verify all logs are being written to `logs/`
- [ ] Verify backups work

#### Deliverables
- ✅ Setup wizard works (interactive, creates profile)
- ✅ Session management skills implemented
- ✅ All documentation complete
- ✅ All scripts tested

---

## PHASE 2: ATOMIC SKILLS (Weeks 3-4)

### Week 3: Input & Analysis Skills

#### Day 15-16: Input Processing Skills
- [ ] Create `skills/input/parse-jd/SKILL.md`
- [ ] Implement `skills/input/parse-jd/parser.py`
  - [ ] Extract company, role, salary, keywords, location, remote
  - [ ] Return JSON with status, warnings
  - [ ] Test on 10+ real job descriptions
- [ ] Create `skills/input/parse-resume/SKILL.md`
- [ ] Implement `skills/input/parse-resume/parser.py`
  - [ ] Support .docx (python-docx)
  - [ ] Support .md (markdown parser)
  - [ ] Support .pdf (pypdf)
  - [ ] Extract name, email, skills, experience
  - [ ] Test on 3+ real resumes
- [ ] Create `skills/input/ingest-user-input/SKILL.md`
- [ ] Implement validator for user form data

#### Day 17-18: Analysis Skills
- [ ] Create `skills/analysis/go-no-go/SKILL.md`
- [ ] Implement `skills/analysis/go-no-go/matcher.py`
  - [ ] Match JD keywords vs skills-master
  - [ ] Return verdict (GO, YELLOW, NO-GO) with score
  - [ ] Test on 5+ JDs
- [ ] Create `skills/analysis/ats-eval/SKILL.md`
- [ ] Implement `skills/analysis/ats-eval/scorer.py`
  - [ ] Score resume vs JD (keyword matching)
  - [ ] Return 0-100 score + feedback
  - [ ] Test on 5+ resume+JD pairs
- [ ] Create `skills/analysis/company-research/SKILL.md`
- [ ] Implement `skills/analysis/company-research/scraper.py`

#### Day 19-20: Unit Tests
- [ ] Write `tests/unit/test_parse_jd.py`
- [ ] Write `tests/unit/test_parse_resume.py`
- [ ] Write `tests/unit/test_go_no_go.py`
- [ ] Write `tests/unit/test_ats_eval.py`
- [ ] All unit tests pass ✅

#### Day 21: Integration Testing
- [ ] Test parse-jd → go-no-go pipeline
- [ ] Test parse-resume → ats-eval pipeline
- [ ] Verify state files are created correctly
- [ ] Verify lock files prevent concurrent execution

#### Deliverables
- ✅ 5 input/analysis skills fully implemented
- ✅ Unit tests for all skills
- ✅ Integration tests for key pipelines
- ✅ 100+ real examples tested

### Week 4: Generation & Export Skills

#### Day 22-23: Generation Skills
- [ ] Create `skills/generation/bullet-filter/SKILL.md`
- [ ] Implement bullet filtering (LLM-based or rules)
  - [ ] Reorder bullets by JD relevance
  - [ ] Test on 5+ resume+JD pairs
- [ ] Create `skills/generation/keyword-injector/SKILL.md`
- [ ] Implement `skills/generation/keyword-injector/injector.py`
  - [ ] Deterministically inject keywords
  - [ ] Test with 50+ keyword combinations
- [ ] Create `skills/generation/resume-format/SKILL.md`
- [ ] Implement `skills/generation/resume-format/formatter.py`
  - [ ] Format bullets → markdown resume
  - [ ] Apply template styling
  - [ ] Test output formatting

#### Day 24-25: Cover Letter & Outreach Skills
- [ ] Create `skills/generation/cover-letter/SKILL.md`
- [ ] Implement cover letter writer
  - [ ] Use LLM Tier 2 (Opus)
  - [ ] Test 5+ company/role combinations
- [ ] Create `skills/generation/outreach/SKILL.md`
- [ ] Implement outreach message templates

#### Day 26-27: Export Skills
- [ ] Create `skills/export/md-to-docx/SKILL.md`
- [ ] Implement `skills/export/md-to-docx/converter.py`
  - [ ] Use python-docx
  - [ ] Use professional template
  - [ ] Test 10+ markdown files
- [ ] Create `skills/export/md-to-pdf/SKILL.md`
- [ ] Implement `skills/export/md-to-pdf/converter.py`
  - [ ] Use reportlab or pypdf
  - [ ] Preserve formatting
  - [ ] Test 10+ markdown files
- [ ] Create `skills/export/package-export/SKILL.md`
- [ ] Implement application package bundler

#### Day 28: All Tests
- [ ] Write unit tests for all generation/export skills
- [ ] Write integration tests
- [ ] End-to-end test: parse-jd → tailor → evaluate → export pipeline
- [ ] All tests pass ✅

#### Deliverables
- ✅ 9 generation/export skills fully implemented
- ✅ Unit tests + integration tests
- ✅ All conversion tools working (MD → DOCX, MD → PDF)
- ✅ Real resumes successfully converted

---

## PHASE 3: SUB-AGENTS (Weeks 5-6)

### Week 5: Agent Infrastructure & Intake Agent

#### Day 29-30: Agent Framework
- [ ] Create `agents/README.md` (agent specs & patterns)
- [ ] Implement base agent class (Python state machine)
- [ ] Define state file format (version, timestamp, schema, payload)
- [ ] Implement state validation against schemas
- [ ] Implement lock file mechanism

#### Day 31-32: Intake Agent
- [ ] Create `agents/intake-agent/workflow.md` (visual workflow)
- [ ] Implement `agents/intake-agent/agent.py`
  - [ ] Read raw JD text
  - [ ] Call parse-jd skill
  - [ ] Validate salary gate (vs config/user.yaml)
  - [ ] Create `applications/{slug}/` folder
  - [ ] Write metadata.yaml
  - [ ] Return success status
- [ ] Create `agents/intake-agent/state.schema.json`
- [ ] Test intake agent on 10+ JDs

#### Day 33-34: Tailor Agent
- [ ] Create `agents/tailor-agent/workflow.md`
- [ ] Implement `agents/tailor-agent/agent.py`
  - [ ] Read JD keywords (from parse-jd output)
  - [ ] Call bullet-filter
  - [ ] Call keyword-injector
  - [ ] Call resume-format
  - [ ] Write applications/{slug}/resume-tailored.md
  - [ ] Return success status
- [ ] Create `agents/tailor-agent/state.schema.json`
- [ ] Test tailor agent on 5+ JDs

#### Day 35: Integration Tests (Agents)
- [ ] Test intake-agent → tailor-agent pipeline
- [ ] Verify state files flow correctly
- [ ] Test lock files prevent concurrent execution
- [ ] Test error handling & recovery

#### Deliverables
- ✅ Agent framework implemented (state machine, validation)
- ✅ Intake agent working (JD → application folder)
- ✅ Tailor agent working (master resume → tailored resume)
- ✅ Integration tests passing

### Week 6: Evaluate & Apply Agents

#### Day 36-37: Evaluate Agent
- [ ] Create `agents/evaluate-agent/workflow.md` (with loop logic)
- [ ] Implement `agents/evaluate-agent/agent.py`
  - [ ] Loop logic: ats-eval → feedback → re-tailor (max 3 cycles)
  - [ ] Exit on score ≥ 85 or cycle 3 reached
  - [ ] Write applications/{slug}/ats-report.yaml
  - [ ] Return verdict (PASS, BORDERLINE, FAIL)
- [ ] Create `agents/evaluate-agent/state.schema.json`
- [ ] Test on 10+ resumes, verify loop logic

#### Day 38-39: Apply Agent (Full Pipeline)
- [ ] Create `agents/apply-agent/workflow.md` (complete pipeline diagram)
- [ ] Implement `agents/apply-agent/agent.py`
  - [ ] Orchestrate: intake → go-no-go → tailor → evaluate → cover-letter → md-to-docx → package-export
  - [ ] Handle NO-GO verdict (exit early)
  - [ ] Return fully packaged application
- [ ] Create `agents/apply-agent/state.schema.json`
- [ ] Test end-to-end: raw JD → complete application package

#### Day 40-41: Research Agent & Polish
- [ ] Create `agents/research-agent/workflow.md`
- [ ] Implement `agents/research-agent/agent.py`
  - [ ] Orchestrate: company-research + synthesis
  - [ ] Return company insights
- [ ] Write comprehensive agent documentation
- [ ] Test all 5 agents with realistic data

#### Day 42: Final Integration Testing
- [ ] End-to-end test: Apply agent with real JD
- [ ] Generate complete application package
- [ ] Verify all files created correctly
- [ ] Verify cost tracking in logs/ai-calls.log
- [ ] All tests pass ✅

#### Deliverables
- ✅ 5 sub-agents fully implemented
- ✅ Complete end-to-end pipeline working
- ✅ Full application packages generated
- ✅ All integration tests passing

---

## PHASE 4: UI & DOCUMENTATION (Weeks 7-8)

### Week 7: CLI Interface & Documentation

#### Day 43-44: Typer CLI
- [ ] Install Typer + Rich dependencies
- [ ] Create main CLI entry point (`main.py`)
- [ ] Implement `/setup` command (runs setup-wizard)
- [ ] Implement `/intake` command (paste JD)
- [ ] Implement `/apply` command (full pipeline)
- [ ] Implement `/status` command (show application status)
- [ ] Implement `/export` command (export packages)
- [ ] Test all commands

#### Day 45-46: Rich Output Formatting
- [ ] Add colored tables for application lists
- [ ] Add progress bars during skill execution
- [ ] Add styled error/warning messages
- [ ] Add formatted status reports
- [ ] Test output on various terminal widths

#### Day 47-48: Documentation
- [ ] Write comprehensive `docs/API.md` (skill reference)
- [ ] Write `docs/MIGRATION.md` (v0 → v2 guide)
- [ ] Write `docs/DEPLOYMENT.md` (setup instructions)
- [ ] Write `docs/TROUBLESHOOTING.md` (common issues)
- [ ] Write `docs/EXAMPLES.md` (worked examples)
- [ ] Create quick-start guide in README.md

#### Day 49-50: Testing & Polish
- [ ] Test all CLI commands
- [ ] Test error handling & messages
- [ ] Verify help text is clear
- [ ] Test on macOS, Linux, Windows
- [ ] Documentation review & spell-check

#### Deliverables
- ✅ Full CLI interface (Typer)
- ✅ Rich output formatting
- ✅ Complete documentation set
- ✅ All commands tested

### Week 8: Migration & Final Testing

#### Day 51-52: Migration Script
- [ ] Implement `scripts/migrate-from-v0.py`
  - [ ] Copy master resume
  - [ ] Convert USER_CONFIG.md → config/user.yaml
  - [ ] Copy applications folder
  - [ ] Validate new structure
- [ ] Test migration on actual v0 repo
- [ ] Document migration process

#### Day 53-54: Testing & QA
- [ ] Run health-check on clean installation
- [ ] Test setup-wizard on fresh system
- [ ] Test full apply pipeline (10+ applications)
- [ ] Verify cost tracking
- [ ] Verify logging (app, errors, ai-calls)
- [ ] Verify backups work
- [ ] Performance testing (timings, memory)

#### Day 55-56: Optional Enhancements
- [ ] Add optional: Textual dashboard (interactive TUI)
- [ ] Add optional: Web API (FastAPI)
- [ ] Add optional: Scrapers (Greenhouse, Lever, Ashby)
- [ ] Add optional: Local LLM fallback (Ollama)

#### Deliverables
- ✅ Migration script tested
- ✅ Complete end-to-end system working
- ✅ All documentation complete
- ✅ QA sign-off

---

## PHASE 5: POLISH & OPTIMIZATION (Weeks 9-10)

### Week 9: Error Handling & Cost Optimization

#### Day 57-58: Error Handling
- [ ] Add retry logic (with exponential backoff) for LLM API calls
- [ ] Add graceful degradation (fallback to Tier 1 if Tier 2 fails)
- [ ] Add timeout handling
- [ ] Add disk space checks
- [ ] Test all error paths

#### Day 59-60: Cost Optimization
- [ ] Implement cost tracking dashboard
- [ ] Set daily cost alerts
- [ ] Optimize prompts for token efficiency
- [ ] Cache common responses
- [ ] Analyze actual costs vs estimates

#### Day 61-62: Performance Tuning
- [ ] Profile skill execution times
- [ ] Optimize slow operations
- [ ] Add caching where appropriate
- [ ] Reduce redundant API calls
- [ ] Document performance benchmarks

#### Deliverables
- ✅ Robust error handling
- ✅ Cost tracking & optimization
- ✅ Performance benchmarks documented

### Week 10: Final Polish & Launch

#### Day 63-64: Optional Features
- [ ] Scrapers (Greenhouse, Lever, Ashby)
  - [ ] Implement each scraper
  - [ ] Store jobs in JSONL format
  - [ ] Implement filtering
  - [ ] Test on real job boards
- [ ] Local LLM fallback
  - [ ] Implement Ollama integration
  - [ ] Test fallback logic
  - [ ] Document setup

#### Day 65-66: Final Testing & Bug Fixes
- [ ] Full regression testing
- [ ] User acceptance testing (if possible)
- [ ] Fix any bugs found
- [ ] Performance validation
- [ ] Security review

#### Day 67-70: Documentation & Handoff
- [ ] Final documentation review
- [ ] Create deployment checklist
- [ ] Create quick-reference guide
- [ ] Create architecture decision record (DECISIONS.md)
- [ ] Create changelog for v2.0.0
- [ ] Prepare handoff documentation

#### Deliverables
- ✅ All optional features implemented
- ✅ Full system tested & validated
- ✅ Complete documentation set
- ✅ Ready for production deployment

---

## SUMMARY CHECKLIST

### Core Deliverables
- [ ] Complete folder structure (35+ dirs, 150+ files)
- [ ] All configuration files (YAML, JSON schemas)
- [ ] All utility scripts (Python)
- [ ] 18 atomic skills fully implemented
- [ ] 5 sub-agents with full orchestration
- [ ] Complete CLI interface (Typer + Rich)
- [ ] Full documentation set
- [ ] Migration script from v0
- [ ] Comprehensive test suite
- [ ] Cost tracking & optimization
- [ ] Logging, backups, schema validation

### Testing
- [ ] Unit tests for all skills ✅
- [ ] Integration tests for agent pipelines ✅
- [ ] End-to-end tests (full application) ✅
- [ ] Error handling tests ✅
- [ ] Performance tests ✅
- [ ] Cross-platform tests (Windows, Mac, Linux) ✅

### Quality Metrics
- [ ] Code coverage: ≥ 80%
- [ ] All tests passing
- [ ] Zero critical bugs
- [ ] Documentation complete
- [ ] All edge cases handled
- [ ] Cost < $10/month

### Success Criteria
- ✅ System is AI-model agnostic (can swap Claude, GPT-4, Gemini)
- ✅ All config version-controlled (YAML files)
- ✅ All state deterministic (YAML files in temp/)
- ✅ Cost reduced by 50-60% vs v0
- ✅ Modularity: 20+ reusable, testable skills
- ✅ Scalability: Ready for multi-user
- ✅ Maintainability: All architecture documented

---

## NOTES FOR THE TEAM

### Critical Path
1. **Week 1-2:** Config system + setup wizard (blocks everything)
2. **Week 3-4:** Atomic skills (can parallelize)
3. **Week 5-6:** Sub-agents (depends on skills complete)
4. **Week 7-8:** UI + migration (can start after week 5)
5. **Week 9-10:** Polish + optional features

### Parallelization Opportunities
- Week 3-4: Multiple engineers can work on different skill categories in parallel
- Week 7-8: One engineer on migration, one on UI

### Risk Factors
- **LLM API dependencies:** Ensure API keys are always available
- **Schema complexity:** Validate early and often
- **State management:** Critical—test state-passing extensively
- **Performance:** Monitor timings from day 1

### Assumptions
- Budget for LLM API costs (~$10-20/month for development)
- Python 3.10+ available on all systems
- Git version control available
- 1-2 engineers full-time for 10 weeks

---

## SUCCESS METRICS

### Post-Implementation (Week 10+)
- [ ] System deployed and operational
- [ ] All documentation complete & reviewed
- [ ] Zero critical bugs in first 2 weeks of use
- [ ] Cost tracking shows < $8/month usage
- [ ] Users can complete full application pipeline in < 5 min
- [ ] 100% uptime for core services
- [ ] Positive user feedback on UX

---

**Checklist Status:** Ready for implementation  
**Prepared by:** Architecture Review Team  
**Date:** April 24, 2026
