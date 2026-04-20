---
name: ats-eval
description: Real-world ATS evaluation - 0-100 score based on keyword matching, parsing, and format. Tests how an actual ATS system would rate the resume.
---

# Skill: ats-eval (Real-World ATS Simulation)

## Purpose
Simulate how **actual ATS systems** score resumes. Real ATS = pattern matching, not intelligence.

## Real-World ATS Behavior
- **Keyword matching:** Literal string search, not semantic. "Kubernetes" in JD requires "Kubernetes" in resume (not "Conceptual understanding of Kubernetes")
- **No strategic scoring:** ATS doesn't care if bullets are strategically relevant. It only counts if exact keywords appear.
- **Format matters heavily:** Tables, special characters, PDFs with images = parsing failures
- **No credit for related concepts:** "Workato" in resume does NOT match "Okta Workflows" in JD

---

## Scoring Model (0-100)

### Component 1: Keyword Coverage (60 points)
**Real ATS approach: Literal string matching only**

**Step 1: Extract keywords from JD**
- Exact job titles (e.g., "SRE Release Manager", not "SRE" alone)
- Exact technology names (e.g., "Kubernetes", not "orchestration")
- Exact process names (e.g., "Zero-Touch Provisioning")
- Critical keywords: Any keyword mentioned 3+ times in JD or in role title

**Step 2: Mark keywords as Critical or Regular**
- **Critical:** Mentioned 3+ times, or in role title, or in job summary
- **Regular:** Mentioned 1-2 times

**Step 3: Score**
- Critical keyword present: +2 points each
- Critical keyword MISSING: -3 points penalty (real ATS penalizes heavily)
- Regular keyword present: +1 point each
- Regular keyword missing: 0 points (no penalty)

**Formula:**
```
Base = (Regular Matches × 1) + (Critical Matches × 2) - (Critical Misses × 3)
Coverage Score = min(60, Base)  // Cap at 60, never go negative
```

**If score < 30:** Return -2 overall (resume unlikely to pass ATS screening)

---

### Component 2: Format & Parsing (20 points)

**Real ATS parse ability:**
- ✅ Clean Markdown/Plain text: +5
- ✅ PDF (text-based, no images): +5
- ✅ Standard sections (Education, Experience, Skills): +5
- ✅ No tables, no special characters (™, ®, emojis): +5

**Deductions:**
- ❌ Tables detected: -3 pts
- ❌ Special characters/emojis: -2 pts per occurrence
- ❌ Images/images embedded: -5 pts
- ❌ Multiple columns: -3 pts

**Real-world note:** If parsing fails badly, ATS may reject before even scoring keywords.

---

### Component 3: Title Alignment (10 points)

**Does resume header match JD title?**
- Exact match (100%): 10 points
- Same role level + domain (e.g., "SRE Release Manager" vs "Site Reliability Engineer"): 7 points
- Related role (e.g., "Infrastructure Engineer" for SRE role): 4 points
- No match: 0 points

---

### Component 4: Structure & Parsing (10 points)

**Can ATS parse the basic information?**
- Professional summary/objective present: +2
- Contact info clearly identified (email, phone): +2
- Education section: +2
- Employment dates in standard format (MM/YYYY or YYYY): +2
- Skills section: +2

---

## Output: ATS_Report.md

```yaml
---
company: {company}
ats_score: {0-100}
eval_date: YYYY-MM-DD
pass: {true/false}
critical_missing: [list keywords]
tags:
  - ats_report
---

# ATS Evaluation: {role} at {company}

## 🎯 Score: {score}/100

### Parsing Result
[✅ PASS or ⚠️ PARSE ISSUES]

### Scoring Breakdown

| Category | Score | Max |
|---|---|---|
| Keyword Coverage | X | 60 |
| Format & Parsing | X | 20 |
| Title Alignment | X | 10 |
| Structure | X | 10 |
| **TOTAL** | **X** | **100** |

### Keyword Analysis

**Critical Keywords (Must Have):**
- [Keyword]: ✅ Present / ❌ MISSING (-3)
- [Keyword]: ✅ Present / ❌ MISSING (-3)

**Regular Keywords:**
- [Keyword]: ✅ Present (+1)
- [Keyword]: ❌ Missing (0)

### Pass/Fail

**Score ≥ 85:** ✅ PASS — Likely to pass ATS screening
**Score 70-84:** ⚠️ RISK — May pass ATS, but keywords are sparse
**Score < 70:** ❌ FAIL — High probability of ATS rejection

### If Failing: Priority Edits

1. **Add Critical Keyword [X]** (Missing, mentioned 3x in JD)
   - Suggested: [sentence to add]
   - Impact: +2 points

2. [... continue for each missing critical keyword ...]

---

## Important Notes

- **This is how ATS actually works:** Keyword matching + parsing, not strategy
- **Real ATS has no concept of:** Strategic relevance, bullet quality, quantification
- **Common ATS failures:**
  - Wrong file format (PDF with images)
  - Missing keywords entirely
  - Misspelled keywords (e.g., "Microsft" instead of "Microsoft")
  - Tables or special characters

```

---

## Feedback Loop: ATS-Eval ↔ Resume-Writer

**If score ≥ 85:**
```
✅ ATS PASS — Resume will likely pass ATS screening.
Ready to apply.
```

**If score < 85:**
```
⚠️ ATS FEEDBACK — Resume needs optimization.

MISSING CRITICAL KEYWORDS (must add):
1. [Keyword]: 
   - Where: [Section name]
   - Suggested phrasing: "[Rewrite this bullet to include the keyword]"
   - Current text: "[What the resume currently says]"
   - Updated: "[Suggested improvement with keyword naturally included]"
   - Impact: +2 points (replaces -3 penalty)

2. [Keyword]:
   - Where: [Section name]
   - Suggested phrasing: "[...]"
   - Impact: +2 points

WEAK KEYWORDS (could strengthen):
- [Keyword]: Currently in [tech stack/weak context]. 
  Suggest: Add to a bullet with concrete example.
  Impact: +1 point

Cycle: {1 of 3} — Return edits to resume-writer for application.
```

**Resume-writer receives this and:**
- ✅ Uses exact phrasing suggestions where honest
- ✅ Injects keywords into bullets where they legitimately apply
- ✅ Keeps all claims traceable to master resume
- ✅ Resubmits for re-scoring

**Max 3 cycles:** If score still < 85 after cycle 3, both skills declare "No good fit" and stop.

---

## Pipeline Integration: Next Step (HR-Review)

**When score ≥ 85 AND cycle < 3:**

Auto-invoke `hr-review` skill to evaluate the ATS-optimized resume from hiring team perspective (3-persona panel: HR Recruiter, Hiring Manager, VP/HRBP).

**Why after ATS, not before?**
- Recruiter won't read a weak ATS resume
- Hiring manager wants to see optimization effort
- By this point, resume is polished enough to evaluate narrative quality

**Pipeline Sequence:**
```
resume-writer → ats-eval (loop to 85+) → [AUTO-INVOKE] hr-review → ready for submission
```

If HR-review surfaces issues, route back to resume-writer with targeted edits (do NOT restart ATS loop).

---

## Key Differences from Old Scoring

**Old scoring** (generous):
- Semantic matching ("Workato" ≈ "Okta Workflows")
- Scored "bullet relevance" (ATS doesn't do this)
- No penalty for missing keywords
- Formula: (Matches / Total) × 40

**New scoring** (real-world):
- Literal matching only ("Okta Workflows" requires exact phrase)
- No subjective scoring
- Heavy penalty for missing CRITICAL keywords (-3 points each)
- Formula: (Regular + Critical × 2) - (Critical Missing × 3) = max 60
