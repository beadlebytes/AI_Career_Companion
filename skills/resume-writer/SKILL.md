---
name: resume-writer
description: Create tailored resume from JD + master resume + skills-check output. No fabrication. Strategic ambiguity only where documented in Skills_Master.
---

# Skill: resume-writer

## Purpose
Transform the master resume into a targeted version using Obsidian standards.

## Pipeline Position
`skills-check` (Go) → `resume-writer` → `ats-eval` → `hr-review`

## Trigger
User confirms Go verdict, or explicitly requests resume creation.

## Inputs
- `JD.md`
- `Job_Analysis.md` (Properties: company, role, company_slug)
- `Career_Portfolio_Master/Master_Resume.md`
- `Career_Portfolio_Master/Skills_Master.md`
- `obsidian-master` skill

## Process

### Step 1-5: Strategic Tailoring
[Standard tailoring logic from master resume]

## Output File

**File:** `Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Resume.md`

**Structure:**
```markdown
---
type: tailored_resume
company: "{company}"
role: "{role}"
created_date: {YYYY-MM-DD}
tags:
  - resume
---

# [Full Name]
...
```

## File Creation & Update
- Create resume file.
- Update `Job_Analysis.md` Properties:
  - `resume_link: "[[Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Resume]]"`
  - `status: "🟢 Resume Ready"`

## Output to User
```
✅ Resume created: [[Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Resume]]

🎯 Tailored for: {company} — {role}
🟢 Status: Resume Ready
```

## Auto-Invocation: Resume-Writer → ATS-Eval Loop

After resume file is created and Job_Analysis.md updated:
1. **Auto-invoke `ats-eval`** immediately (no user confirmation needed)
2. Pass: resume file path, JD.md, Job_Analysis.md
3. ats-eval scores the resume
4. ats-eval returns feedback directly to resume-writer

**Resume-Writer waits for ats-eval to return and then:**
- **If score ≥ 85:** DONE. Mark `package_complete: true`. Return success message to user.
- **If score < 85:** Check cycle counter in Job_Analysis.md
  - **If cycle < 3:** Apply ATS suggestions (see Feedback Loop below)
  - **If cycle ≥ 3:** Stop. Report best score. Ask user: "Resume is {X}/100. Proceed or revise manually?"

## Feedback Loop: Resume-Writer ↔ ATS-Eval

**Loop Process (Max 3 Cycles):**

**Cycle 1:** Create tailored resume → ATS-eval scores

**If score ≥ 85:** ✅ DONE. Proceed to apply.

**If score < 85:** ATS returns:
```
Missing Critical Keywords:
1. [Keyword]: Add to [Section]. Suggested phrasing: "[sentence]"
2. [Keyword]: Add to [Section]. Suggested phrasing: "[sentence]"
```

**Resume-writer applies edits:**
- ✅ Use ATS-suggested phrasing where honest and accurate
- ✅ Inject keywords into bullets where they legitimately fit
- ✅ Reword bullets to include keywords without fabricating
- ❌ Do NOT invent experience to add keywords
- ❌ Do NOT claim skills not in master resume

**Cycle 2:** Edited resume → ATS-eval re-scores

**If score ≥ 85:** ✅ DONE. Proceed to apply.

**If score < 85 (2nd time):** ATS suggests more edits → Resume-writer applies

**Cycle 3:** Final edited resume → ATS-eval final score

**If score ≥ 85:** ✅ DONE. Proceed to apply.

**If score < 85 (3rd time):** 
```
❌ STOP — No good fit.

Resume has reached 85+ threshold after 3 optimization cycles.
This role requires skills/keywords not present in {YOUR_NAME}'s background.
Recommendation: Do not apply. This company/role may not be aligned with 
current skill set.
```

**Key Rule:** Max 3 loops. After that, accept the score and move on. Do NOT loop indefinitely.




