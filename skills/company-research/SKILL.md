---
name: company-research
description: Research company culture, financial health, layoff risk, and red flags. Creates Company_Research.md with Glassdoor data, recent news, and viability signals.
---

# Skill: company-research

## Purpose
Deep-dive research on the hiring company to surface culture fit and financial stability.

## Trigger
Runs **only after `skills-check` returns Go verdict**. If `skills-check` returns No-Go, company-research is skipped (token-saving optimization).

## Inputs
- [[JD]] (company name, industry context)
- [[Job_Analysis]] (metadata already extracted)

## Research Targets

### Primary Sources
1. **Glassdoor** (if available via web search)
   - Company rating (0-5 scale)
   - Recent employee reviews (last 12 months)
   - Common themes: management quality, work-life balance, remote culture, pay fairness
   
2. **Recent News** (last 18 months)
   - Funding rounds, IPO, acquisitions
   - Layoffs or hiring freezes
   - Product launches or pivots
   - Financial reports (if public)

3. **LinkedIn Company Page**
   - Employee count trend
   - Growth rate signals
   - Location distribution
   - Recent hires/departures (if visible)

4. **Company Website/Blog**
   - Mission/values alignment with "Upstream Architect" persona
   - Engineering/infrastructure investment signals

### Hiring Signals (Optional, but useful)

**Purpose:** Understand if company is actively hiring and if there are alternative roles

**Research:**
1. **LinkedIn Company Page:**
   - How many open roles (total, in last 30 days)?
   - Infrastructure/systems team size and growth
   - Recent hires in target roles
   - Hiring velocity (quick / slow hiring process?)

2. **Similar Roles from Same Company:**
   - Are there other infrastructure/systems engineering roles open?
   - Do they match your tier/salary expectations?
   - Alternative paths (SRE, Release Engineer, Architect)?

3. **Hiring Timeline Signals:**
   - When was this JD posted?
   - How long does company usually hire (30/60/90 days)?
   - Is there urgency (active recruiter, closing date stated)?

**Store in [[Company_Research]]:**
```
## Hiring Signals

**Open Roles (Infrastructure team):**
- 3 roles open in last 30 days (Systems Engineer, SRE, Platform Architect)
- Avg time to hire: 45 days (per Glassdoor)

**Similar Tier 1 Roles:**
- SRE Manager (remote, $140-180k) — also posted 4/14
- Platform Architect (hybrid, $130-160k) — posted 3/20

**Hiring Velocity:** Active (recruiter reached out same day for this role)
```

### Scoring Framework

**Glassdoor Rating:**
- ≥ 4.0 = Strong culture signal
- 3.5-3.9 = Mixed, depends on review themes
- 3.0-3.4 = Caution
- < 3.0 = Red flag

**Culture Signal** (final category):
- **Positive** (proceed confidently)
  - Glassdoor ≥ 3.8 AND recent reviews mention "good management" or "engineering quality"
  - No major layoffs in last 12 months
  - Hiring for growth (not retrenchment)
  
- **Mixed** (proceed, but eyes open)
  - Glassdoor 3.5-3.7
  - Recent layoffs but company is recovering
  - Good engineering culture but management churn
  
- **Caution** (proceed if Tier 1 fit only)
  - Glassdoor 3.0-3.4
  - Recent layoffs ongoing or reputational issues
  - High employee turnover in eng teams
  
- **Red Flag** (hard stop unless user overrides)
  - Glassdoor < 3.0
  - Mass layoff in last 6 months
  - Legal issues or serious ethical concerns
  - Sustained toxic culture reviews

**Layoff Risk:**
- **Low**: No layoffs in 18 months, stable hiring
- **Medium**: 1-2 small layoffs, now recovering
- **High**: Recent or ongoing layoffs, shrinking headcount
- **Unknown**: Insufficient public data

## Output: [[Company_Research]]

**File:** `Applications/{company_slug}/Company_Research.md`

```yaml
---
type: company_research
company: {company}
research_date: YYYY-MM-DD
glassdoor_rating: 4.2
culture_signal: "Positive"
layoff_risk: "Low"
tags:
  - research
---
```
# Company Research: {company}

## Quick Summary
{2-3 sentences: what company does, stage, why this role exists, growth trajectory}

## Culture Assessment

**Glassdoor Rating:** {rating}/5.0

**Recent Review Themes:**
- {theme 1}: {example quote or summary}
- {theme 2}: {example quote or summary}
- {theme 3}: {example quote or summary}

**Management Quality:** {observation from reviews}

**Remote Culture:** {how remote work is treated per reviews}

**Engineering Investment:** {signals about infrastructure, tooling, tech quality}

## Financial Health

**Company Stage:** {Startup / Growth / Mature / Declining}

**Recent News:**
- {Funding round, if applicable}
- {M&A activity, if applicable}
- {Product/strategy news, if applicable}

**Growth Signals:**
- Employee count: {trend}
- Hiring pace: {Active growth / Steady / Slowing / Freezing}
- Geographic expansion: {Yes/No}

## Layoff / Stability Risk

**Timeline:** {Last 18 months}

**Risk Level:** {Low / Medium / High / Unknown}

**Details:**
- {Any layoffs or reorg?}
- {When?}
- {How many affected?}
- {Recovery or ongoing impact?}

## Hiring Signals (Opportunity Assessment)

**Open Infrastructure Roles (past 30 days):**
- {N} total roles from company
- {list other roles if applicable}

**Hiring Timeline:**
- Posted: {date}
- Avg days-to-hire: {X}
- Recruiter engagement: {active / passive}

**Similar Tier 1 Roles:**
- {Role 1: {title}, salary range}
- {Role 2}

**Assessment:** Is company actively hiring? Are there alternatives if this specific role doesn't pan out?

## Red Flags

{List any hard stops:}
- ❌ {if any exist}

{Or:}
- ✅ No major red flags detected

## Bottom Line

> [!success] Culture Signal: {Positive / Mixed / Caution / Red Flag}
> 
> {One-sentence recommendation for {YOUR_NAME}'s consideration}
> 
> Hiring Activity: {Active / Moderate / Slow}
```

## Sync_Log Entry (If Red Flag Found)
Only log if culture signal is Caution or Red Flag:
```
[HH:MM] Claude → Company-research: {company} = {culture_signal}. {Reason}
```

## Output to User
```
✅ Company research complete for {company}

🏢 Culture Signal: {Positive / Mixed / Caution / Red Flag}
📊 Glassdoor: {rating}/5.0
🔄 Layoff Risk: {Low / Medium / High}
```

If Red Flag: Prominent alert before proceeding to skills-check.


