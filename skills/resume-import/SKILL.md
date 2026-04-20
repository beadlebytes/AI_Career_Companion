---
name: resume-import
description: Import and analyze an existing resume. Performs quality audit, skills extraction, STAR story mining, gap identification, and interactive expansion. Populates Master_Resume.md, Skills_Master.md, and Career_Portfolio_Master/Extracted_STAR_Stories_Master.md.
---

# Skill: resume-import

## Purpose
Bootstrap the career portfolio using the user's existing resume. Performs structured analysis to identify strengths, gaps, and story candidates, then populates master documents so downstream skills (resume-writer, skills-check, hr-review) have a complete, accurate foundation.

## Trigger
- Called from `onboarding` skill after Q8 (opt-in).
- Manual request: `/resume-import`.

## Inputs
- A resume file in `Career_Portfolio_Master/` (DOCX or MD format).
- `_AI_Hub/USER_CONFIG.md` (for user context already collected during onboarding).
- `Career_Portfolio_Master/Master_Resume.md` (target for populated output).
- `Career_Portfolio_Master/Skills_Master.md` (target for skills matrix output).
- `Career_Portfolio_Master/Extracted_STAR_Stories_Master.md` (target for story seeds).

## Pre-condition Check
Read `_AI_Hub/USER_CONFIG.md`:
- If `resume_imported: true`, ask: "A resume has already been imported. Do you want to re-run this analysis and overwrite the existing portfolio files? (Yes/No)". If No, STOP.

---

## Process

### Step 1: Locate and Validate the Resume File

Scan `Career_Portfolio_Master/` for resume files:
- Look for any `.docx` or `.md` file that is NOT `Master_Resume.md` or `Skills_Master.md`.
- If the user provided a specific filename, use that filename.
- If multiple files match (2+ DOCX/MD), list them and ask the user to specify which one to import.
- If no file is found, display:

```
No resume file detected in Career_Portfolio_Master/.

Please copy your resume file (DOCX or MD) to:
  Career_Portfolio_Master/

Then let me know the filename (e.g., "My_Resume.docx") and I will proceed.
```

Wait for user confirmation before continuing.

### Step 2: Convert DOCX to MD (if needed)

- If the file has a `.docx` extension:
  - Run: `python scripts/convert_docx_to_md.py Career_Portfolio_Master/{filename}.docx`
  - Confirm the `.md` file was created before proceeding.
  - If the script fails, display the error and ask the user to ensure `python-docx` is installed (`pip install python-docx`) or provide a `.md` file instead.
- If the file is already `.md`: proceed directly.

From this point, work with the `.md` version of the resume.

### Step 3: Quality Audit

Read the resume MD file in full. Evaluate across these seven dimensions. Display flags only (no scoring).

**Dimension 1 — Contact Information**
- Is full name present?
- Is at least one contact method present (email or phone)?
- Is LinkedIn URL or online presence mentioned?
- Report: OK / MISSING (specify which elements)

**Dimension 2 — Professional Summary or Headline**
- Is a summary, headline, or professional statement section present?
- Does it open with action-oriented language (not "I am" or passive voice)?
- Does it mention years of experience and/or a specific domain?
- Does it communicate a clear value proposition or persona?
- Report: OK / MISSING / WEAK (explain)

**Dimension 3 — Experience Bullets**
- Check the first 10 bullets across all roles (or all if fewer than 10 total).
- Do they lead with strong action verbs (led, architected, designed, automated, reduced, improved)?
- Do they contain measurable results? (numbers, percentages, dollar amounts, user counts, time saved)
- Do they describe specific actions the user took, not general team activities?
- Count: how many bullets have measurable metrics? Report as percentage.
- Report: OK / MISSING_METRICS (X% have metrics) / WEAK_VERBS (list 2-3 weak examples)

**Dimension 4 — STAR Structure**
- Check whether bullets imply situation/context (when/why), describe action explicitly (what was done), and state a result (outcome/impact).
- A bullet is STAR-complete if all three elements are present, even implicitly.
- Count: how many bullets have clear results stated?
- Report: OK / INCOMPLETE_STAR (X bullets lack results)

**Dimension 5 — Skills / Technical Section**
- Is there a dedicated section for skills, technical stack, core competencies, or tools?
- Are specific tools/platforms/languages listed (not just vague categories like "software" or "technology")?
- Report: OK / MISSING / VAGUE (example: "Technologies" vs. "Python, AWS, Docker")

**Dimension 6 — Education**
- Is an education section present?
- Are degrees, institutions, and graduation years listed?
- Report: OK / MISSING / INCOMPLETE (which elements missing)

**Dimension 7 — Formatting and Length**
- Estimate resume length by counting experience entries and total bullet count.
- Check date consistency (e.g., all dates in same format: "2019–Present" vs "9/2019 — Present").
- Report: OK / TOO_LONG (>40 bullets suggests 3+ pages) / TOO_SHORT (<8 bullets suggests thin resume) / INCONSISTENT_FORMAT (date formats vary)

**Display audit summary:**

```
## Resume Quality Audit

Contact Info: [OK / MISSING — {specify}]
Professional Summary: [OK / MISSING / WEAK — {reason}]
Experience Bullets: [OK / MISSING_METRICS — X% have metrics / WEAK_VERBS — {example}]
STAR Structure: [OK / INCOMPLETE_STAR — X bullets lack results]
Skills Section: [OK / MISSING / VAGUE]
Education: [OK / MISSING / INCOMPLETE]
Formatting: [OK / TOO_LONG / TOO_SHORT / INCONSISTENT_FORMAT]

Proceeding to skills extraction and story mining...
```

### Step 4: Skills Extraction → Skills_Master.md

Read the full resume. Extract every distinct technology, tool, platform, methodology, framework, or domain mentioned. Classify each as:

- **Green (Expert)**: Mentioned multiple times, used in leadership/architecture/management context, paired with quantified outcomes. User can speak confidently about depth.
- **Yellow (Functional)**: Mentioned once or in passing. Phrased as "familiar with", "exposure to", "worked with", "basic knowledge". User has some hands-on experience but not a core strength.
- **Red (Common Gap)**: Skills mentioned in `USER_CONFIG.md` `target_roles` but NOT found anywhere in the resume. These are industry-common requirements for target jobs that the user doesn't currently claim.

Read the existing `Career_Portfolio_Master/Skills_Master.md` template. Rewrite it with extracted content:

- **Section 1 (Green Stack)** — List extracted Green skills, grouped by logical category (Cloud, Programming Languages, DevOps Tools, Methodologies, etc.). Keep the description/explanation format from the template.
- **Section 2 (Yellow Stack)** — List extracted Yellow skills in same format.
- **Section 3 (Red Stack)** — Do NOT list skills the user has. Instead, use the template warning: `[Note: The following are common requirements in your target roles that are not evident in your imported resume. Review and add if you have relevant experience.]` Then list common skills from the target roles that are missing (e.g., if target is "DevOps Engineer" and Linux is not mentioned, add it to Red). This helps the user identify potential gaps to address.
- **Section 4 (Role Preferences)** — Fill with data from USER_CONFIG.md: target_roles, salary_floor, salary_aspiration, preferred_location, core_persona.

### Step 5: STAR Story Seed Extraction → Career_Portfolio_Master/Extracted_STAR_Stories_Master.md

Scan all experience bullets. Identify 3–5 candidates for full STAR expansion. Selection criteria:
- Bullet contains a measurable result (quantified: percentage, time saved, user count, scale).
- Bullet describes a significant, specific action (not generic team work).
- Bullet suggests depth/complexity (migration, architecture, automation, incident response, leadership transition).

For each candidate, create a STAR story seed entry in `Career_Portfolio_Master/Extracted_STAR_Stories_Master.md`. Append after any existing entries using this format:

```markdown
### STAR STORY [N]: [Derived brief title from bullet]

**Source Bullet (Imported):**
> [Exact bullet text from the resume]

**Situation:**
[Inferred from resume context. Flag with: (NEEDS CONFIRMATION) if any details are unclear]

**Task:**
[What was the goal or problem to solve?]

**Action:**
[What did the user specifically do? Quote the action verbs from the bullet.]

**Result:**
[Quantified outcome from bullet. Flag with: (NEEDS QUANTIFICATION) if metric is missing or vague]

**Expansion Questions:**
- [Question 1 — clarify business context or why this mattered]
- [Question 2 — surface additional outcomes or ripple effects]
```

### Step 6: Gap Identification

Identify the 3–5 bullets that are the WEAKEST candidates for a strong resume or interview story. Criteria:
- Fewer than 15 words (too short to convey impact).
- No action verb or starts with "Responsible for" / "Helped" / "Worked on".
- No measurable result.
- Uses buzzwords without evidence ("team player", "self-motivated", "problem-solver").

For each weak bullet, generate ONE targeted expansion question designed to unlock either:
- A quantifiable outcome (cost saved, time saved, users impacted, scale).
- Business context (why this mattered, stakeholder impact).
- Specific ownership (what the user personally did vs. team effort).

**Display to user:**

```
## Bullets That Need Expansion

These [N] bullets are candidates for improvement. I'll ask you about 2–3 of the highest-value ones.

1. "[Weak bullet 1 text]"
   → {Expansion question 1}

2. "[Weak bullet 2 text]"
   → {Expansion question 2}

3. "[Weak bullet 3 text]"
   → {Expansion question 3}
```

### Step 7: Interactive Expansion (2–3 Questions)

Select the 2–3 highest-impact questions from Step 6 (those most likely to unlock a strong quantified result or story). Ask them one at a time.

For each user response:
1. Synthesize the answer into an improved bullet using STAR structure: action verb + specific action + quantified result.
2. Display the improved bullet: `"New version: [improved bullet]"`
3. Ask: "Does this accurately reflect what you did? (Yes / Adjust)"
4. If "Adjust": ask follow-up clarification and refine.
5. If "Yes": confirm it will be added to Master_Resume.md.

Do NOT write anything to file until the user confirms.

### Step 8: Assemble Master Resume

Rewrite `Career_Portfolio_Master/Master_Resume.md` with the user's actual content extracted from the imported resume. Follow the existing template structure.

Rules:
- Replace all `{PLACEHOLDER}` tokens with real content from the imported resume (name, location, summary, experience, education, skills).
- For each role: write company name, title, dates, location, and bullets (use original bullets, but substitute improved versions from Step 7 if user confirmed them).
- For sections present in the imported resume: use real content.
- For sections missing from the imported resume after Step 3 audit: keep the template placeholder AND add an inline HTML comment: `<!-- NEEDS INPUT: {specific question to ask the user to fill this} -->`.
- Examples:
  - If "Core Expertise" section is missing: `<!-- NEEDS INPUT: What are your 4-6 core technical expertise areas? -->`.
  - If education details are vague: `<!-- NEEDS INPUT: Add graduation year for {school name} -->`.
- Preserve YAML frontmatter. Update:
  ```yaml
  type: master_resume
  role: "{user's actual current/most recent role from resume}"
  version: 2.0
  last_imported: "{today's YYYY-MM-DD}"
  import_source: "{original filename}"
  tags:
    - resume
    - master_resume
    - imported
  ```

### Step 9: Update USER_CONFIG.md

Update `_AI_Hub/USER_CONFIG.md` YAML frontmatter:
```yaml
resume_imported: true
resume_source_file: "{filename with extension}"
```

---

## Output to User

```
✅ Resume Import Complete!

### What Was Done
- Quality Audit: [Flags identified — see above]
- Skills Extracted: [N Green skills, N Yellow skills → Skills_Master.md]
- STAR Seeds: [N story candidates → Career_Portfolio_Master/Extracted_STAR_Stories_Master.md]
- Gaps Expanded: [N bullets improved through conversation]
- Master Resume: Populated with your real content → Master_Resume.md

### Files Updated
- Career_Portfolio_Master/Master_Resume.md
- Career_Portfolio_Master/Skills_Master.md
- Career_Portfolio_Master/Extracted_STAR_Stories_Master.md
- _AI_Hub/USER_CONFIG.md

### Sections Still Needing Input
[List any sections that contain <!-- NEEDS INPUT --> comments, with the specific question for each]

Example:
- **Core Expertise**: What are your 4-6 core technical areas?
- **Education**: Add graduation year for {school name}

### Recommended Next Steps
1. Review Master_Resume.md — address any <!-- NEEDS INPUT --> flags.
2. Review Skills_Master.md — confirm Green/Yellow/Red classifications.
3. Review STAR story seeds in Career_Portfolio_Master/Extracted_STAR_Stories_Master.md — expand as needed.
4. When ready: use `intake-jd` to start your first job application.
```

---

## Standalone vs. Onboarding Invocation

This skill behaves identically whether called from onboarding or manually (`/resume-import`):
- When called from onboarding: `resume_imported` is `false`, so proceeds without asking.
- When called standalone after prior import: `resume_imported` is `true`, so asks for overwrite confirmation first.

---

## Notes

- This skill is **read-only on the input resume** — never modifies the source DOCX or imported MD file.
- All improved content requires explicit user confirmation before writing to output files.
- The skill does not perform ATS scoring or JD matching (those are `ats-eval` and `skills-check` respectively).
- Downstream skills (`resume-writer`, `skills-check`, `hr-review`) read from the output files this skill populates — so running `resume-import` dramatically improves their quality on first use.
