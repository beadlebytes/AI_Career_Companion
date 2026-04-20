---
name: ats-eval
description: Score tailored resume 0-100 against JD. Return ATS optimization feedback. Loop with resume-writer if < 85 (max 3 cycles).
---

# ⚠️ LEGACY: See SKILL_RealWorld.md

**THIS FILE IS DEPRECATED.** Use `SKILL_RealWorld.md` instead, which implements the real-world strict keyword matching methodology (as of 2026-04-14). This file remains for reference only.

---

# Skill: ats-eval (LEGACY)

## Purpose
Evaluate the tailored resume for ATS readability and keyword coverage. Provide actionable feedback to optimize before human review.

## Trigger
Auto-runs after `resume-writer` completes each draft.

## Inputs
- [[{YOUR_NAME}_{company_slug}_Resume]] (tailored resume)
- [[JD]] (keywords, requirements)
- [[Job_Analysis]] Skills Check section (ATS keyword list from skills-check)

## Scoring Model (0-100)

### Component 1: Keyword Coverage (40 points)
**Extract all significant keywords/phrases from JD:**
- Job titles (e.g., "Staff Collaboration Systems Engineer", "Systems Architect")
- Technologies (e.g., "Google Workspace", "GAM", "PowerShell", "Active Directory")
- Processes (e.g., "Zero-Touch Provisioning", "Lifecycle Management", "DLP")
- Metrics format (e.g., "1,000+", "90% reduction", "enterprise-scale")

**Score:** (Keywords matched / Total keywords in JD) × 40

**Example:**
- JD has 25 unique significant keywords
- Resume matches 20 of them
- Score: (20/25) × 40 = 32 points

### Component 2: Title Alignment (10 points)
- Does resume headline exactly match or closely echo JD title? 10 pts
- Close match (same domain, slightly different wording)? 7 pts
- Distant match? 4 pts
- No title at all? 0 pts

**Example:**
- JD: "Staff Collaboration Systems Engineer, Google Workspace"
- Resume: "Staff Collaboration Systems Engineer / Google Workspace Architect"
- Score: 10 pts (exact domain + role level)

### Component 3: Quantified Achievements (20 points)
**Count bullet points with quantifiable results:**
- Numbers: "1,000+", "90%", "4,000 users"
- Time-based: "6-month migration", "30-day sprint"
- Scale: "enterprise-wide", "global rollout"

**Score:**
- 5+ quantified bullets? 20 pts
- 3-4 quantified bullets? 15 pts
- 1-2 quantified bullets? 10 pts
- 0 quantified bullets? 0 pts

### Component 4: Bullet Relevance (20 points)
**Check top 3 bullets under each role:**
- All 3 directly address JD requirements? 20 pts
- 2 of 3 address JD requirements? 15 pts
- 1 of 3 address JD requirements? 10 pts
- 0 address JD requirements? 0 pts

### Component 5: Format & Parsing (10 points)
- ✅ No tables in top section (ATS parsers fail on tables): +5
- ✅ No special characters (emoji, ™, ®, symbols): +5
- ✅ Standard section names (Education, Experience): +0 (assumed)
- ✅ Bullet point format (dash or asterisk): +0 (assumed)

Deductions:
- ❌ Table detected: -3 pts
- ❌ Special characters: -2 pts per occurrence
- ❌ Non-standard formatting: -5 pts

## Output: ATS_Report.md

**File:** `Applications/{company_slug}/ATS_Report.md`

```yaml
---
type: ats_report
company: {company}
ats_score: 87
eval_date: YYYY-MM-DD
pass: true
feedback_cycle: 1
tags:
  - ats_report
---
```
# ATS Evaluation: {role} at {company}

## 🎯 Score: 87/100 — PASS (target: 85+)

[If < 85:]
## 🎯 Score: 78/100 — REVISION REQUIRED (target: 85+)

---

## Scoring Breakdown

| Category | Score | Max | Notes |
|---|---|---|---|
| Keyword Coverage | 32 | 40 | 20 of 25 keywords matched |
| Title Alignment | 10 | 10 | Exact match to JD title |
| Quantified Achievements | 18 | 20 | 4 quantified bullets |
| Bullet Relevance | 17 | 20 | Top bullets aligned to JD #1-3 |
| Format & Parsing | 10 | 10 | Clean formatting, no tables |
| **TOTAL** | **87** | **100** | |

---

## Keyword Analysis

### Present (20 matched)
✅ Google Workspace (4 mentions)
✅ Zero-Touch Provisioning (1 mention)
✅ PowerShell (3 mentions)
✅ Active Directory (2 mentions)
[... list all 20 matched keywords ...]

### Missing (5 not found)
❌ "Workspace Migration"
❌ "Chat/Spaces Integration"
❌ "Domain Consolidation"
[... list all missing keywords ...]

---

[If Pass (≥85):]

## ✅ Result: PASS

Resume is optimized for ATS parsing. Ready for human review.

**Proceed to:** User review → Cover letter (optional) → Package complete

---

[If Revision Needed (<85):]

## 🔧 Priority Edits (in order of impact)

1. **Add "Workspace Migration" to experience** (Missing keyword, appears 4x in JD)
   - Suggested bullet: "Led Google Workspace migrations for 3 acquired companies (500+ users total), ensuring zero downtime and data integrity"
   - Location: {Role section}
   - Impact: +4 points (keyword coverage)

2. **Emphasize "Chat/Spaces" in collaboration section** (Missing keyword, mentioned in JD)
   - Suggested edit: Replace "Designed chat infrastructure" with "Designed Google Chat/Spaces rollout strategy, driving adoption across 2,000+ users"
   - Location: {Role section}
   - Impact: +3 points (keyword coverage + quantification)

3. **Replace "Directory Services" with "Domain Consolidation"** (JD uses exact phrase)
   - Current: "Managed directory services across 4 domains"
   - Suggested: "Completed domain consolidation project (4→2 domains), reducing admin overhead by 40%"
   - Impact: +3 points (keyword coverage)

[Continue for 5-7 edits total, ordered by impact]

---

## Feedback to resume-writer

Return these edits. Do NOT rewrite from scratch. Apply specific bullet changes only.

Once edits are applied, I will re-run ats-eval automatically.

**Cycle:** 1 of 3 max. If score remains < 85 after edit, I will surface the best achievable score and stop.

---

[Always at bottom:]

## How to Use This Report

✅ If score ≥ 85: Your resume is ATS-optimized. Move to human review.

⚠️ If score < 85: I've suggested 5-7 priority edits above. Return these to resume-writer, and I'll re-score.

🔄 Feedback Loop: We can iterate up to 3 times. If you hit 85+, we stop. If 3 cycles pass and score is still < 85, I'll report the best achievable score and you decide whether to proceed or revise manually.

---

Generated by: ats-eval skill
```

## File Creation & Update
- Create [[ATS_Report]]
- Update [[Job_Analysis]] frontmatter: `ats_score: {score}`, `package_complete: true` (if ≥85)

## Autonomous Feedback Loop (Cycle Counter)

### Cycle Tracking
- **[[Job_Analysis]] field:** `ats_loop_cycle: {1, 2, or 3}`
- Initialize to 0 on first resume-writer creation
- Increment by 1 each cycle (resume-writer edits → ats-eval scores → resume-writer edits again)

### If score ≥ 85:
```
✅ ATS Score: {score}/100 — PASS

Resume is optimized for ATS parsing. 
Cycle: {X} of 3 max. Status: 🟢 Package Complete.
Next: User review → Optional cover letter
```

- Update [[Job_Analysis]]: `package_complete: true`, `status: "🟢"`
- Return to resume-writer, which returns to user

### If score < 85 AND cycle < 3:
```
⚠️ ATS Score: {score}/100 — Revision Needed (Cycle {X}/3)

I've identified {N} priority edits to improve keyword coverage.
Returning to resume-writer for optimization...
```

**Auto-invoke resume-writer** with edit list:
```json
{
  "edit_priority": [
    {"keyword": "Zero-Touch Provisioning", "location": "Experience", "suggested": "Led zero-touch provisioning..."},
    {"keyword": "Domain Migration", "location": "Experience", "suggested": "Completed domain consolidation..."}
  ],
  "cycle": 2,
  "max_cycles": 3
}
```

Resume-writer applies edits → Increments cycle → Auto-invokes ats-eval again

### If score < 85 AND cycle ≥ 3:
```
⏹️ ATS Loop Stopped: Max Cycles Reached (3/3)

Best Score Achieved: {score}/100 (Target: 85+)

This role requires skills/keywords not present in {YOUR_NAME}'s background:
- Missing critical keywords: [list top 3]
- Recommendation: Consider not applying, or revise manually for strategic reasons

User Decision: Proceed with {score}/100 resume, or revise manually?
```

**Stop auto-loop.** Display result and ask user to decide.
- Update [[Job_Analysis]]: `ats_loop_cycle: 3`, `ats_final_score: {score}`

## Important Notes

- This skill is honest about ATS limitations. ATS is pattern-matching, not intelligence. A resume can be ATS-perfect but still weak for human review. This score optimizes for parsing, not strategy.
- Keyword matching is literal (e.g., "Google Workspace" must appear, not "GWorkspace")
- This skill uses web search or web fetch to understand if there are any known ATS parser bugs for the JD source (LinkedIn, Indeed, etc.)



