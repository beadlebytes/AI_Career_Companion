---
name: intake-jd
description: Parse a pasted job description, create company folder, extract metadata, initialize Job_Analysis.md with canonical YAML frontmatter, and enforce salary gate ($110k floor).
---

# Skill: intake-jd

## Purpose
Transform a pasted JD into a structured folder with JD.md and Job_Analysis.md using Obsidian Property standards.

## Trigger
User pastes a job description.

## Inputs
- Job description text
- Source: LinkedIn | Indeed | JobRight | Recruiter | Direct | Referral
- URL (if available)

## Process

### Step 1: Extract Metadata from JD
Parse the raw JD text to extract metadata for Obsidian Properties.

### Step 2: HARD PRE-FILTER - Salary Gate
**Before creating any files:**
- Read `salary_floor` from `_AI_Hub/USER_CONFIG.md`.
- If salary is **explicitly stated AND is below user's salary_floor**: Ask user for confirmation.
- If salary is **not listed**: Proceed.

### Step 3: Create Folder Structure
```
Applications/{company_slug}/
```

### Step 4: Create JD.md
**File:** `JD.md`

```markdown
---
type: raw_jd
source_file: true
do_not_reference: true
---
# Job Description: {role} at {company}

[Full JD text pasted verbatim]
```

### Step 5: Create Job_Analysis.md with Obsidian Properties
**File:** `Job_Analysis.md`
Use `obsidian-master` protocol for YAML frontmatter.

```yaml
---
type: job_analysis
company: "{company}"
role: "{role}"
company_slug: "{company_slug}"
status: "📋 Intake Complete"
tier: 0
verdict: "Pending"
match_score: ""
ats_score: 0
salary_target: "{salary_target}"
salary_floor: 110000
location: "{location}"
remote: {true/false/null}
source: "{source}"
url: "{url}"
contact_person: "{contact_person}"
jd_file: "[[Applications/{company_slug}/JD]]"
tags:
  - job_analysis
  - application
---

# Job Analysis: {role} at {company}

*Intake complete. Awaiting skills-check and company-research.*
```

## Output to User
```
✅ intake-jd complete for {company}

📁 Folder created: Applications/{company_slug}/
📄 Files created:
  - JD.md
  - Job_Analysis.md (Obsidian Properties initialized)
```

## Skill Sequence
1. **skills-check** (evaluate Go/No-Go)
2. **company-research** (if Go)


