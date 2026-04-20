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

1.  **Gemini CLI / Claude:** You'll need access to an AI CLI tool. Gemini CLI is recommended for this setup, but other compatible AI agents can be used. Follow their respective installation and configuration guides.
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
    cd Shared_Career_Companion
    ```
    *(Replace `[URL of this repository]` with the actual Git URL)*

2.  **Open in Obsidian:**
    *   Launch Obsidian.
    *   Click "Open another vault" and select the `Shared_Career_Companion` folder you just cloned.

3.  **Configure AI CLI & Persona:**
    *   **Initiate Interactive Setup:** Open `GEMINI_TEMPLATE.md` (or `CLAUDE_TEMPLATE.md` if using Claude). Follow the instructions to initiate an AI-guided setup interview by prompting your AI CLI (e.g., "Help me set up The Career Companion. I want to define my professional persona and configure the templates for my job search.").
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
*   **`GEMINI_TEMPLATE.md` / `CLAUDE_TEMPLATE.md`**: Your AI CLI configuration files.
*   **`SHARED_PROTOCOL.md`**: The foundational rules for working with AI agents.
*   **`REFERENCES.md`**: An index of all project documents.
*   **`Extracted_STAR_Stories_TEMPLATE.md`**: For building your behavioral story bank.
*   **`skills/`**: Contains the AI-powered workflows.

---

## 💡 Customization Guide

1.  **AI CLI Configuration:**
    *   Open `GEMINI_TEMPLATE.md` (or `CLAUDE_TEMPLATE.md`).
    *   Follow the instructions within this file and the "Interactive Setup Assistant" section of this README to configure your AI CLI and define your professional persona.
2.  **Master Resume Template:**
    *   Open `Career_Portfolio_Master/Master_Resume.md`.
    *   Replace all bracketed text `[...]` with your own professional details. Focus on quantifiable achievements using the STAR method.
3.  **Master Skills Template:**
    *   Open `Career_Portfolio_Master/Skills_Master.md`.
    *   Fill in your Expert, Evolving, and Hard No skills. Define your preferred titles, salary, and strategic framing.
4.  **STAR Stories Template:**
    *   Open `Extracted_STAR_Stories_TEMPLATE.md`.
    *   Populate each STAR story section with your own experiences, ensuring measurable results.
5.  **Job Analysis Template:**
    *   When you analyze a new JD, copy `_templates/Job_Analysis_TEMPLATE.md` to `Applications/{COMPANY_SLUG}/Job_Analysis.md` and fill in the details.

---

## 🚀 Interactive Setup Assistant

To make your initial setup as smooth and personalized as possible, we've included this interactive guide. When you're ready to configure your AI CLI and define your professional persona, simply prompt your AI assistant (Gemini or Claude) to help you with **"The Career Companion Setup Interview."**

This interactive session will guide you through setting up your AI CLI, personalizing your master templates, and defining your professional persona.

**How to Start:**
Open your AI CLI (Gemini or Claude) and use a prompt like:
`"Help me set up The Career Companion. I want to define my professional persona and configure the templates for my job search."`

**The AI Assistant will guide you through the following:**

1.  **Personal Information & Goal Setting:**
    *   **AI will ask:**
        *   "What is your name?" (e.g., "Jane Doe")
        *   "What is your preferred AI CLI? (Gemini, Claude, Other)" (e.g., "Gemini")
        *   "What is your primary career goal for this job search?" (e.g., "Secure a remote Senior DevOps role")
    *   **AI Action:** It will use this information to help populate `GEMINI_TEMPLATE.md` or `CLAUDE_TEMPLATE.md`, and provide context for other templates.

2.  **Professional Persona Definition (Interview):**
    *   **AI will ask:** A series of questions designed to help you articulate your professional identity. You'll be asked about your ideal roles, work environment, strengths, and aspirations.
    *   **Example Questions (AI may adapt or expand upon these):**
        *   **Job-Related:**
            1.  What specific job titles are you targeting? (e.g., Senior Systems Engineer, Cloud Architect, DevOps Lead)
            2.  What industries are you most interested in?
            3.  What is your desired salary range (floor and target)?
            4.  What is your preferred work environment (Remote, Hybrid, Onsite)?
            5.  What are your top 3 technical specialization areas?
            6.  What types of complex problems do you enjoy solving the most?
            7.  What kind of company culture are you looking for?
            8.  What are your long-term career aspirations?
            9.  What are your top 5 most proficient technical skills?
            10. What certifications do you currently hold or plan to pursue?
        *   **Personality-Related:**
            1.  How would you describe your typical work style? (e.g., Proactive, Detail-oriented, Collaborative, Independent)
            2.  How do you typically handle pressure or unexpected challenges?
            3.  What are your greatest strengths when working in a team?
            4.  Describe your approach to learning new technologies or skills.
            5.  What motivates you most in a professional role?
            6.  How do you explain complex technical concepts to non-technical audiences?
            7.  What is your preferred communication style?
            8.  How do you approach problem-solving?
            9.  What are your core professional values?
            10. What kind of feedback do you find most constructive?
    *   **AI Action:** Based on your answers, the AI will help you synthesize a compelling professional summary and suggest framing for your skills and experience.

3.  **Template Customization:**
    *   The AI assistant will then guide you to open and edit the master template files in Obsidian:
        *   `Career_Portfolio_Master/Master_Resume.md`
        *   `Career_Portfolio_Master/Skills_Master.md`
        *   `Extracted_STAR_Stories_TEMPLATE.md`
    *   It will prompt you to replace bracketed placeholders with your own details and achievements, using the information gathered during the persona interview.
    *   **Tip:** Always refer back to `SHARED_PROTOCOL.md` for strategic framing rules and persona guidelines.

This interactive approach ensures you not only set up the tools but also craft a personalized and effective professional narrative from the start.

---

This project is designed to be your robust and efficient job search companion. Happy hunting!



