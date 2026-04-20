---
name: intake-jd
description: Parse a pasted job description, create company folder, extract metadata, initialize Job_Analysis.md with canonical YAML frontmatter, and enforce salary gate ($110k floor).
---

# Skill: intake-jd

## Purpose
Transform a pasted JD into a structured company folder with JD.md and Job_Analysis.md. This is the entry point for every new job opportunity.

## Trigger
User pastes a job description (text or URL + context).

## Inputs
- Job description text (or URL with accompanying info)
- Source (ask user if not obvious): LinkedIn | Indeed | JobRight | Recruiter | Direct | Referral
- URL (ask user if not mentioned in JD)

## Process

### Step 1: Extract Metadata from JD
Parse the raw JD text to extract:
- `company`: Official company name
- `role`: Exact job title as written
- `company_slug`: 2-6 letter abbreviation (e.g., JPMC, SSC, PINTEREST → "PINTEREST")
- `salary_target`: If stated; otherwise "Not Listed"
- `location`: City/state/country, Remote flag
- `contact_person`: Recruiter name if mentioned
- `opening_date`: If stated
- `closing_date`: If stated

### Step 2: HARD PRE-FILTER - Salary Gate
**Before creating any files:**
- If salary is **explicitly stated AND is below $110,000**: 
  - Output: WARNING
  - Ask user: "This role is below the $110k floor. Confirm before proceeding? (Yes/No)"
  - If No: STOP. Log rejection.
  - If Yes: Continue (user override).
- If salary is **not listed**: Proceed. Set `salary_target: "Not Listed"`

### Step 3: Create Folder Structure
```
Career/Applications/{company_slug}/
```

### Step 4: Create JD.md
**File:** `JD.md`

```markdown
---
source_file: true
do_not_reference: true
---
# Job Description: {role} at {company}

[Full JD text pasted verbatim]
```

### Step 5: Create Job_Analysis.md with Canonical YAML
**File:** `Job_Analysis.md`

```yaml
---
company: "{company}"
role: "{role}"
company_slug: "{company_slug}"
status: "📋"
tier: 0
verdict: "Pending"
match_score: ""
ats_score: 0
ats_loop_cycle: 0
ats_final_score: 0
salary_target: "{salary_target}"
salary_floor: 110000
location: "{location}"
remote: {true/false/null}
source: "{source}"
url: "{url}"
contact_person: "{contact_person}"
contact_title: ""
phone: ""
contact_email: ""
opening_date: {YYYY-MM-DD or blank}
closing_date: {YYYY-MM-DD or blank}
applied_date: ""
follow_up_date: ""
heard_back: "No"
application_method: "Direct (LinkedIn)"
application_portal_url: ""
application_portal_login_email: ""
application_status_checkable: true
last_portal_check: ""
resume_link: ""
cover_letter_link: ""
jd_file: "[[Applications/{company_slug}/JD]]"
cover_letter_requested: false
follow_up_sent: false
follow_up_date: ""
follow_up_template: ""
follow_up_message: ""
follow_up_channel: ""
follow_up_sent_date: ""
follow_up_response_date: ""
interview_cheat_sheet: false
package_complete: false
tags:
  - application
---

# Job Analysis: {role} at {company}

*Intake complete. Awaiting skills-check and company-research.*

## Raw Extraction Notes
- Salary stated in JD: {value or "Not Listed"}
- Location: {extracted}
- Closing Date: {extracted or blank}
- Any ambiguous fields: [note them]
```

## File Creation
1. Create both files (JD.md and Job_Analysis.md)
2. Log to Sync_Log (see below)

## Sync_Log Entry (Auto)
After files are created:
```
[HH:MM] Claude → New company intake: {company} ({company_slug}). Salary: {salary_target}. Tier: TBD.
```

## Output to User
```
✅ intake-jd complete for {company}

📁 Folder created: Career/Applications/{company_slug}/
📄 Files created:
  - JD.md (raw JD archived, not referenced in outputs)
  - Job_Analysis.md (awaiting skills-check)

🎯 Next step: Running skills-check → Go/No-Go verdict + Tier assignment

⏭️ Proceeding to skills-check...
```

## Skill Sequence (After intake-jd)

1. **skills-check runs first** (evaluate Go/No-Go)
   - If **No-Go**: Stop. Company archived. No company-research needed (saves tokens).
   - If **Go**: Proceed to step 2.

2. **If Go verdict → company-research runs** (Glassdoor, hiring signals, culture data)
   - Only invest in research for roles you might pursue
   - Avoids wasting tokens on rejected applications

## Application Portal Tracking

**Why these fields?** Many companies use 3rd-party application portals (iCIMS, Workable, greenhouse.io, etc.) where you apply via the portal instead of emailing directly.

**Fields:**
- `application_method`: How you applied (e.g., "Direct (LinkedIn)", "Indeed → iCIMS Portal", "Custom Portal")
- `application_portal_url`: Link to the portal if applicable
- `application_portal_login_email`: Email used to create portal account (if you made one)
- `application_status_checkable`: Can you check status in the portal? (true/false)
- `last_portal_check`: Date you last checked application status in portal

**Example:**
```yaml
application_method: "Indeed → Workable Portal"
application_portal_url: "https://company.workable.com/portal"
application_portal_login_email: "[YOUR_EMAIL]"
application_status_checkable: true
last_portal_check: "2026-04-18"
```

## Error Handling
- **Salary < $110k with user confirmation:** Proceed with note "User override: salary below floor"
- **Missing critical info (company name):** Ask user to clarify
- **Malformed JD (too short):** Ask user to paste complete description


