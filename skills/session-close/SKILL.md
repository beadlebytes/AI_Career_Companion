---
name: session-close
description: Standardized session closing routine. Logs final state, updates Unified_Handoff.md, updates Sync_Log, no manual writing needed.
---

# Skill: session-close

## Purpose

Provide a clean, repeatable way to close out a Claude or Gemini session without manual context-writing. Automatically:
- Summarize session work
- Update Unified_Handoff.md with final state and pipeline table
- Append to Sync_Log
- Leave handoff for next model/session
- (Lock protocol disabled as of April 2026 — no lock cleanup needed)

## Trigger

User types: `/session-close` at end of work, OR Claude/Gemini auto-triggers before session exit.

## Inputs

- Session context (what was accomplished)
- Job_Tracker.md (current application state)
- _AI_Hub/Sync_Log.md (to reference recent work)

## Process

### Step 1: Summarize Session Work

Collect metrics:
- **JDs Processed**: Count of new intakes
- **Verdicts**: Count of Go/No-Go
- **Resumes Created**: Count 
- **ATS Optimizations**: Count and final scores
- **Follow-ups**: Any applied today? Any due tomorrow?
- **Outcomes**: Any new phone screens, rejections, offers?

### Step 2: Update Unified_Handoff.md

Append new session block:

```markdown
## 🔄 Session Summary: {Date} — {Time}

**Model:** Claude (or Gemini)  
**Duration:** {X minutes}

### Accomplishments
- {Accomplishment 1}
- {Accomplishment 2}
- {Accomplishment 3}

### Metrics
- JDs Processed: {N}
- Applications: {N} new, {N} applied, {N} outcomes
- ATS Optimizations: {N} (avg score {X}/100)
- Follow-Ups Due: {N} (dates: {list})

### Current Pipeline Status
| Company | Status | Tier | ATS | Action |
|---------|--------|------|-----|--------|
| {Example} | 👤 Phone | 1 | 87 | Follow up 2026-04-19 |

### Blockers / Notes
{If any: what's blocking progress or needs user attention}

### Next Actions
- {Action 1} — due {date}
- {Action 2} — due {date}

---
```

### Step 3: Append to Sync_Log

```
[YYYY-MM-DD HH:MM] {YourModel} → Session close: {N} JDs processed, {N} resumes created. Follow-ups due: {date-list}. Status: ✅
```

### Step 4: List Follow-Ups Due

Display a simple list for the user:

```
📋 FOLLOW-UPS DUE SOON:
- 2026-04-19: SS&C (Marc Maxis) — Last: Phone screen on 4/9
- 2026-04-21: Prime (Pipeline Lead TBD) — Last: Applied on 4/14
- 2026-04-22: Pinterest (Unknown Recruiter) — Last: Applied on 4/13
```

### Step 5: Cleanup

**Lock protocol disabled as of April 2026.** No cleanup needed. (Lock protocol archive available in `_AI_Hub/LOCK_PROTOCOL_ARCHIVE.md` if re-enabling in future.)

## Output to User

```
✅ Session closed successfully

📊 Session Summary:
- JDs: {N} processed
- Verdicts: {N} Go, {N} No-Go
- Resumes: {N} created
- ATS Avg: {X}/100
- Follow-ups: {N} due within 7 days

📝 Updated files:
- _AI_Hub/Unified_Handoff.md (new session block)
- _AI_Hub/Sync_Log.md (session close entry)

📋 Follow-Ups Due Soon:
- [List above]

🔄 Handoff ready for next session (Claude or Gemini).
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
