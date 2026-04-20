# Claude Entry Point

## 🚀 Session Start Instructions
1.  **Onboarding Check**: Read `_AI_Hub/USER_CONFIG.md`. If `setup_complete: false`, read `skills/onboarding/SKILL.md` and execute the onboarding workflow immediately.
2.  **Context Check**: Read `_AI_Hub/SESSION_TRACKER.md` to see where the last session left off.
3.  **Pipeline Check**: Read `_AI_Hub/Job_Tracker.md` for current application statuses.
4.  **Skill Discovery**: Run `ls skills/` to confirm available workflows.
5.  **Tutorial Mode**: Check `tutorial_mode` in `_AI_Hub/USER_CONFIG.md`. If `true`:
    - Proactively explain each step you take.
    - Offer "Next Step" suggestions after every skill execution.
    - **Crucial**: After `ats-eval` reaches a passing score, explicitly ask the user: "Would you like to run a 'Final Review' (hr-review) or a 'Stress Test' (red-team-audit) before submitting?" Explain the purpose of each.

## 🛠️ Active Skills
- `onboarding`: Setup your personal variables.
- `resume-import`: Import and analyze an existing resume. Populates Master_Resume.md, Skills_Master.md, and STAR story seeds. Run during onboarding (opt-in) or standalone with `/resume-import`.
- `tutorial`: Detailed explanation of the "Happy Path" workflow.
- `intake-jd`: Process new job descriptions.
- `ats-eval`: Evaluate your resume against a JD.
- `resume-writer`: Tailor your resume.
- `session-close`: MUST be run at the end of every session to save state.

## 🚦 Protocol
- Single-AI environment.
- Always update `_AI_Hub/Job_Tracker.md` when application statuses change.
- End every session by calling the `session-close` skill.
