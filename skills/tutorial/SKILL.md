---
name: tutorial
description: Explains the "Happy Path" of the job application workflow.
---

# Skill: tutorial

## Purpose
Provide hand-holding and explanations for users new to the Career Companion workflow.

## The Happy Path (Workflow Overview)

1.  **Intake (`intake-jd`)**: You paste a JD. I create a folder in `Applications/` and extract the metadata.
2.  **Analysis (`skills-check`)**: I compare your Master Resume against the JD. I give a Go/No-Go verdict based on your skills and the user's salary floor.
3.  **Research (`company-research`)**: If it's a "Go," I research the company to find culture signals.
4.  **Drafting (`resume-writer`)**: I create a tailored resume using the "Logic Transfer" framing.
5.  **Optimization (`ats-eval`)**: I score the resume. If it's below 85, I auto-edit it up to 3 times to hit the target.
6.  **Final Review (`hr-review`)**: Three AI personas (Recruiter, Manager, Peer) critique the package. (Optional: Prompted in Tutorial Mode).
7.  **Stress Test (`red-team-audit`)**: A ruthless audit to find why you might FAIL. (Optional: Prompted in Tutorial Mode).
8.  **Submission**: You apply!
9.  **Session Close (`session-close`)**: We save everything so the next session is ready to go.

## Tutorial Prompts
If you are ever stuck, you can ask:
- "What should I do next?"
- "Explain the resume-writer skill."
- "How does the salary gate work?"

## Toggling Tutorial Mode
You can turn this off at any time by saying: "Turn off tutorial mode." I will update `_AI_Hub/USER_CONFIG.md` for you.
