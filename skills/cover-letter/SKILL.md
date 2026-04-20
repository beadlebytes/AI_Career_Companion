---
name: cover-letter
description: Write tailored cover letter using JD + Company_Research + resume + "Upstream Engineering" manifesto framing. User-gated (optional).
---

# Skill: cover-letter

## Purpose
Craft a tailored cover letter using Obsidian standards and "Upstream Engineering" framing.

## Trigger
User explicitly requests: "Write a cover letter for {company}".

## Inputs
- [[JD]]
- [[Company_Research]]
- [[{YOUR_NAME}_{company_slug}_Resume]]
- [[Job_Analysis]]
- `obsidian-master` skill

## Cover Letter Structure

**File:** `Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Cover_Letter.md`

```markdown
---
type: cover_letter
company: "{company}"
role: "{role}"
created_date: {YYYY-MM-DD}
tags:
  - cover_letter
---
```
# Cover Letter: {role} at {company}

...
```

## Output to User
```
✅ Cover letter created: [[Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Cover_Letter]]

🎯 Tone: {Enterprise / Growth-Stage}
📖 Anchor Stories: [Story 1], [Story 2]
🔍 Company Insight: [Brief note on how Company_Research was used]
```



