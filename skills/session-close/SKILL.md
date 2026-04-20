---
name: session-close
description: Standardized session closing routine. Logs final state, updates Unified_Handoff.md, updates Sync_Log, no manual writing needed.
---

# Skill: session-close

## Purpose

Standardized session closing routine using Obsidian standards. Automatically:
- Summarize session work
- Update `_AI_Hub/SESSION_TRACKER.md` (history)
- Update metadata in individual `Applications/{slug}/Job_Analysis.md` files
- Update the manual table in `_AI_Hub/Job_Tracker.md`
- Provide an Obsidian-ready summary for the user

## Trigger

User types: `/session-close` at end of work.

## Inputs

- Session context
- `_AI_Hub/Job_Tracker.md`
- `_AI_Hub/SESSION_TRACKER.md`
- `obsidian-master` skill (for syntax)

## Process

### Step 1: Summarize Session Work
Collect metrics and updates.

### Step 2: Update SESSION_TRACKER.md
Append new session block with wikilinks to any new companies processed.

```markdown
## 🔄 Session Summary: [[{YYYY-MM-DD}]] — {Time}

### Accomplishments
- Processed JD for [[Applications/{slug}/Job_Analysis|{Company}]]
- ...

### Pipeline Overview
| Company | Status | Tier | ATS | Action |
|---------|--------|------|-----|--------|
| [[{slug}]] | 👤 Phone | 1 | 87 | Follow up 2026-04-19 |
```

### Step 3: Update Job_Tracker.md
Update the manual table at the bottom of `_AI_Hub/Job_Tracker.md`. Note: The top of the file uses Dataview and updates automatically when individual file properties change.

### Step 4: List Follow-Ups Due
Display using Obsidian Task syntax.

## Output to User
```
✅ Session closed successfully (Obsidian sync complete)

📊 Session Summary:
- Companies: [[{slug}]]
- Resumes: {N} created

📝 Updated files:
- _AI_Hub/SESSION_TRACKER.md
- _AI_Hub/Job_Tracker.md
```

## Example Session Block (Completed)

```markdown
## 🔄 Session Summary: 2026-04-18 14:23 — 15:47

**Model:** Claude  
**Duration:** 84 minutes

### Accomplishments
- Created IMPROVEMENT_AUDIT.md (13 improvement recommendations)
- Removed lock protocol (archived to LOCK_PROTOCOL_ARCHIVE.md)
- Updated all skills to use manual coordination instead of locks
- Added portal tracking fields to Job_Analysis.md template
- Clarified skills-check → company-research sequence (only if Go)

### Metrics
- JDs Processed: 0 (audit work)
- Applications: 5 active
- ATS Optimizations: 0
- Follow-Ups Due: 2 (LVT, ASM on 4/15; SS&C on 4/16)

### Current Pipeline Status
| Company | Status | Tier | ATS | Action |
|---------|--------|------|-----|--------|
| SS&C | 👤 Phone Screen | 1 | 87 | Follow up 4/16 |
| LVT | 🔵 Applied | 1 | 84 | Follow up 4/15 |
| ASM | 🔵 Applied | 1 | 83 | Follow up 4/15 |
| Prime | 🔵 Applied | 1 | 79 | Low expectation |
| Pinterest | 🔵 Applied | 1 | 72 | Low expectation |

### Blockers / Notes
- None. Pipeline is clean.

### Next Actions
- 2026-04-15: Check LVT + ASM for recruiter response
- 2026-04-16: Send follow-up to SS&C (Marc Maxis)
- 2026-04-21+: Prepare to apply to next batch of roles (have ~5 in pipeline)

---
```

## When to Close Session

- At natural end of work (before logging off)
- After major workflow change (new Improvement implemented)
- Before passing to Gemini (handoff clarity)
- Weekly cadence (even if still working)

## Lock Protocol Note (Archived)

Session close used to verify and release locks. Lock protocol is now archived. If re-enabled, add lock-checking step back here.

---

**Key Principle:** This skill saves you from writing context manually. Just type `/session-close`, and I handle the documentation.
