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

| Company | Role | Status | Tier | ATS Score | Last Contact | Follow-up Due |
|---------|------|--------|------|-----------|--------------|---------------|
| Acme Federal Credit Union | Identity Engineer | 📝 Tailored | 0 | — | — | Run `career apply` |
| Beacon Health Systems | Endpoint Engineer | 📋 Intake Complete | 0 | — | — | Run `career apply` |
| Smoke Round3 Co | Identity Engineer | 👤 Phone Screen | 0 | 65.0 BORDERLINE | — | 2026-04-30 (fixture) |
