---
name: skills-check
description: Evaluate JD against Skills_Master.md using Go/No-Go gate. Assign Tier and match score. Update Job_Analysis.md with verdict and Skills Check section.
---

# Skill: skills-check

## Purpose
The Go/No-Go gate. Compare JD requirements against {YOUR_NAME}'s Green/Yellow/Red skill stacks. Produce a verdict, Tier assignment, and match score.

## Trigger
Runs after `intake-jd` completes (can run in parallel with `company-research`).

## Inputs
- `JD.md` (raw requirements)
- `Career_Portfolio_Master/Skills_Master.md` (authority on Green/Yellow/Red stacks)
- `Career_Portfolio_Master/Master_Resume.md` (for experience mapping)

## Evaluation Framework

### Hard No Triggers (Immediate No-Go)
**Any one of these = No-Go (verdict: "No-Go", tier: 0)**

1. Requires 5+ years senior Linux/AIX admin
2. Requires advanced BGP/OSPF routing engineering
3. Requires C#, Java, C++ software development
4. Requires SAP/Oracle/Salesforce admin expertise
5. Explicit salary < $110,000 (already gated in intake-jd, but double-check)
6. Requires Top Secret/SCI clearance (flag as high lift)

### Green Stack Hits (Accelerators)
**Each presence = +1 point. Scale toward Tier 1 with 4+ hits.**

- AD/Entra ID hybrid identity architecture
- PowerShell automation (scripting, API integration)
- SaaS Ops (Mimecast, Sophos, Trelica, Workato, etc.)
- Lifecycle management / Zero-Touch provisioning
- NOC / On-Call / Incident leadership
- Security hardening (SOC2, HIPAA, etc.)
- Remote-first or hybrid culture fit

### Yellow Stack Flags (Bridge Skills)
**Each presence = -0.5 point. Use "Logic Transfer" framing.**

- Terraform/IaC (frame as "declarative logic")
- Python (frame as "evolving from PowerShell")
- Kubernetes (frame as "conceptual understanding")
- Ansible (frame as "configuration as code parallels")
- SRE / SLI / SLO principles
- Release Management / CI-CD
- Okta (frame as "managed at scale, SME")

### Red Stack Blockers (But Not Hard No)
**Flag as concern but don't auto-reject if only 1-2 minor ones.**

- Senior Linux
- BGP/OSPF
- C# / Java
- SAP / Oracle
- Mainframe
- Deep SQL DBA

## Tier Assignment Logic

| Verdict | Green Hits | Yellow Flags | Tier | Match Score |
|---------|-----------|-------------|------|------------|
| Go | 5+ | 0-1 | 1 | ⭐⭐⭐⭐⭐ (5 stars) |
| Go | 4 | 0-1 | 1 | ⭐⭐⭐⭐⭐ |
| Go | 3-4 | 0-2 | 2 | ⭐⭐⭐⭐ (4 stars) |
| Go | 2-3 | 1-2 | 2 | ⭐⭐⭐⭐ |
| Go | 2-3 | 2-3 | 3 | ⭐⭐⭐ (3 stars) |
| Go | 1-2 | 3+ | 3 | ⭐⭐⭐ |
| No-Go | Any | Any | 0 | ⭐⭐ or ⭐ |
| No-Go | Hard No trigger | - | 0 | ⭐ (1 star) |

## Output: Update Job_Analysis.md

**File:** `Job_Analysis.md` (append + update frontmatter)

**Update Frontmatter:**
```yaml
status: "🟡"               # If Go verdict; "❌" if No-Go verdict
verdict: "Go"              # or "No-Go"
tier: 1                    # or 2, 3, 0
match_score: "⭐⭐⭐⭐⭐"
```

**Status Reference:** See `Career_Portfolio_Master/STATUS_LEGEND.md`
- `🟡` = Skills Approved (ready to create resume)
- `❌` = Not a Good Fit (don't pursue further)

**Append Section:**
```markdown
## Skills Check

### Verdict: GO (Tier 1) | Match Score: ⭐⭐⭐⭐⭐

**Summary:** [1-2 sentences on why this is a strong fit]

### Green Stack Matches
| JD Requirement | {YOUR_NAME}'s Skill | Framing |
|---|---|---|
| Google Workspace Architecture | 8+ years Hybrid Identity (AD/Entra/GWS) | Core expertise, lead level |
| Zero-Touch Provisioning | Lifecycle automation, 1,000+ user migrations | Direct match |
| PowerShell/Automation | Advanced PowerShell (modules, APIs, GAM) | 15+ years, production systems |
| [etc] | | |

### Yellow Stack (Bridge Skills)
| JD Requirement | {YOUR_NAME}'s Bridge | Framing |
|---|---|---|
| [If applicable] | [Conceptual logic / logic transfer] | [Explain bridge] |

### Hard No Analysis
✅ No hard blockers detected.
OR
❌ [If any: explain why it's a No-Go]

### Gap Summary
[2-3 sentences on the biggest skill gaps and how to frame them in a resume]

### ATS Keywords to Target
Extracted from JD (use these in resume-writer):
```
Zero-Touch, Hybrid Identity, Google Workspace, Directory Services, 
SSO/OIDC, MFA, Lifecycle Management, PowerShell, GAM, Admin API, 
Security Policy, DLP, Retention, Access Reviews, ...
```
```

## File Update
- Write frontmatter + append Skills Check section to Job_Analysis.md

## Sync_Log Entry (Auto)
After verdict is final:
```
[HH:MM] Claude → Skills-check: {company} = {Go/No-Go}. Tier: {tier}. Match: {score}.
```

## Output to User

### If Go:
```
✅ Skills-check complete: {company} = GO

🎯 Tier: {tier} | Match: {match_score}

🟢 Green Matches:
- {Hit 1}
- {Hit 2}
- {Hit 3}

🟡 Yellow Flags:
- {Flag 1 (bridge framing)}

📋 Key Gaps:
[1-2 sentences]

👉 Next: Review this summary. If you want to proceed → resume-writer will create tailored resume using ATS keywords above.
```

### If No-Go:
```
❌ Skills-check complete: {company} = NO-GO

❓ Reason:
[Explain which hard blocker or why the match is too low]

🔴 Decision: Archiving this opportunity.

📋 Learnings:
[Brief note on why it didn't fit]
```

## Notes
- This skill is careful not to oversell or fabricate. It uses honest language.
- "Logic Transfer" framing is explicitly documented in Skills_Master.md and should be used consistently.
- If unsure about a skill, default to Yellow (bridge) rather than Green (expert).



