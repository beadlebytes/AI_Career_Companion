# AI Protocol & Operations

This document defines the operational protocols for the career transition project.

## 🚦 AI SESSION MANAGEMENT

**Approach:** This is a single-AI environment. To maintain context across sessions and ensure token efficiency, follow the session tracking protocol.

**Skill Discovery Rule:**
- **Dynamic Discovery:** At the start of every session, run `ls skills/` to find available workflows.
- **Reference:** Use `_AI_Hub/SESSION_TRACKER.md` to see previous session history.

## 🔔 AUTO-LOGGING SOP: Session Tracking

**End every session by running the `session-close` skill. This automatically:**
1. Summarizes accomplishments.
2. Updates `_AI_Hub/SESSION_TRACKER.md`.
3. Updates `_AI_Hub/Job_Tracker.md` (manual table).
4. Provides a clean handoff for the next session.

## Always Read First (Startup Protocol)

At the start of every session:
1. Read `_AI_Hub/USER_CONFIG.md` — If `setup_complete: false`, run the `onboarding` skill immediately.
2. Read `_AI_Hub/SESSION_TRACKER.md` — To see where the last session left off.
3. Check `_AI_Hub/Job_Tracker.md` (Dataview Dashboard) for application pipeline status.
4. See **REFERENCES.md** for the complete index of all source documents.

## 📋 Follow-Up Check (Every Session)

Before taking major actions:
- Check `Job_Tracker.md` or `Job_Tracker.base` for any applications where:
  - `follow_up_date <= today AND follow_up_sent == false`
  - If found: Surface a reminder to the user
  - Example: "{Company} follow-up due today. Last action: Applied on {date}. Suggested: Send LinkedIn message to {contact_person}."

## Obsidian Architecture (The "Career Operating System")

The workspace is organized as an Obsidian Vault with Maps of Content (MOCs):
- **[[000 - Home]]**: Central Dashboard.
- **[[100 - Career Strategy MOC]]**: Strategy & Roadmap.
- **[[200 - Skills & Experience MOC]]**: Resume, Skills, STAR stories.
- **[[300 - Applications MOC]]**: Active Job Tracker (Powered by Dataview).
- **[[400 - Recruiter MOC]]**: CRM for Networking.

## Professional Positioning

**The Persona:** [User Persona from _AI_Hub/USER_CONFIG.md]
**Target Roles:** [Target Roles from _AI_Hub/USER_CONFIG.md]
**Salary Targets:** [Floor and Aspiration from _AI_Hub/USER_CONFIG.md]

## The Go/No-Go Gate

Before generating any application package for a new job description, evaluate it against `Career_Portfolio_Master/Skills_Master.md`:

- **Green Light:** JD emphasizes Hybrid Identity (AD/Entra ID/GWS), PowerShell automation, SaaS Ops, Endpoint Management, or NOC/MIM leadership.
- **Yellow (Bridge Skills):** SRE principles, IaC/Terraform, Release Management, Okta — frame as "Conceptual Logic" or "Learning."
- **Hard Pass:** Requires 5+ years of Linux/AIX, advanced BGP/OSPF networking, Software Development (C#/Java), SAP/Oracle, or roles paying under $110k.

## Application Package Template

Each application in `Applications/<Company>/` should contain:
- `Job_Analysis.md` — Go/No-Go verdict, skill gap analysis, and tailoring strategy
- `<Name>_Custom_Resume.md` — Tailored version of the master resume
- `<Name>_Cover_Letter.md` — Tailored cover letter using the "Upstream Engineering" manifesto framing
- `<Name>_Outreach_Strategy.md` — LinkedIn/network bypass strategy (if applicable)
- `<Name>_Interview_Cheat_Sheet.md` — STAR stories mapped to the specific JD (for Tier 1 roles)

## 🏷️ Strategic Framing Rules

- **Okta:** Frame as "managed Okta at scale" (SME), NOT "migrated away from Okta" — avoids ATS filters.
- **[Your University]:** Mention [Your University] without specifying "In Progress" or completion status.
- **IaC/Terraform:** Use "Conceptual Logic" or "Logic Transfer" framing — do not claim direct hands-on experience.
- **Identity roles:** Heavily emphasize Entra ID, Hybrid Identity, and "Zero-Touch" automation lifecycle.
- **The "Stabilizer" Persona:** Use for federal/high-stakes roles — 25+ years, Security+ (IAT II), NOC leadership of 14 engineers.

## 📝 Resume Fabrication Rules (Strict)

**Golden Rule:** If you can't credibly explain it in a phone screen, don't write it on the resume.

### ALLOWED (Honest)
✅ Reorder bullets to match JD priority  
✅ Compress or expand bullet text for clarity  
✅ Use "Logic Transfer" framing for Yellow stack (documented in Skills_Master.md)  
✅ Emphasize relevant experience, downplay less relevant  
✅ Use exact JD phrases/keywords in describing actual work performed  
✅ Adjust role titles in header to match JD title (standard practice)  

**Example:** "Designed infrastructure-as-code configurations (Terraform logic)" ← OK if you understand the concept  
**Example:** "Led zero-touch provisioning automation, reducing manual labor by 90%" ← OK if you did this  

### NOT ALLOWED (Fabrication)
❌ Claim hands-on experience with tool X if you've never used it  
❌ Claim production experience if you only did training or POC  
❌ Add certifications not in master resume  
❌ Invent metrics or numbers not supported by real work  
❌ Future tense ("will learn", "planning to implement")  
❌ Claim Ansible production automation if not in master resume  
❌ Claim advanced Kubernetes beyond "conceptual understanding"  
❌ Claim "Okta Workflows" expertise (use "managed at scale" instead)  

**Example:** ❌ "Expert in Terraform deployments" (if you've never deployed to prod)  
**Example:** ❌ "Led Python automation initiatives" (if your Python is via AI assistance only)  

### "Logic Transfer" Framing (Yellow Stack Only)

Use ONLY if:
1. You understand the architectural logic (declarative vs. procedural, etc.)
2. You could explain it in a phone screen
3. You have 0-6 months hands-on experience with the tool

**Good framing:**
- "Infrastructure-as-code configuration (Terraform logic)"
- "Ansible configuration management principles"
- "Kubernetes orchestration concepts applied to infrastructure"

**Red flag framing (don't use):**
- "Expert in" + yellow stack
- "Led" + tool with no hands-on time
- "Architected" + tool you barely know

### The Phone Screen Test

Before finalizing any resume claim:
- **Ask yourself:** "If a hiring manager asks about this in a phone screen, can I speak credibly for 5+ minutes?"
- **If no:** Soften the framing or remove it
- **If yes:** You're good to go

---

## 📊 Status & ATS Tracking (Single Sources of Truth)

**Status Codes:** See `Career_Portfolio_Master/STATUS_LEGEND.md` for the complete 13-stage hiring pipeline with emoji definitions and transition rules.

**ATS Methodology:** See `Career/skills/ats-eval/SKILL_RealWorld.md` for real-world ATS methodology (literal keyword matching, strict scoring).
- Threshold: 85+ = likely ATS pass; 79-84 = borderline risky; <79 = below viability

**ATS Optimization Loop:** The auto-ATS loop (resume ↔ ats-eval) is capped at **3 cycles** per JD. If the score remains <85 after 3 attempts, the AI must stop and ask the user for strategic input rather than burning tokens on marginal gains.

**Model Routing & Token Safety:**
To optimize cost and context efficiency, assign tasks to model tiers:
- **Tier 1 (Flash/Haiku/Small):** Use for `intake-jd`, `ats-eval` (mechanical keyword matching), `company-research`, and `funnel-analyst`. These are high-volume/low-nuance tasks.
- **Tier 2 (Pro/Sonnet/Large):** Use for `resume-writer`, `hr-review`, and `interview-prep`. These require high-nuance strategy, narrative alignment, and persona simulation.
- **The "Pro Tax" Rule:** Never use a Tier 2 model for mechanical extraction or formatting tasks that a Tier 1 model can solve.
- **Context Protection:** When processing a new JD, the AI should only read `Skills_Master.md` and the **specific** `Applications/{current_company}` folder. Do not read the entire vault unless performing a global `funnel-analyst` or `career-director` audit.

**Application Tracking:** See `Career_Portfolio_Master/Job_Tracker.md` for current status of all applications.

**References:** See `REFERENCES.md` for the complete index of all application materials and documents.




