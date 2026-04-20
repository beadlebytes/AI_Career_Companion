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

### Step 3: Update USER_CONFIG.md
Rewrite the YAML frontmatter in `_AI_Hub/USER_CONFIG.md` with the collected values and set `setup_complete: true`.

### Step 4: Propagate to Master Documents
Update placeholders in:
- `Career_Portfolio_Master/Master_Resume.md`
- `SHARED_PROTOCOL.md` (metadata section)

## Output to User
```
✅ Onboarding Complete!

Personalized variables saved to _AI_Hub/USER_CONFIG.md.
Existing skills (intake-jd, resume-writer) will now use your specific 
salary floor of {salary_floor} and target roles.

Ready to start your first job intake.
```
