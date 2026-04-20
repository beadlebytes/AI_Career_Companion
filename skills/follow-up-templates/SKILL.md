---
name: follow-up-templates
description: Generate personalized follow-up messages based on days elapsed, contact type, and application status. Stores template in Job_Analysis.md for user to copy/send.
---

# Skill: follow-up-templates

## Purpose

Generate intelligent, personalized follow-up messages based on:
- Days since application
- Last contact method (direct apply, recruiter, none)
- Application status (applied, phone screen, technical interview, etc.)
- Company & role context

Instead of generic templates, craft specific outreach that's respectful and effective.

## Trigger

User requests: `follow-up {company}` OR Claude suggests follow-up when `follow_up_date <= today AND follow_up_sent == false`

## Inputs

- `Job_Analysis.md` (metadata: applied_date, last_contact, contact_person, follow_up_date, status, role, company)
- `Company_Research.md` (if available: hiring signals, recruiter tone)
- `Job_Tracker.md` (context: tier, ATS score, salary)

## Decision Tree: Which Template?

### 1. **7 Days After Apply, No Response**
**Days elapsed:** 7-9  
**Status:** 🔵 Applied (no recruiter contact yet)  
**Tone:** Friendly check-in, low pressure

**Template:**
```
Subject: [Inquiry] {Role} at {Company} — [Full Name]

Hi {Recruiter Name or "Recruiting Team"},

I applied for the {Role} position on {applied_date} and wanted to check 
on the status of my application. I'm very interested in this role and 
would be happy to provide any additional information you might need.

Best regards,
{YOUR_NAME}

[Phone] | [Email] | [LinkedIn]
```

**Notes:**
- If recruiter name unknown: address to "Recruiting Team" or "Talent Team"
- If Glassdoor + Linkedin shows recruiter name: use it
- Keep it brief (3-4 sentences)
- Professional but warm

### 2. **14 Days After Apply, Still No Response**
**Days elapsed:** 14+  
**Status:** 🔵 Applied (no recruiter contact yet)  
**Tone:** Renewed interest, slightly more assertive

**Template:**
```
Subject: Following Up: {Role} at {Company}

Hi {Recruiter Name or "Recruiting Team"},

Two weeks ago, I submitted my application for the {Role} position. 
I remain very interested in this opportunity and would appreciate an 
update on the hiring timeline. I'm confident I can make a strong 
contribution to your team.

Looking forward to hearing from you.

Best regards,
{YOUR_NAME}

[Phone] | [LinkedIn]
```

**Notes:**
- Mention specific timeframe ("two weeks ago")
- Add confidence statement (but not arrogant)
- Don't over-apologize

### 3. **After Phone Screen (Completed), Waiting for Next Round**
**Days elapsed:** 1-7 since phone screen  
**Status:** 👤 Phone Screen (completed)  
**Tone:** Thank you + reinforce fit + confirm next steps

**Template:**
```
Subject: Thank You — {Role} at {Company}

Hi {Recruiter/Hiring Manager Name},

Thank you for taking the time to speak with me yesterday about the 
{Role} position. I really enjoyed our conversation and learning more 
about {Company}'s {specific topic from conversation}.

I'm excited about the opportunity and confident I can deliver value 
in this role, particularly with my {1-2 key skills mentioned in call}.

I look forward to hearing about next steps in the process.

Best regards,
{YOUR_NAME}

[Phone] | [Email]
```

**Notes:**
- Personalize with something from the actual conversation
- Thank them specifically
- Mention 1-2 things you discussed (shows you listened)
- Confirm next steps without being pushy

### 4. **After Technical Interview, Waiting for Final Round**
**Days elapsed:** 1-7 since technical interview  
**Status:** 👥 Technical Interview (completed)  
**Tone:** Confident, specific technical call-out

**Template:**
```
Subject: Following Up — {Role} Technical Interview

Hi {Hiring Manager Name},

Thank you again for the technical interview last {day}. I appreciated 
the discussion about {specific technical topic} and your team's approach 
to {infrastructure/systems challenge}.

I'm confident in my ability to solve the challenges you outlined, 
particularly leveraging my experience with {relevant tech skill}. 
I'm very interested in moving forward.

I look forward to the next phase of the interview.

Best regards,
{YOUR_NAME}

[Phone] | [LinkedIn]
```

**Notes:**
- Specific to technical discussion (not generic)
- Demonstrate understanding of their challenges
- Confidence without overconfidence

### 5. **After Final Round/Offer Stage**
**Days elapsed:** 1-5 since final round  
**Status:** 🎯 Final Round (completed)  
**Tone:** Enthusiastic, ready to move

**Template:**
```
Subject: Excited About {Role} — Next Steps

Hi {Hiring Manager Name},

Following up on our conversation yesterday. I'm genuinely excited about 
the {Role} position and the opportunity to contribute to {Company}'s 
{mission/goal}.

I'm confident I'm the right fit and ready to move forward. Please let 
me know what the next steps are in the process.

Best regards,
{YOUR_NAME}

[Phone] | [Email]
```

**Notes:**
- Short and action-oriented
- Express enthusiasm genuinely
- Ask directly for next steps

---

## Output: Append to Job_Analysis.md

Add section: `## Follow-Up Strategy`

```markdown
## Follow-Up Strategy

**Context:** Applied {applied_date} ({days} days ago). Status: {status}

**Suggested Template:** [{Template Name}]

**Message:**
[Full message text, ready to copy/paste]

**Best Channel:** {LinkedIn / Email / Phone}

**Rationale:** {Why this template now? What is the goal?}

**Send By:** {recommended date/time}

**Next Follow-Up:** {If no response by this date...}
```

**Example:**
```markdown
## Follow-Up Strategy

**Context:** Applied 2026-04-08 (7 days ago). Status: 🔵 Applied

**Suggested Template:** [7 Days After Apply]

**Message:**
Hi Talent Team,

I applied for the Systems Engineer III position on April 8th and wanted to 
check on the status of my application. I'm very interested in this role and 
would be happy to provide any additional information you might need.

Best regards,
{YOUR_NAME}

**Best Channel:** LinkedIn (LVT is very active there)

**Rationale:** Respectful first check-in. LVT's Glassdoor reviews mention 
responsive recruiters, so light outreach is likely to get response.

**Send By:** 2026-04-15 (if no response by then, escalate to direct call)

**Next Follow-Up:** If no response by 4/15, try calling main number or 
reaching out to hiring manager on LinkedIn directly.
```

---

## Auto-Suggestions (Claude Does This)

When checking Job_Tracker during startup:
1. Find all applications with `follow_up_date <= today AND follow_up_sent == false`
2. For each one, auto-generate the appropriate template
3. Display as a banner:
   ```
   📋 FOLLOW-UP TEMPLATES READY:
   
   - LVT (7 days): Ready to send. Template: [7 Days After Apply]
   - ASM (7 days): Ready to send. Template: [7 Days After Apply]
   - SS&C (5 days): Already phone screened. Template: [After Phone Screen]
   
   Type: follow-up {company} to see full message and send it.
   ```

---

## Important Notes

- **Tone:** Always professional, never desperate or entitled
- **Personalization:** Use actual names and specific details from conversations
- **Frequency:** Don't follow up more than once per week unless there's a status change
- **Channels:** LinkedIn → easier to get seen; Email → more formal; Phone → only if you have a direct contact
- **Truth:** Never claim anything not in your master resume

---

## Storage Location

Each follow-up template is stored in Job_Analysis.md so you can:
1. Copy-paste directly when ready to send
2. Track what was sent and when
3. See the template next session if you need to send again

**Fields in Job_Analysis.md:**
```yaml
follow_up_template: "[7 Days After Apply]"
follow_up_message: "Hi Talent Team..."
follow_up_channel: "LinkedIn"
follow_up_sent: false
follow_up_sent_date: ""
follow_up_response_date: ""
```



