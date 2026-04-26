# Job Tracker Dashboard

Master list of all applications and their current status, powered by Dataview.

## 📊 Pipeline Overview

```dataview
TABLE 
    company as Company, 
    role as Role, 
    status as Status, 
    tier as Tier, 
    match_score as Match, 
    ats_score as ATS, 
    follow_up_date as "Follow-up"
FROM "Applications"
WHERE type = "job_analysis"
SORT tier ASC, status DESC
```

## 📅 Upcoming Follow-ups

```dataview
TASK
FROM "Applications"
WHERE follow_up_date <= date(today) + dur(3 days)
```

---

## 🗒️ Manual Tracking (Backup)

| Company | Role | Slug | Status | ATS | HR | Follow-up Due |
|---------|------|------|--------|-----|----|---------------|
| Acme Federal Credit Union | Identity Engineer | `acme-federal-credit-union-identity-engineer` | 📦 Ready to Apply | — | submit | Run `career apply` |
| Beacon Health Systems | Endpoint Engineer | `beacon-health-systems-endpoint-engineer` | 🔵 Applied | 65.0 BORDERLINE | submit | 2026-05-03 |
| Smoke Round3 Co | Identity Engineer | `smoke-round3-co-identity-engineer` | 📦 Ready to Apply | 65.0 BORDERLINE | submit | 2026-05-03 (fixture) |
