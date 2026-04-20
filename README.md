# The Career Companion: Your AI-Powered Job Search Assistant

Welcome to The Career Companion, a project designed to streamline and supercharge your job search using AI, Obsidian, and a structured workflow. This repository provides a template and methodology for navigating the job market efficiently, from initial job description analysis to tailored application materials.

---

## 🚀 What This Project Is

This is a collection of markdown documents and AI agent configurations designed to help you:
*   **Analyze Job Descriptions:** Quickly understand requirements and identify skill matches.
*   **Tailor Your Application:** Create customized resumes and cover letters that speak directly to ATS systems and hiring managers.
*   **Manage Your Pipeline:** Track your applications, follow-ups, and interview stages effectively.
*   **Leverage AI:** Utilize AI agents (like Gemini CLI or Claude) to automate repetitive tasks and gain insights.
*   **Organize Your Career Assets:** Use Obsidian's knowledge management features to keep all your career-related information in one place.

---

## 🎯 Who Is This For?

This project is ideal for job seekers who:
*   Want to apply for roles that require tailored applications and a deep understanding of keywords.
*   Are comfortable using AI tools for tasks like writing and analysis.
*   Prefer an organized, knowledge-management approach to their job search using Obsidian.
*   Seek to position themselves effectively in the job market by highlighting relevant skills and framing their experience strategically.

---

## 🛠️ Prerequisites

Before you begin, ensure you have the following installed and configured:

1.  **AI CLI Tool:** You'll need access to either Gemini CLI or Claude. Follow their respective installation and configuration guides.
    *   **Gemini CLI Setup:** [Link to Gemini CLI setup instructions - *User needs to provide this*]
    *   **Claude Setup:** [Link to Claude setup instructions - *User needs to provide this*]
2.  **Obsidian:** A free, powerful knowledge management application. Download it from [obsidian.md](https://obsidian.md/).
3.  **Git:** For cloning this repository and managing your project files. Install Git from [git-scm.com](https://git-scm.com/).

---

## ⚙️ Setup Instructions

Follow these steps to set up your Career Companion:

1.  **Clone the Repository:**
    ```bash
    git clone [URL of this repository]
    cd AI_Career_Companion
    ```
    *(Replace `[URL of this repository]` with the actual Git URL)*

2.  **Open in Obsidian:**
    *   Launch Obsidian.
    *   Click "Open another vault" and select the `AI_Career_Companion` folder you just cloned.

3.  **Configure AI CLI & Persona:**
    *   **Initiate Interactive Setup:** Open `GEMINI.md` (or `CLAUDE.md` if using Claude). Follow the instructions to initiate an AI-guided setup interview by prompting your AI CLI (e.g., "Help me set up The Career Companion. I want to define my professional persona and configure the templates for my job search.").
    *   **AI Will Guide You Through:**
        *   **Personal Information:** Your name, preferred AI CLI, and primary career goal.
        *   **Persona Definition:** An interview to help you articulate your professional identity (strengths, values, aspirations, work style).
        *   **Template Customization:** Guidance on replacing placeholders in master files (resume, skills, STAR stories) based on your persona.
    *   *Note:* Ensure `SHARED_PROTOCOL.md` is understood as the core rule set.

4.  **Explore Core Documents:**
    *   Read `SHARED_PROTOCOL.md`: This defines the fundamental rules, AI coordination, and strategic framing for your job search. **This is your single source of truth.**
    *   Read `REFERENCES.md`: This is an index of all other important documents.
    *   Review `_AI_Hub/AGENT_SPECS.md` for general AI agent capabilities and specifications.

5.  **Install Skills:**
    *   The `skills/` directory contains various AI-powered workflows. These may need to be installed or referenced by your AI CLI depending on its configuration. Refer to the `SKILL.md` files within each skill's subdirectory for specific usage instructions.

---

## 🧠 Core Concepts & Philosophy

*   **Personalized Professional Persona:** You will define your own unique professional identity during the initial AI-guided setup. This persona should reflect your core strengths, career aspirations, and preferred work style, allowing you to present a consistent and compelling narrative across all your applications. The "Upstream Architect" and "Stabilizer" are examples of effective personas that can be adapted.
*   **Strategic Framing:** Adhere strictly to the framing rules in `SHARED_PROTOCOL.md` to ensure your experience is presented effectively for ATS systems and recruiters.
*   **Maps of Content (MOCs):** The `Career_Portfolio_Master` directory utilizes an Obsidian MOC structure (Home, Strategy, Skills, Applications, Recruiters) to organize your career assets.
*   **ATS Methodology:** Understand that ATS systems often perform literal keyword matching. Your tailored applications must incorporate keywords directly from the job description. Refer to `SHARED_PROTOCOL.md` for ATS guidance.
*   **Dynamic Skill Discovery:** Always check the `skills/` directory for available workflows rather than assuming hard-coded lists.

---

## 🎬 Workflow Walkthrough

This section outlines the typical process of using The Career Companion for a new job application.

### Workflow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Find JD                                                  │
│    (Paste into AI CLI)                                      │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Intake Job Description                                   │
│    AI extracts metadata & creates Job_Analysis.md           │
│    Status: 📋 Intake Complete                               │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Skills Check (Go/No-Go)                                  │
│    AI compares JD requirements vs your skills               │
│    Status: 🟡 Skills Approved OR ❌ Not a Good Fit          │
└────────────────┬────────────────────────────────────────────┘
                 │
      ┌──────────┴──────────┐
      │                     │
      ▼ GO                  ▼ NO-GO
   Continue            Skip application
      │                     │
      ▼                     └─→ End
┌─────────────────────────────────────────────────────────────┐
│ 4. Tailor Resume & Cover Letter                             │
│    AI customizes to JD, optimizes for ATS                   │
│    Status: 🟢 Resume Ready                                  │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. ATS Evaluation                                           │
│    AI predicts ATS pass rate using keyword matching         │
│    Status: ✅ PASS | ⚠️ BORDERLINE | ❌ FAIL                │
└────────────────┬────────────────────────────────────────────┘
                 │
      ┌──────────┼──────────┐
      │          │          │
      ▼          ▼          ▼
    PASS    BORDERLINE    FAIL
      │          │          │
      │          └────┬─────┘
      │               │
      │          (Loop up to 3x
      │           to optimize)
      │               │
      └───────┬───────┘
              │
              ▼
┌─────────────────────────────────────────────────────────────┐
│ 6. You Submit Application                                   │
│    Update status to 🔵 Applied + follow_up_date             │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│ 7. Follow-up & Interview Tracking                           │
│    Use follow-up templates, track status changes            │
│    Statuses: ⏳ Awaiting | 🟣 Recruiter | 👤 Phone Screen   │
└─────────────────────────────────────────────────────────────┘
```

---

### Step 1: Intake a New Job Description (JD)

*   **Action:** When you find a new job posting, paste the raw JD text into your AI CLI prompt (e.g., Gemini/Claude).
*   **AI Task:** The AI will extract key metadata (company, role, salary, location, JD link), save the full JD to `Applications/{COMPANY_SLUG}/JD.md`, and then invoke the `intake-jd` skill.
*   **Output:** A new `Applications/{COMPANY_SLUG}/Job_Analysis_TEMPLATE.md` will be created and populated with initial findings. The status will be set to `📋 Intake Complete`.

### Step 2: Skills Check & Go/No-Go Decision

*   **AI Task:** The AI will run `skills-check` on the `Job_Analysis.md` file, comparing the JD requirements against your templated skills in `Skills_Master.md`.
*   **Output:** The AI will provide a verdict (Go/No-Go) and potentially a Skills Tier. If it's a "Go", the status is updated to `🟡 Skills Approved`. If "No-Go", it's marked `❌ Not a Good Fit`.

### Step 3: Resume & Cover Letter Tailoring

*   **AI Task:** If the verdict is "Go", the AI will use the `resume-writer` skill to tailor your master resume (`Master_Resume.md`) to the specific JD. It will also generate a cover letter using the `cover-letter` skill.
*   **Output:** New files like `Applications/{COMPANY_SLUG}/{YOUR_NAME}_Custom_Resume.md` and `Applications/{COMPANY_SLUG}/{YOUR_NAME}_Cover_Letter.md` are created. Status updates to `🟢 Resume Ready`.

### Step 4: ATS Evaluation & Optimization

*   **AI Task:** The `ats-eval` skill analyzes your tailored resume against the JD using strict keyword matching to predict ATS pass rates.
*   **Output:** An ATS score and verdict (`✅ PASS`, `⚠️ BORDERLINE`, `❌ FAIL`). The `Job_Analysis.md` file is updated.
*   **Optimization Loop:** If the score is borderline or failing, the AI may offer to re-run the `resume-writer` and `ats-eval` loop up to 3 times, as defined in `SHARED_PROTOCOL.md`.

### Step 5: Application Submission & Tracking

*   **Action:** You manually submit your application.
*   **Your Action:** Update the `status` in `Applications/{COMPANY_SLUG}/Job_Analysis.md` to `🔵 Applied`. Record the `applied_date` and set the `follow_up_date` (typically 7 days later).
*   **AI Task:** The system can automatically remind you of follow-ups due.

### Step 6: Follow-up and Interview Process

*   **AI Task:** Use the `follow-up-templates` skill to generate personalized follow-up messages.
*   **Your Actions:** Update status codes (`⏳ Awaiting Response`, `🟣 Recruiter Contact`, `👤 Phone Screen`, etc.) as you progress. Use `interview-prep` skill for interview practice.

---

## 📂 Project Structure Overview

*   **`_AI_Hub/`**: Contains core AI configuration and status references.
*   **`Career_Portfolio_Master/`**: Your central hub for master documents like skills, status legend, and resume templates.
*   **`_templates/`**: Holds generic templates for files like `Job_Analysis.md`.
*   **`Applications/`**: Where you'll manage individual job applications, each with its own analysis file.
*   **`GEMINI.md` / `CLAUDE.md`**: Your AI CLI configuration files.
*   **`SHARED_PROTOCOL.md`**: The foundational rules for working with AI agents.
*   **`REFERENCES.md`**: An index of all project documents.
*   **`Career_Portfolio_Master/Extracted_STAR_Stories_Master.md`**: For building your behavioral story bank.
*   **`skills/`**: Contains the AI-powered workflows.

---

## 💡 Customization Guide

1.  **AI CLI Configuration:**
    *   Open `GEMINI.md` (or `CLAUDE.md`).
    *   Follow the instructions within this file and the "Interactive Setup Assistant" section of this README to configure your AI CLI and define your professional persona.
2.  **Master Resume Template:**
    *   Open `Career_Portfolio_Master/Master_Resume.md`.
    *   Replace all bracketed text `[...]` with your own professional details. Focus on quantifiable achievements using the STAR method.
3.  **Master Skills Template:**
    *   Open `Career_Portfolio_Master/Skills_Master.md`.
    *   Fill in your Expert, Evolving, and Hard No skills. Define your preferred titles, salary, and strategic framing.
4.  **STAR Stories Master:**
    *   Open `Career_Portfolio_Master/Extracted_STAR_Stories_Master.md`.
    *   Populate each STAR story section with your own experiences, ensuring measurable results.
5.  **Job Analysis Template:**
    *   When you analyze a new JD, copy `_templates/Job_Analysis_TEMPLATE.md` to `Applications/{COMPANY_SLUG}/Job_Analysis.md` and fill in the details.

---

## 🚀 Interactive Setup & Tutorial

To make your initial setup as smooth as possible, we've automated the onboarding process.

1.  **Onboarding**: Run the `onboarding` skill to set your target salary, roles, and toggle **Tutorial Mode**.
2.  **Tutorial Mode**: If enabled, the AI will proactively explain each step of the workflow as you use it.
3.  **Happy Path**: Follow the guided path from `intake-jd` to `session-close`.

### 🛠️ Key Skills
- `onboarding`: Setup your personal configuration.
- `tutorial`: Detailed explanation of the "Happy Path" workflow.
- `intake-jd`: Analyze a new job description.
- `resume-writer`: Create a tailored, ATS-optimized resume.
- `convert-resume`: Export your Markdown resume to a professional `.docx` file.

## 📄 Resume Conversion
This project includes Python scripts to convert your tailored Markdown resumes to professional Microsoft Word (DOCX) files, and vice versa.

**Available Scripts:**
- `scripts/convert_resumes.py` — Converts Markdown to DOCX (recommended)
- `scripts/convert_docx_to_md.py` — Converts DOCX back to Markdown
- `scripts/convert-resume.py` — Legacy script (requires Pandoc)

**Setup:**
1. Install dependencies: `pip install -r requirements.txt`
2. Update `requirements.txt` if needed: `pip install python-docx`

**Usage:**
Ask the AI: "Convert my resume for {Company} to Word."

---

This project is designed to be your robust and efficient job search companion. Happy hunting!



