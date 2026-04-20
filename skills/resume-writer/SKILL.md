---
name: resume-writer
description: Create tailored resume from JD + master resume + skills-check output. No fabrication. Strategic ambiguity only where documented in Skills_Master.
---

# Skill: resume-writer

## Purpose
Transform the master resume into a targeted, ATS-optimized version for a specific JD. Zero fabrication.

## Pipeline Position
```
[Skills-Check: Go Verdict]
    ↓
resume-writer (create tailored resume)
    ↓
ats-eval (score 0-100, auto-loop if < 85, max 3 cycles)
    ↓
hr-review (three-persona hiring team evaluation)
    ↓
Ready for submission
```

## Trigger
User confirms Go verdict from skills-check, OR explicitly requests "Create resume for {company}".

## Inputs
- `JD.md` (specific role requirements)
- `Job_Analysis.md` (skills-check output: Green/Yellow/Red breakdown + ATS keywords)
- `Career_Portfolio_Master/Master_Resume.md` (source of truth)
- `Career_Portfolio_Master/Skills_Master.md` (for framing rules)

## Fabrication Rules (NON-NEGOTIABLE)

### ALLOWED
✅ Reorder bullets to match JD priority (lead with most relevant skills)
✅ Compress or expand bullet text for clarity
✅ Use "Logic Transfer" framing for Yellow stack as documented in Skills_Master.md
  - Example: "Terraform configuration as code" when master resume shows "PowerShell configuration as code"
✅ Emphasize relevant experience, downplay less relevant
✅ Use exact JD phrases/keywords in describing actual work performed
✅ Adjust role titles in header to match JD title exactly (standard practice)

### NOT ALLOWED
❌ Claim hands-on experience with Terraform if master resume only mentions "conceptual understanding"
❌ Claim production Python if master resume shows "PowerShell primary, Python via AI assistance"
❌ Claim Ansible automation if not mentioned anywhere in master resume
❌ Claim Kubernetes orchestration beyond "conceptual" unless explicitly in master
❌ Claim "Okta Workflows" expertise — use "Okta SME managing X at scale" instead
❌ Claim direct Ansible production experience
❌ Add certifications not in master resume
❌ Invent metrics or numbers not supported by master resume

### Ambiguity-Allowed Framings
These are strategically ambiguous but not false (from Skills_Master.md):
- "Conceptual logic" for Terraform, Ansible, Docker/K8s
- "Logic transfer" for Yellow stack skills
- "Familiar with" or "experienced in" for things done with AI assistance
- [Your University]: mention "[Your University]" without in-progress/completion status

## Process

### Step 1: Parse skills-check Output
From Job_Analysis.md Skills Check section:
- Extract Green matches (emphasize heavily)
- Extract Yellow flags (frame strategically)
- Extract ATS keywords (inject into resume bullets)

### Step 2: Select Relevant Experience
From master resume, identify:
- Top 3-4 roles most relevant to this JD
- 2-3 bullets per role that align with Green matches
- De-emphasize roles/bullets that don't align

### Step 3: Tailored Resume Structure
Follow the exact structure of master resume — do NOT invent new sections.

Typical structure:
- Header: {Name}, {Target Role Title}, {Contact}
- Core Expertise / Professional Summary (rewrite to match JD focus)
- Experience (select roles + reordered bullets)
- Education (as-is from master)
- Certifications (as-is from master)
- [Optional: Tools/Technologies section if master has one]

### Step 4: Keyword Injection
From ATS keyword list in skills-check, inject high-value keywords into:
- Professional summary (1-2 keywords)
- Bullet points (1-2 per bullet if natural)
- Core Expertise section (exact phrase matches from JD)

**Example:**
- JD keyword: "Zero-Touch Provisioning"
- Master resume says: "Automated user onboarding workflows"
- Tailored: "Designed zero-touch provisioning workflows for 1,000+ users, reducing manual labor by 90%"

### Step 5: Remove Red Stack Content
If master resume mentions any Red stack skills (advanced networking, SAP, etc.) and they're not in this JD, de-emphasize or remove to keep focus tight.

## Output File

**File:** `Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Resume.md`

**Structure:**
```markdown
---
company: {company}
role: {role}
tailored_for: {JD link or summary}
created_date: YYYY-MM-DD
tags:
  - resume
---

# [Full Name]
**Staff Infrastructure Operations Engineer / {Target Role Title}**

[Email] | [Phone] | [LinkedIn] | [Your City, State] (Remote) | [GitHub if applicable]

---

## Core Expertise

[Rewritten for this JD: 3-5 lines emphasizing Green matches + JD keywords]

---

## Professional Experience

### {Role} | {Company} | {Years}
- [Top bullet aligned to JD requirement #1]
- [Top bullet aligned to JD requirement #2]
- [Quantified achievement matching JD theme]

[Repeat for 3-4 most relevant roles from master]

---

## Education

[As-is from master]

---

## Certifications & Credentials

[As-is from master]

---

## Tools & Technologies

[As-is or slightly reordered to lead with JD-relevant tools]
```

## File Creation & Update
- Create resume file: `Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Resume.md`
- Update Job_Analysis.md frontmatter: `resume_link: "[[Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Resume]]"` and `status: "🟢"`

**Status Reference:** See `Career_Portfolio_Master/STATUS_LEGEND.md`
- `🟢` = Resume Ready (ready to apply)

## Quality Gate
Before finalizing:
- [ ] No words from Red stack unless critical to JD
- [ ] All claims traceable to master resume
- [ ] Green matches in top half of each role description
- [ ] ATS keywords present (at least 8-10 from the list)
- [ ] No "future tense" claims (e.g., "will learn", "planning to")
- [ ] No certification claims not in master resume

## Output to User
```
✅ Resume created: {YOUR_NAME}_{company_slug}_Resume.md

🎯 Tailored for: {company} — {role}

📊 ATS Keywords: [count] injected
🟢 Green Stack Emphasis: [bullet count in top positions]

🔄 Running ats-eval...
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




