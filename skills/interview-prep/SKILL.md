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
- `JD.md` (role requirements, team structure if mentioned)
- `Job_Analysis.md` (Green stack matches, role focus)
- `{YOUR_NAME}_{company_slug}_Resume.md` (tailored resume for context)
- `Career_Portfolio_Master/Master_Interview_Cheat_Sheet.md` (master STAR stories)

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
company: {company}
role: {role}
interview_date: ""
interview_type: "Phone / Video / Onsite"
created_date: YYYY-MM-DD
tags:
  - interview_prep
  - cheat_sheet
---

# Interview Cheat Sheet: {role} at {company}

## Pre-Interview Checklist
- [ ] Review Job_Analysis.md (Go verdict, Green matches, gaps)
- [ ] Review Company_Research.md (culture signal, recent news, red flags)
- [ ] Review your tailored resume (you should know it cold)
- [ ] Research company leadership team (if names known from JD)
- [ ] Prepare 2-3 specific questions about their tech stack or team structure
- [ ] Confirm: time, format (phone/video/onsite), interviewer names if known
- [ ] Test tech: video, audio, internet (if virtual)

---

## 30-Second Introduction

[Prepared 30-second pitch, not memorized but well-practiced]

**Structure:**
1. Current role + years experience
2. Core expertise (lead with Green stack matches from this JD)
3. One-sentence "Upstream Architect" statement
4. Enthusiasm for this specific role

**Example:**
"I'm {YOUR_NAME}, a Staff Infrastructure Operations Engineer with 25+ years in identity and collaboration systems. I specialize in enterprise-scale Google Workspace and hybrid identity architecture — I solve root-cause problems to eliminate tickets, not just patch symptoms. I'm excited about {company}'s focus on [specific JD element], and I'd love to bring that lens to your Workspace environment."

---

## Top 3 STAR Stories (Mapped to This JD)

### Story 1: [Story Name]
**Why this story?** [JD relevance — e.g., "JD emphasizes reliability and SLI/SLO"]

**STAR Framework:**
- **Situation:** [2 sentences setting context]
- **Task:** [1 sentence on your specific responsibility]
- **Action:** [3-4 bullets on what you actually did]
- **Result:** [1-2 sentences on impact/outcomes]

**Key Metrics:** [Quantify: % reduction, # users, days, labor savings, etc.]

**Likely Follow-Up Questions:**
1. "What would you do differently?" → [Brief answer]
2. "How did you measure success?" → [Reference metrics above]
3. "How did you handle pushback?" → [Example from the story]

---

[Repeat for Story 2 and Story 3]

---

## Common Behavioral Questions & Answers

### "Tell me about a time you failed"
**Reframe:** Not a "failure," but a "learning opportunity"
- **Situation:** [When you made a mistake or encountered an unexpected problem]
- **Action:** [How you identified it + root-cause]
- **Learning:** [What process changed as a result]
- **Result:** [How you prevented it recurring]

**Example:** "I once launched a PowerShell automation without sufficient testing. It triggered on a holiday and created duplicate accounts. I immediately stopped the process, recovered manually, and implemented a dry-run + approval gate. That project later became the template for all critical automations."

### "What's your biggest weakness?"
**Honest answer that shows growth:**
- Name something real but not critical to this role
- Show the trajectory of improvement
- Tie it back to Upstream Architect mindset

**Example:** "Early in my career, I'd jump straight to solutions without always documenting the root cause. Over time I realized that without documentation, the team can't learn and scales friction. Now postmortems and runbooks are non-negotiable. That discipline compounds across teams."

### "Why do you want to leave your current company?"
**Frame positively (NOT negativity about current role):**
- "I'm at a natural inflection point (merger, org restructure, etc.)"
- "This role/company offers [specific alignment to your values]"
- "I'm excited about [this JD's focus]"

**Example:** "My current org is navigating a significant transition, and it's a good time for me to find my next challenge. Your focus on building Staff-level expertise in Workspace architecture, combined with your strong engineering culture, is exactly the kind of environment where I can contribute significantly."

### "Where do you see yourself in 5 years?"
**Stay career-focused and role-relevant:**
- Don't say "your job"
- Do say: "Still deep in infrastructure", "Mentoring the next generation", "Leading architecture decisions"

**Example:** "Still solving root-cause infrastructure problems, but more through mentorship and architectural influence than hands-on execution. I want to be the person teams rely on for big-picture direction — and I want to grow 2-3 senior engineers on my path."

---

## Tech-Specific Questions Prep

[For each major Green match from skills-check, prepare 1-2 specific points:]

### Google Workspace Architecture
- **They might ask:** "How do you approach multi-org Workspace design?"
- **Your answer:** [Reference your experience + mention specific architecture decision from a past project]

### PowerShell / Automation
- **They might ask:** "Describe a complex PowerShell automation you built"
- **Your answer:** [Walk through design, error handling, scale]

### Identity / SSO Integration
- **They might ask:** "How do you debug SAML/OIDC authentication failures?"
- **Your answer:** [Methodical debugging approach + tools used]

---

## Specific Questions YOU Should Ask

[Prepare 2-3 thoughtful questions about:
- Their current Workspace architecture challenges
- How they measure success for this role
- Team structure and mentorship opportunities
- Their "Upstream Engineer" values / root-cause culture]

**Examples:**
1. "What's the biggest architectural challenge your Workspace environment faces right now?"
2. "How does your team approach postmortems and root-cause analysis?"
3. "What does success look like for this role in the first 6-12 months?"
4. "I noticed [from job description] that you're focused on [initiative]. How does this role support that?"

---

## Post-Interview Follow-Up

**Same day or next morning:**
- Send thank-you email to each interviewer
- Reference specific topic you discussed with each
- Reiterate enthusiasm + one specific point of value you'd bring
- Keep it to 2-3 sentences (short but personal)

**Example:**
"Hi Jane, Thanks for taking the time yesterday. I enjoyed our conversation about the Workspace consolidation roadmap — it resonates with my experience leading the 4→2 domain migration. I'm confident I can drive that kind of systematic improvement for your environment. Looking forward to the next steps."

---

## Interview Day Logistics

- [ ] Arrive 10 minutes early (if onsite) or log in 5 minutes early (if virtual)
- [ ] Water nearby
- [ ] Resume printed + cheat sheet in separate notebook (if onsite)
- [ ] Smile — especially important on video (people respond to positivity)
- [ ] Speak clearly + pause for questions (don't rush through stories)
- [ ] Be curious (ask follow-ups if confused, shows engagement)
```

## Output to User
```
✅ Interview cheat sheet created: {YOUR_NAME}_{company_slug}_Interview_Cheat_Sheet.md

📝 Content:
   - 30-second introduction (tailored to company)
   - Top 3 STAR stories (mapped to JD requirements)
   - Behavioral Q&A prep (failure, weakness, motivations)
   - Tech-specific Q&A (Green stack skills)
   - Questions YOU should ask
   - Post-interview follow-up template
   - Logistics checklist

🎯 Next: Review before your interview. Mark interview_date when confirmed.

Good luck!
```

## Notes for Both Models

- This skill is NOT used before an interview is scheduled. It's used when you have confirmed interview date/time.
- The cheat sheet is a reference, not a script. Use it to prep, not to memorize.
- The STAR stories should feel natural in conversation, not recited.



