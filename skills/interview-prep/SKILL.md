---
name: interview-prep
description: Create interview cheat sheet by mapping STAR stories to JD keywords. For Tier 1 roles or when explicitly requested.
---

# Skill: interview-prep

## Purpose
Prepare for interviews by mapping {YOUR_NAME}'s master STAR stories to the specific JD requirements and likely questions.

## Trigger
**Option A:** User explicitly: "Create interview cheat sheet for {company}"
**Option B:** Auto-offered for Tier 1 roles after resume is approved
**Option C:** After user confirms interview is scheduled ("I have an interview with {company}")

## Inputs
- [[JD]]
- [[Job_Analysis]]
- [[{YOUR_NAME}_{company_slug}_Resume]]
- `obsidian-master` skill

## Master STAR Stories (From Master Cheat Sheet)

Use these stories as templates. Select 3-5 most relevant to this JD.

1. **AD Forest Tombstone Remediation (Reliability / Leadership)**
   - Situation: Legacy AD forest disaster (60-day old backup)
   - Task: Recover infrastructure, zero permanent object loss
   - Action: Root-cause analysis, custom recovery strategy, vendor collaboration
   - Result: 6,000+ objects recovered, zero downtime, postmortem process improvement
   - **Use when:** JD emphasizes: reliability, disaster recovery, technical depth, leadership

2. **Zero-Touch Lifecycle Automation (Systems Design / Innovation)**
   - Situation: Manual provisioning taking 4-6 hours per user
   - Task: Design and deploy zero-touch automation for all joiner/leaver/mover scenarios
   - Action: Built PowerShell orchestration, identity lifecycle rules, manager approval workflows
   - Result: 90% labor reduction, 1,000+ annual transactions, zero provisioning errors
   - **Use when:** JD emphasizes: automation, scale, systems architecture, lifecycle

3. **1,000+ User Identity Migration: Okta → Entra ID (Program Management / Collaboration)**
   - Situation: Multi-year identity strategy shift
   - Task: Migrate 1,000+ users, maintain SSO throughout, teach org "hybrid first" mindset
   - Action: Phased rollout, stakeholder alignment, testing, documentation, change management
   - Result: Zero unplanned downtime, <1% support tickets post-migration, org now confident in identity decisions
   - **Use when:** JD emphasizes: migrations, change management, cross-functional alignment, user-centric design

4. **NOC Leadership: Scaling 24/7 Operations (Team Leadership / Mentorship)**
   - Situation: Small reactive NOC → enterprise-scale, proactive operations
   - Task: Build processes, hire and train engineers, establish SLAs and postmortems
   - Action: Implemented incident escalation matrix, on-call rotation, runbook culture, skill development
   - Result: 40% reduction in escalations, on-call satisfaction improved, team grew from 3 to 12 engineers
   - **Use when:** JD emphasizes: leadership, mentorship, operations maturity, team building

5. **PowerShell / API Integration: Complex Workflows (Technical Execution)**
   - Situation: Scattered manual processes across Google Workspace, Okta, Entra ID
   - Task: Unify workflows via PowerShell + APIs + Graph API
   - Action: Built modular PowerShell modules, integrated with ticketing system, created self-service portals
   - Result: Automation of 50+ recurring tasks, 200+ hours/year labor savings, code reuse across teams
   - **Use when:** JD emphasizes: scripting, API integration, technical automation, developer experience

## Likely Interview Questions (By JD Theme)

Map to STAR stories strategically:

| Interview Theme | Likely Question | STAR Story to Use |
|---|---|---|
| **Technical Depth** | "Tell me about a complex systems problem you solved" | AD Tombstone OR PowerShell Integration |
| **Reliability / SLA** | "How do you approach on-call and incident response?" | NOC Leadership OR AD Tombstone |
| **Scale / Growth** | "Describe a large project you led end-to-end" | Okta-Entra Migration OR Zero-Touch Automation |
| **Innovation** | "Tell me about a process improvement you championed" | Zero-Touch Automation OR NOC Leadership |
| **Mentorship** | "How do you develop junior engineers?" | NOC Leadership |
| **Collaboration** | "Tell me about a cross-functional project" | Okta-Entra Migration |
| **Failures / Learning** | "Tell me about a mistake and what you learned" | [Use any story, focus on root-cause and process improvement] |
| **Behavioral** | "What are your core values as an engineer?" | [Upstream Architect manifesto: solve root causes, not symptoms] |

## Interview Cheat Sheet Output

**File:** `Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Interview_Cheat_Sheet.md`

```yaml
---
type: interview_cheat_sheet
company: "{company}"
role: "{role}"
interview_date: ""
interview_type: "Phone / Video / Onsite"
created_date: {YYYY-MM-DD}
tags:
  - interview_prep
  - cheat_sheet
---
```

# Interview Cheat Sheet: {role} at {company}

...

## Output to User
```
✅ Interview cheat sheet created: [[Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Interview_Cheat_Sheet]]

🎯 Next: Review before your interview. Mark interview_date when confirmed.
```

## Notes for Both Models

- This skill is NOT used before an interview is scheduled. It's used when you have confirmed interview date/time.
- The cheat sheet is a reference, not a script. Use it to prep, not to memorize.
- The STAR stories should feel natural in conversation, not recited.



