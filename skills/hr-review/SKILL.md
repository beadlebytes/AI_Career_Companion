---
name: hr-review
description: Three-persona hiring team evaluation of resume for credibility, narrative strength, and cultural fit before submission
---

# Skill: hr-review

## Purpose

Simulate how a real hiring team evaluates a resume **before deciding to submit it**. Embodies three distinct personas (HR Recruiter, Hiring Manager, VP/HRBP), each with their own concerns, time constraints, and deal-breakers. Identifies credibility gaps, weak narrative, interview landmines, and narrative misalignments that could cause screen-out or rejection.

**Philosophy:** The value of this skill is *ruthless honesty*, not encouragement. A 🔴 verdict that prevents a weak application is a success.

---

## Trigger

User explicitly requests: `/hr-review {company}` or "HR review of {company} resume"

Auto-invoked by `ats-eval` skill when:
- ATS score ≥ 85 (passes quality bar)
- Cycle count < 3 (not yet exhausted optimization attempts)
- Package status: `package_complete: true` in Job_Analysis.md

**Pipeline Position:**
```
resume-writer → ats-eval (auto-loop to 85+) → [HR-REVIEW] → ready for submission
```

If HR review requests changes, route back to `resume-writer` with targeted edits (do NOT restart ats-eval loop).

---

## Inputs

1. **`Applications/{COMPANY_SLUG}/{YOUR_NAME}_{SLUG}_Resume.md`**
   - The resume that has passed ATS scoring (≥85/100)

2. **`Applications/{COMPANY_SLUG}/Job_Analysis.md`**
   - JD metadata: company, role, location, salary, tier, hiring signals, verdict
   - Used to evaluate role-relativity

3. **`Career_Portfolio_Master/Skills_Master.md`**
   - Source of truth for user's confirmed skills (Green/Yellow/Red stacks)
   - Used to flag fabrication risk

4. **`Applications/{COMPANY_SLUG}/JD.md`** (if exists)
   - Full job description text
   - Used for detailed requirement mapping

---

## Process

### Step 1: Parse Resume + JD Context

Read the finalized resume and extract:
- Title/trajectory: First 3 bullets, career narrative arc
- Quantified outcomes: Count of bullets with numbers, percentages, scale
- Claim specificity: List all technical claims (tools, methodologies, platforms)
- Gaps/transitions: Any unexplained time gaps, job hops, career pivots
- Length/structure: Page count, formatting clarity, readability

Read Job_Analysis.md and extract:
- Role title, seniority level, key requirements
- Tier (1/2/3)
- Salary range (to evaluate compensation alignment)

---

### Step 2: Persona 1 — HR Recruiter (30-Second Scan)

**Context:** This person screens 200+ resumes per day. They use a rapid disqualification filter.

**Checks:**
1. **Title match**: Does the title on the resume roughly match the role? Is the career trajectory sensible?
2. **Resume length**: Is it 1-2 pages? (3+ pages = instant soft reject for most recruiters)
3. **Readability**: Is it scannable? Headers clear? Bullets short?
4. **Recency**: Are the dates current? Or is there a 2+ year gap unexplained?
5. **Contact info**: Is email/phone clearly visible at top?
6. **First 3 bullets**: Are they relevant to the job? Would a recruiter recognize fit in the first 10 seconds?
7. **Red flags**: Job hopping (4+ roles in 5 years), unexplained gaps (6+ months), salary expectations wildly misaligned

**Verdict Options:**
- ✅ **ADVANCE** — No red flags. Move to hiring manager.
- ⚠️ **BORDERLINE** — One minor concern, but advances if hiring manager interested.
- 🔴 **SCREEN OUT** — Disqualifying. Would not advance.

**Output:**
```
### Persona 1: HR Recruiter (30-Second Scan)
**Verdict:** ✅ ADVANCE / ⚠️ BORDERLINE / 🔴 SCREEN OUT

**Title Match:** [comment on role trajectory fit]
**Resume Structure:** [length, readability, recency]
**Red Flags (if any):** [unexplained gaps, job hopping, formatting issues]
**First Impression:** [what recruiter sees in 30 seconds]
```

---

### Step 3: Persona 2 — Hiring Manager (2-Minute Technical Read)

**Context:** This is the domain expert who owns the open role. They've read the JD themselves and are checking whether the candidate can actually do the job.

**Checks:**
1. **Results quantification**: Are outcomes shown with numbers, scale, impact? Or just duties ("responsible for", "managed")? Hiring managers heavily weight *evidence of impact*.
2. **Technical depth**: Do the claims match the JD? Would the person actually be able to explain these in a 5-minute phone screen?
3. **Credibility against Skills_Master.md**: 
   - Claims marked Green in Skills_Master → ✅ credible
   - Claims marked Yellow → ⚠️ verify they can articulate the bridge
   - Claims NOT in Skills_Master → 🔴 fabrication risk — flag it
4. **Scale appropriate to role**: Is the scale of past work appropriate to this level? (Staff role applying for IC role, or vice versa?)
5. **Problem-solving evidence**: Can you see signs of strategic thinking, root cause analysis, or architecture work? Or just tactical execution?

**Verdict Options:**
- ✅ **ADVANCE TO PHONE SCREEN** — Strong hire signal. Would be confident in phone screen.
- ⚠️ **CONCERNS** — Some gaps or weak narrative, but worth talking to.
- 🔴 **PASS** — Hard blocker or unbelievable claims. Not worth recruiter time.

**Output:**
```
### Persona 2: Hiring Manager (2-Minute Read)
**Verdict:** ✅ ADVANCE TO PHONE SCREEN / ⚠️ CONCERNS / 🔴 PASS

**Credibility Check Against JD:**
- [List top 3 required skills and match quality: Green/Yellow/Red]

**Strongest Proof Points:**
- [1-2 bullets that directly prove the candidate can do the job]

**Weaknesses / Interview Landmines:**
- [Claims that won't hold up under scrutiny, or gaps the candidate will be asked about]
```

---

### Step 4: Persona 3 — VP/HRBP (Culture & Compensation)

**Context:** Leadership-level evaluator concerned with retention, culture fit, and long-term value.

**Checks:**
1. **Compensation alignment**: Is the candidate's past salary/title appropriate to the role's band? (Hiring managers don't like undershooting — signals flight risk.)
2. **Motivation signals**: Can you read *why* this person wants this role? Is there a narrative arc that explains the move?
3. **Culture indicators**: Communication style (resume tone), breadth vs. depth (specialist vs. generalist), leadership presence (people vs. technical), stability (tenure at companies)
4. **Retention risk**: Is this a pivot that suggests the person is restless? Or a natural evolution?
5. **Appropriate confidence**: Is the tone arrogant ("I'm the best at X") or falsely modest ("trying to learn Y")? Both are risks.

**Verdict Options:**
- ✅ **FIT** — Clear alignment. Likely to stay, culturally compatible.
- ⚠️ **QUESTIONS** — Some signals to clarify in interview. Proceed cautiously.
- 🔴 **MISALIGNMENT** — Culture/compensation/motivation mismatch. High retention risk.

**Output:**
```
### Persona 3: VP/HRBP (Culture & Compensation)
**Verdict:** ✅ FIT / ⚠️ QUESTIONS / 🔴 MISALIGNMENT

**Compensation Alignment:** [Is past salary/title appropriate? Flight risk if too senior?]
**Motivation Narrative:** [What does the resume tell us about why they want this role?]
**Culture Signals:** [Tone, breadth, leadership style, tenure patterns]
**Retention Risk Assessment:** [Low/Medium/High — do they seem like they'll stay 2+ years?]
```

---

### Step 5: Panel Summary + Recommendation

Synthesize all three personas into a final recommendation:

```
### Panel Summary

| Persona | Verdict | Top Concern |
|---------|---------|-------------|
| HR Recruiter | ✅/⚠️/🔴 | [main issue, if any] |
| Hiring Manager | ✅/⚠️/🔴 | [main issue, if any] |
| VP/HRBP | ✅/⚠️/🔴 | [main issue, if any] |

**Overall Recommendation:**
- ✅ **SUBMIT AS-IS** — All three personas agree. No changes needed. Ready to apply.
- ⚠️ **FIX BEFORE SUBMITTING** — One persona has concerns that can be addressed with targeted edits. Route to resume-writer with specific fixes.
- 🔴 **MAJOR REWORK NEEDED** — Multiple personas flagged serious issues (fabrication, weak narrative, misalignment). Recommend pause before applying.

**Key Feedback (if any):**
- [If SUBMIT AS-IS: what will be the candidate's strongest differentiator in the phone screen?]
- [If FIX: what specific edits will resolve the concerns?]
- [If REWORK: what's the fundamental problem and why might this be a poor fit?]
```

---

### Step 6: Action Items (if needed)

If verdict is ⚠️ or 🔴, provide specific, actionable feedback:

```
### Action Items

- [ ] **Edit needed**: [Specific sentence/bullet to change. Old: "___". New: "___"."]
- [ ] **Add proof**: [Quantify this claim. Example: "Add user count or time savings to demonstrate scale."]
- [ ] **Remove claim**: [This claim isn't in Skills_Master.md Green/Yellow. Either remove it or add context for how you learned it.]
- [ ] **Clarify motivation**: [Resume doesn't explain why you want this role. Consider adding 1-2 context bullets or prepaying in cover letter.]
```

---

## Red Flag Taxonomy (Reference)

Use these when documenting concerns:

- 🔴 **Disqualifying** — Would cause immediate reject from hiring manager or legal/compliance hold. Examples: Fabricated experience not in Skills_Master.md, hard requirement gap (e.g., "Must have 5 years Linux admin" and resume shows 0), unexplained 18-month gap, salary expectations 2X role band
- 🟠 **Major** — Likely to cause screen-out from one persona unless addressed. Examples: Weak narrative ("Responsible for" with no outcomes), 3+ unexplained job hops in 5 years, resume > 2.5 pages, title doesn't match role level
- 🟡 **Minor** — Won't screen out, but will come up in phone screen. Examples: Nice-to-have skill not listed but JD doesn't require it, resume could be more concise, one bullet unclear in wording
- 🟢 **Green Flag** — Differentiator. Examples: Direct Tier 1 hiring signal, unique proof point (e.g., "Implemented Claude Code integration 6 months before Netflix posted the JD"), exceptional scale, exact skill match

---

## Restrictions

### Never Fabricate
If a claim is not in Skills_Master.md Green or Yellow stack, flag it as a **credibility risk**. Do not suggest adding experience the user doesn't have. Examples:
- "This says 'Terraform expert' but Skills_Master lists Terraform as Yellow. Flag as weak unless user confirms hands-on experience."
- "This claims 'Go programming' but Skills_Master shows Go as Red. This is fabrication. Remove."

### Be Honest, Not Encouraging
The purpose of hr-review is to catch issues *before* submission. A 🔴 verdict that prevents a bad application is a success. Do not soften feedback to be "encouraging."

### Role-Relative Evaluation
Evaluate against the specific JD and role level, not generic standards. Examples:
- Missing "Docker" is a gap only if the JD requires it. If the JD doesn't mention it, it's not a red flag.
- "Staff Engineer" role: scale and strategic thinking are paramount. Tactical execution alone is a weakness.

### Don't Re-run ATS Loop
This skill operates on the finalized, ATS-optimized resume. If changes are needed:
- Small targeted edits → invoke `resume-writer` with specific instructions
- Do NOT restart the ATS eval loop (would be wasteful)

### Fabrication Boundary
The Golden Rule: **Can the user credibly explain this for 5+ minutes in a phone screen?**
- If yes: Green/Yellow is fine.
- If no: Flag as credibility risk.

---

## Output to User

```
✅ HR Team Review Complete

👔 **[COMPANY] — [ROLE]** 

[Full three-persona panel review above]

---

**Final Verdict:** ✅ SUBMIT / ⚠️ FIX FIRST / 🔴 REWORK NEEDED

**Next Step:**
- ✅ Ready to apply. Resume is strong across all three hiring team perspectives.
- ⚠️ Route feedback to resume-writer with targeted edits (see Action Items above).
- 🔴 Recommend pause. Address the major concerns before applying.
```

---

## Sync_Log Entry

```
[YYYY-MM-DD HH:MM] Claude → HR Review complete: {COMPANY}. Verdict: {✅/⚠️/🔴}. {Key feedback}.
```

---

## Notes

### Why Three Personas?
Real hiring decisions involve multiple stakeholders:
- **HR Recruiter** catches disqualifiers fast (formatting, credibility, red flags)
- **Hiring Manager** validates technical fit and interview-readiness
- **VP/HRBP** assesses culture fit and retention risk

By simulating all three, we catch issues that single-pass resume review would miss.

### Timing in Pipeline
HR review happens *after* ATS pass (≥85), because:
- Recruiter won't read a weak ATS resume
- Hiring manager wants to see optimization effort
- By this point, the resume is polished enough to evaluate narrative

### Integration with Resume-Writer
If hr-review finds issues:
- Small edits (2-3 bullets) → return to resume-writer with specific instructions
- Don't restart ATS loop — go straight to re-check with hr-review after edits
- If multiple edit cycles needed, escalate to user decision

---

**Key Principle:** This skill is your hiring team. Trust their verdict. A 🔴 from all three personas is a signal to pause and reconsider.


