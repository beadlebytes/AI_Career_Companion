---
name: cover-letter
description: Write tailored cover letter using JD + Company_Research + resume + "Upstream Engineering" manifesto framing. User-gated (optional).
---

# Skill: cover-letter

## Purpose
Craft a compelling cover letter that tells the "Upstream Engineer" story while leveraging company research insights.

## Trigger
**User explicitly requests:** "Write a cover letter for {company}" OR "Do you want a cover letter?" → User: "Yes"

(Not auto-run. This skill is optional.)

## Inputs
- `JD.md` (role requirements, company mission if stated)
- `Company_Research.md` (culture signal, Glassdoor insights, recent news)
- `{YOUR_NAME}_{company_slug}_Resume.md` (tailored resume for context)
- `Career_Portfolio_Master/Master_Cover_Letter.md` (base manifesto + structure)
- `Job_Analysis.md` (contact_person, role, company)

## Core Framing: "The Upstream Architect"

**The Manifesto (from master cover letter):**
> I solve root causes to eliminate tickets, not just symptoms.
> A "Lazy Admin" who builds automation frameworks instead of doing manual work.
> Staff-level stabilizer with 25+ years of infrastructure discipline.

**The Three Anchor Stories (pick 2 most relevant to this JD):**

1. **Zero-Touch Lifecycle Automation**
   - Designed zero-touch joiner/leaver/mover workflows
   - Reduced manual provisioning labor by 90%
   - Scaled to 1,000+ annual transactions
   - Use when: JD emphasizes automation, efficiency, scale

2. **AD Forest Tombstone Remediation**
   - Led recovery of 60-day-old AD forest disaster
   - Zero permanent object loss (6,000+ objects recovered)
   - Root-cause: Insufficient backup discipline + monitoring
   - Use when: JD emphasizes reliability, disaster recovery, systems depth

3. **1,000+ User Identity Consolidation**
   - Migrated Okta → Entra ID for 1,000+ users
   - Zero production downtime, near-zero support tickets
   - Taught org to think "hybrid first"
   - Use when: JD emphasizes identity architecture, migrations, user-centric design

## Tone Selection

**Enterprise / Federal / High-Stakes Role:**
→ Use "Stabilizer" persona
- Emphasis: "25+ years", "mission-critical", "24/7 operations", "zero tolerance for down time"
- Language: Professional, measured, depth-focused
- Example: "I bring the discipline of NOC leadership to identity infrastructure..."

**Growth-Stage Tech / Startup / Innovative Role:**
→ Use "Force Multiplier" persona
- Emphasis: "Build fast, learn faster", "automation-first", "force multiplier for teams"
- Language: Energetic, collaborative, learning-oriented
- Example: "I don't just execute, I architect for scale and then teach the next engineer..."

## Cover Letter Structure

**File:** `Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Cover_Letter.md`

```markdown
---
company: {company}
role: {role}
created_date: YYYY-MM-DD
tone: "Enterprise" or "Growth-Stage"
anchor_stories: [Story 1, Story 2]
tags:
  - cover_letter
---

# Cover Letter: {role} at {company}

---

## Opening: Company + Role Alignment

[2-3 sentences connecting company mission/values to {YOUR_NAME}'s "Upstream Architect" ethos]

**Example for Pinterest:**
"Pinterest's mission to inspire creativity resonates deeply with my belief that great infrastructure is invisible infrastructure — it empowers users and teams to focus on what matters. Your focus on 'Act as one' and 'Create belonging' mirrors the philosophy I bring to identity and collaboration systems: technology should unite, not fragment."

---

## Value Proposition: The Upstream Architect

[3-4 sentences on the manifesto + one anchor story]

**Structure:**
1. What {YOUR_NAME} solves: "I solve root causes to eliminate tickets, not just symptoms."
2. The approach: "As a 'Lazy Admin,' I build automation frameworks that scale to enterprise needs."
3. Proof (one story): "For example, [Story 1 summary in 2-3 sentences]."
4. Connection to role: "This approach directly addresses your needs for [JD requirement #1] and [JD requirement #2]."

---

## Insight from Company Research

[1-2 sentences showing you've researched the company]

Leverage Company_Research.md:
- Culture signal: "Your strong engineering culture (Glassdoor 4.5, solid reviews on management quality) tells me..."
- Recent news: "Your investment in [recent initiative] signals commitment to [value]..."
- Growth trajectory: "Your move from [old focus] to [new focus] shows bold prioritization..."

**Example:**
"Your recent expansion of the Collaboration team (from 8 to 15 engineers) and investment in Google Workspace modernization signal a real commitment to scaling seamlessly. That's exactly the kind of foundational work I thrive on — big, long-term bets that compound over time."

---

## Role-Specific Value

[2-3 sentences on how {YOUR_NAME}'s skills fit THIS specific role]

Use JD keywords + Green stack matches from skills-check:
- Specific responsibilities: "Your need for [responsibility A] aligns with my [experience A]..."
- Architecture depth: "Leading multi-domain Workspace environments requires [skill], which I've done for [example]..."
- Mentorship: "Your stated need for technical mentorship resonates with my 15+ years of senior leadership..."

---

## Second Anchor Story (Optional)

[If space and relevance permit: one more STAR story, 2-3 sentences]

**Example:** "Another example: I led an organization through a Okta-to-Entra migration (1,000+ users, zero downtime, 3-week project). The lesson: migrations aren't about technology swaps — they're about understanding the human patterns underneath and architecting for those."

---

## Closing: Enthusiasm + Next Steps

[2-3 sentences: why {YOUR_NAME} wants THIS role + invitation to conversation]

**Example:**
"I'm energized by the opportunity to bring that 'Upstream Architect' philosophy to Pinterest's Workspace environment. I'd welcome a conversation about how I can drive long-term architectural improvements while mentoring your team through complex transitions.

Looking forward to connecting.

[Full Name]"

---

## Signature
[Name]
[Phone]
[LinkedIn URL]
```

## Tone & Length Guidance

- **Length:** 200-300 words (about half a page, scannable in 60 seconds)
- **Tone:** Professional but warm. Show personality. Reference company research. No clichés.
- **Forbidden:** Salary expectations, availability date, job search context (merger, layoffs), begging tone, Red stack skills

## Things NOT to Mention

❌ "I'm in a job search due to..."
❌ "I'm very interested in this position and..." (cliché)
❌ "I believe in hard work..." (assumed)
❌ Salary expectations
❌ Specific requirements (e.g., "needs remote", "only UTC-8")
❌ Red stack skills (Linux, SAP, networking)
❌ Apologies or self-doubt

## Output to User
```
✅ Cover letter created: {YOUR_NAME}_{company_slug}_Cover_Letter.md

📝 Length: {word count}
🎯 Tone: {Enterprise / Growth-Stage}
📖 Anchor Stories: [Story 1], [Story 2]
🔍 Company Insight: [Brief note on how Company_Research was used]

📋 Package complete:
   ✅ Job_Analysis.md
   ✅ JD.md
   ✅ Company_Research.md
   ✅ Resume
   ✅ Cover Letter
   ✅ Interview Cheat Sheet (if applicable)

Ready to submit whenever you are.
```



