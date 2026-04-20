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
<!-- Entries added by session-close for non-Obsidian visibility -->
