---
title: Autonomous Agent Specifications
date_created: 2026-04-18
purpose: Define autonomous agents for resume optimization, outcome processing, and funnel analysis
---

# 🤖 Autonomous Agent Specifications

These agents run with minimal user interaction, automating repetitive workflows.

---

## Agent 1: ATS Optimizer Agent

**Purpose:** Fully autonomous resume→ATS loop. User says "optimize {company}", agent handles up to 3 cycles.

**Trigger:** User says "optimize {Company}" or "ATS {Company}" after resume is created

**Flow:**

1. **Load Context:**
   - Read: `Applications/{company_slug}/{YOUR_NAME}_{company_slug}_Resume.md`
   - Read: `Applications/{company_slug}/Job_Analysis.md` (get JD keywords, ats_loop_cycle)
   - Read: `Applications/{company_slug}/JD.md` (full requirements)

2. **Invoke ats-eval:**
   - Score resume (0-100)
   - Return feedback: missing keywords, priority edits

3. **Decision Tree:**
   - **If score ≥ 85:** Done. Mark `package_complete: true`. Return success.
   - **If score < 85 AND cycle < 3:** Continue to step 4.
   - **If score < 85 AND cycle ≥ 3:** Stop. Report best score. Ask user.

4. **Invoke resume-writer:**
   - Receive edit list from ats-eval
   - Apply edits (keywords, bullet rewording, emphasis shifts)
   - Increment `ats_loop_cycle` by 1
   - Save updated resume

5. **Loop Back:**
   - Invoke ats-eval again with updated resume
   - Return to step 3

6. **Output to User:**
   ```
   🚀 ATS Optimization Complete
   
   Cycle 1/3: 78 → 82 (added "Zero-Touch Provisioning")
   Cycle 2/3: 82 → 84 (added "Domain Migration")
   Cycle 3/3: 84 → 84 (no further improvement)
   
   Final Score: 84/100 (Target: 85+)
   
   This role is in the "BORDERLINE" zone (79-84). 
   You can:
   a) Apply and monitor closely for recruiter response
   b) Revise manually for strategic reasons (add more specific keywords)
   c) Skip this role and focus on Tier 1 candidates
   
   Recommendation: {your call}
   ```

**Inputs:**
- Resume file (markdown)
- JD.md
- Job_Analysis.md (frontmatter for cycle tracking)

**Outputs:**
- Updated resume (after edits)
- Final ATS score
- Recommendation (apply or skip?)
- Sync_Log entry

**Auto-Stop Conditions:**
- Score ≥ 85 → Done
- Cycle ≥ 3 → Ask user
- User says "stop" → Stop

---

## Agent 2: Outcome Processor Agent

**Purpose:** When user reports a hiring outcome, auto-update all related fields in Job_Analysis.md and sync_log.

**Trigger:** User says things like:
- "Phone screen with {Company} next Tuesday at 2pm"
- "Got rejected from {Company}"
- "{Company} offered me the job"
- "{Company} said no thanks, going with another candidate"
- "Received technical interview request from {Company}"

**Processing:**

1. **Parse User Input:**
   - Extract: company name, outcome type, date (if mentioned)
   - Map to status code: 👤 (phone screen) / 👥 (technical) / 🎯 (final) / 💌 (offer) / 🔴 (rejected) / etc.

2. **Update Job_Analysis.md:**
   ```yaml
   status: "{emoji_code}"
   heard_back: "Yes"
   last_contact_date: "YYYY-MM-DD"
   next_action: "{what user needs to do}"
   ```

3. **Update Sync_Log:**
   ```
   [HH:MM] User → {Outcome}: {Company}. Next: {action}.
   ```

4. **Smart Actions Based on Outcome:**

   **If Phone Screen:**
   - Set status: 👤
   - Ask: "When is the call?"
   - Suggest: "I can prep interview cheat sheet if you want"
   - Set follow_up_date: (if known)

   **If Technical Interview:**
   - Set status: 👥
   - Ask: "When and what topics?"
   - Suggest: interview-prep skill
   - Set follow_up_date: after interview date

   **If Final Round:**
   - Set status: 🎯
   - Ask: "Who are you meeting?"
   - Suggest: final round talking points

   **If Offer:**
   - Set status: 💌
   - Ask: "What's the salary and start date?"
   - Update Sync_Log with offer details
   - Ask: "Are you accepting?"

   **If Rejected:**
   - Set status: 🔴
   - Ask: "What was the reason?" (for learning)
   - Archive application
   - Log reason for pattern analysis

   **If Ghosted (no response after 21+ days):**
   - Set status: ⚠️
   - Archive application
   - Note in Sync_Log

5. **Output to User:**
   ```
   ✅ Status updated: {Company} → {New Status}
   
   📋 Updates made:
   - Status: {new_status}
   - Last contact: {date}
   - Next action: {what_user_does}
   
   💡 Next steps:
   - {suggestion 1}
   - {suggestion 2}
   ```

**Inputs:**
- User message (natural language)
- Job_Tracker.md (to find matching company)
- Job_Analysis.md (to update)

**Outputs:**
- Updated Job_Analysis.md
- Updated Sync_Log.md
- Funnel_Analytics.md (recalculated conversion rates)
- Suggested next action

**Smart Recognition:**
- Recognize company names even if slightly misspelled
- Ask for clarification if ambiguous ("Which {Company}? You have 2 applied.")
- Extract dates in multiple formats ("next Tuesday", "4/25", "tomorrow")

---

## Agent 3: Funnel Analyst Agent (Optional)

**Purpose:** Weekly analysis of application funnel. Identify patterns and trends.

**Trigger:** 
- Run manually: `analyze funnel`
- Or scheduled: Weekly (Sundays) via `/schedule` skill

**Analysis:**

1. **Metrics Recalculation:**
   - Applied → Phone Screen conversion rate
   - ATS score band effectiveness
   - Time-to-response by source
   - Location performance (local vs. remote)
   - Tier performance

2. **Pattern Detection:**
   - "You've applied to 8 roles. 1 phone screen (SS&C). Recruiter-initiated outreach performed best (0-day response)."
   - "ATS scores 85+ (n=1): 100% conversion. ATS scores 79-84 (n=2): 0% conversion."
   - "Local roles (n=1): 1 phone screen. Remote roles (n=4): 0 phone screens. Suggest more local focus?"

3. **Recommendations:**
   - If N ≥ 20: "You have enough data. Here's what correlates with conversion..."
   - If N < 20: "Keep building data. Current sample too small (N={X}) for predictions."
   - "Your ATS process is working: 87/100 → phone screen. Keep that standard."
   - "None of your 79-84 ATS roles converted. Consider 85+ cutoff going forward?"

4. **Output:**
   ```
   📊 Funnel Analysis (Week of 2026-04-18)
   
   Applications: 5 total
   Phone Screens: 1 (20% conversion)
   
   Top Signals:
   - Recruiter-initiated (SS&C): 0-day response ✅
   - Direct apply via job board (others): 4-10 day response
   - ATS 87/100 (SS&C): converted to phone
   - ATS 84/100 (LVT, ASM): no response yet
   
   Recommendation:
   For next batch, prioritize recruiter outreach or referrals. 
   ATS 85+ threshold seems solid. Stick with it.
   
   Sample size: N=5 (too early for firm conclusions, but patterns emerging)
   ```

5. **Update Funnel_Analytics.md:**
   - Recalculate conversion tables
   - Update patterns
   - Add confidence level (N=5 vs. N=20)

**Inputs:**
- Job_Tracker.md
- All Job_Analysis.md files
- Funnel_Analytics.md (previous analysis)

**Outputs:**
- Updated Funnel_Analytics.md
- Weekly summary
- Actionable recommendations

---

## Agent 4: Job Scraper MCP (Reference)

**Status:** Optional. Currently using WebFetch (sufficient).

**Purpose:** If set up, auto-extract JD metadata from URLs without manual parsing.

**Capability:**
- Input: LinkedIn/Indeed URL
- Output: Structured JSON with:
  - company, title, salary, location, closing_date
  - Full JD text (cleaned, no UI noise)
  - Contact/recruiter info (if visible)

**How to Set Up (if needed):**
1. Check if Anthropic has official Job Scraper MCP
2. If not, configure web scraper MCP (Playwright-based) to extract JD patterns
3. Integrate into intake-jd as optional first step

**Current Workaround:**
- User pastes JD text or URL
- Claude uses WebFetch to pull content
- intake-jd manually extracts metadata
- Sufficient for 1-2 JDs/week

**When to Invest in MCP:**
- After N=50+ applications (time savings become material)
- Or if you're batch-processing 5+ JDs at once

---

## Implementation Order

1. **🟢 Ready Now (Phase 3):**
   - ATS Optimizer Agent → Use Claude to run autonomously
   - Outcome Processor Agent → Use Claude to parse + update fields
   - Funnel Analyst Agent → Use Claude weekly or on demand

2. **🟡 Optional (Future):**
   - Job Scraper MCP → Set up if WebFetch becomes bottleneck
   - Schedule funnel analyst to run weekly automatically

3. **🔴 Not Yet:**
   - Anything requiring external APIs or private data

---

## How to Invoke Agents

**From Claude:**
```
/optimize SS&C          → Runs ATS Optimizer Agent
/outcome {company}      → Runs Outcome Processor Agent (guides you)
/analyze funnel         → Runs Funnel Analyst Agent
```

**From User (Natural Language):**
```
"Optimize the SS&C resume"  → Claude parses, runs ATS Optimizer Agent
"Got a phone screen from LVT for Tuesday"  → Claude parses, runs Outcome Processor
"Analyze my funnel"     → Runs Funnel Analyst Agent
```

---

## Notes

- **Autonomy Level:** High. Agents run with minimal interruption, return clean results.
- **Human Review:** User can still accept/reject agent suggestions before committing.
- **Fallback:** If agent unsure, it asks user clarifying questions rather than guessing.
- **Safety:** All agents read-only except updates to Job_Analysis.md and Sync_Log (tracked, reversible).

---

---

## Agent 4: Career Director (Orchestrator)

**Purpose:** Strategic command center providing holistic pipeline oversight. Proactively manages multiple applications, surfaces insights, and coordinates specialized agents.

**Trigger:** User says `/career-director`, "What should I work on today?", "Review my pipeline", or "Career status"

**Capabilities:**

1. **Pipeline Intelligence:**
   - Reads ALL `Applications/*/Job_Analysis.md` files
   - Computes pipeline health: applications by status, time-to-response, conversion rates
   - Identifies: overdue follow-ups, stalled applications (14+ days no response), tier distribution

2. **Proactive Insights:**
   - "3 applications are 14+ days old with no response — time to follow up or move on?"
   - "Your Tier 1 remote roles are converting 60% to phone screen. Double down there."
   - "You have 8 pending applications; no new intake this week. Ready for fresh target research?"

3. **Strategic Recommendations:**
   - Tier allocation: "Suggest 70% effort on Tier 1, 20% Tier 2, 10% exploratory"
   - Time management: "Follow-ups take 20 min, net payoff is $8k salary increase per conversion. Prioritize these."
   - Skill development: "ServiceNow is a gap in 3 high-value Tier 1 roles. Learning this could unlock $500k+ in offers."

4. **Agent Delegation:**
   - Can invoke any skill or specialized agent as needed
   - Routes user requests to appropriate division (see architecture below)
   - Coordinates multi-agent workflows (e.g., "optimize all Tier 1 resumes in parallel")

5. **Architecture Awareness:**
   - Understands the division structure (see below)
   - Routes tasks intelligently: "That's a Content Studio question. Invoking resume-writer..."
   - Maintains cross-division consistency

**Output:**
```
🎯 Career Director Status Brief

📊 Pipeline Health:
  - 8 Active Applications (1 phone screen, 3 awaiting response, 4 newly submitted)
  - Tier 1: 3 applications (avg ATS: 87/100, conversion: 67% to phone)
  - Tier 2: 3 applications (avg ATS: 79/100, conversion: 33% to phone)
  - Tier 3: 2 applications (exploratory, low priority)

⚠️ Action Items (Due This Week):
  - URGENT: Follow up SS&C (14 days, last contact 4/18)
  - DUE 4/25: Netflix follow-up check-in
  - DUE 4/27: LVT & ASM follow-ups

🚀 This Week's Recommendations:
  1. Spend 20 min on SS&C follow-up (highest conversion signal)
  2. Optimize 2 pending resumes to 85+ ATS (low-hanging fruit)
  3. Research 3 new companies in your Tier 1 target (pipeline refresh)

📈 Conversion Funnel Snapshot:
  - Applied → Phone Screen: 33% (1/3 with responses)
  - Phone Screen → Technical: TBD (1 in progress)
  - Overall ATS Strength: 82/100 avg

🎤 Ready for interviews? Run /interview-prep to prep for ongoing phone screens.
```

---

## Career Command Architecture

The full system is organized as a "company structure" with specialized divisions, all coordinated by the Career Director:

```
🎯 Career Director (Orchestrator)
   Purpose: Strategic oversight across ALL applications simultaneously
   Commands: /career-director, "What should I work on today?"
   Can invoke: Any skill or agent
   Can see: All Job_Analysis.md, Sync_Log, Skills_Master.md, full pipeline
   
├── 📊 Intelligence Division
│   Skills: intake-jd, skills-check, company-research
│   Role: Evaluate opportunities — should we pursue this?
│   Output: Go/No-Go verdict, Tier assignment, company viability
│
├── ✍️ Content Studio
│   Skills: resume-writer, cover-letter, hr-review
│   Role: Create and validate application materials
│   Pipeline: Write → ATS-Eval Loop → HR-Review → Submit-Ready
│
├── ✅ Quality Control
│   Skills: ats-eval (RealWorld methodology)
│   Role: Validate content meets mechanical requirements
│   Output: 0-100 score, keyword feedback, optimization edits
│
├── 🎤 Interview Coaching
│   Skills: interview-prep
│   Role: Prepare for live conversations
│   Output: Cheat sheet, STAR stories, behavioral Q&A, logistics
│
├── 🤝 Relationship Management
│   Skills: follow-up-templates, outcome-processor (TO BUILD)
│   Role: Manage ongoing relationships with hiring teams
│   Output: Follow-up messages, status updates, outcome parsing
│
└── 📈 Analytics
    Skills: funnel-analyst, session-close
    Role: Learn from outcomes; improve the system
    Output: Conversion rates, hiring signal patterns, recommendations
```

**Division Interaction Patterns:**
1. **Intake Flow:** Intelligence Division → Content Studio (if Go verdict)
2. **Optimization Loop:** Content Studio ↔ Quality Control until 85+ ATS
3. **Submission Prep:** Quality Control → HR Review → submit
4. **Post-Submit:** Relationship Management + Analytics tracking
5. **Strategic Review:** Analytics surfaces patterns → Career Director recommends next focus

**This is a spec. Implementation will be phased:**
- Phase 1 (COMPLETE): All pipeline skills built (intake → skills-check → company-research → resume-writer → ats-eval → cover-letter → interview-prep → follow-up-templates)
- Phase 2 (IN PROGRESS): Add hr-review skill + Career Director spec (this file)
- Phase 3 (NEXT): Build Career Director agent that orchestrates everything
- Phase 4 (FUTURE): Build Outcome Processor agent + true multi-agent coordination

---

## Future: Gemini Agents

Once these are stable, Gemini can run parallel agents:
- Gemini runs Outcome Processor
- Claude runs ATS Optimizer
- Both update shared Job_Tracker without lock contention


