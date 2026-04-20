---
name: onboarding
description: Initial setup interview to configure personal variables (salary, roles, persona). Updates USER_CONFIG.md.
---

# Skill: onboarding

## Purpose
Collect user-specific variables to make the template functional for their unique career goals.

## Trigger
- First run (detected by `setup_complete: false` in `_AI_Hub/USER_CONFIG.md`).
- Manual request: `/onboarding`.

## Process

### Step 1: Check Configuration Status
Read `_AI_Hub/USER_CONFIG.md`. 
- If `setup_complete: true` AND trigger is automatic: STOP.
- If `setup_complete: false` OR manual trigger: PROCEED.

### Step 2: The Interview
Ask the user for the following:
1. **Name**: How should I address you in documents?
2. **Target Roles**: What are the top 3-5 job titles you are targeting?
3. **Salary Floor**: What is the absolute minimum salary you will accept? (Replaces hardcoded $110k).
4. **Salary Aspiration**: What is your target/ideal salary?
5. **Location**: Remote, Hybrid, or Onsite? Any specific cities?
6. **Persona**: In one sentence, what is your "Value Proposition"? (e.g., "The Upstream Architect").
7. **Experience**: Total years of relevant experience.
8. **Tutorial Mode**: Would you like me to guide you through your first few applications with step-by-step explanations? (Yes/No).

### Step 2.5: Resume Import (Optional)

After Q8, ask:

> "Do you have an existing resume you'd like to import? 
> If yes, copy your DOCX or MD file to `Career_Portfolio_Master/` and tell me the filename.
> I'll analyze it, extract your skills, mine story candidates, and pre-populate your master documents.
> This is completely optional — you can build your master resume manually instead."

**If the user says YES (or provides a filename):**
- Acknowledge: "Got it. I'll save your onboarding answers first, then launch resume-import."
- Proceed to Step 3 (write USER_CONFIG.md) normally.
- After Step 4 (propagate to master documents), invoke the `resume-import` skill.
- Note: resume-import will overwrite `Master_Resume.md` and `Skills_Master.md` with real content — this is intended.

**If the user says NO or skips:**
- Continue to Step 3 with no change to existing flow.
- `resume_imported` and `resume_source_file` will remain at their defaults (`false` and `""`).

### Step 3: Update USER_CONFIG.md
Rewrite the YAML frontmatter in `_AI_Hub/USER_CONFIG.md` with the collected values and set `setup_complete: true`.

### Step 4: Propagate to Master Documents
Update placeholders in:
- `Career_Portfolio_Master/Master_Resume.md`
- `SHARED_PROTOCOL.md` (metadata section)

**Note:** If the user opted into resume-import (Step 2.5), the resume-import skill will subsequently overwrite `Master_Resume.md` with real content. The placeholder propagation in this step still runs first, so `SHARED_PROTOCOL.md` gets updated regardless.

## Output to User

If user said YES to resume import:
```
✅ Onboarding Complete!

Personalized variables saved to _AI_Hub/USER_CONFIG.md.
Your resume import and analysis is launching now...
```

If user said NO to resume import:
```
✅ Onboarding Complete!

Personalized variables saved to _AI_Hub/USER_CONFIG.md.
Existing skills (intake-jd, resume-writer) will now use your specific 
salary floor of {salary_floor} and target roles.

Ready to start your first job intake.
Tip: You can run /resume-import at any time to import an existing resume.
```
