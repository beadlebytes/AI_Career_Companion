"""Mock adapter — deterministic, offline, free.

Used in tests and when no API key is set so the entire stack runs end-to-end
without spending a cent. For JSON requests, returns canned, schema-conforming
responses keyed off recognizable skill markers in the system prompt.
"""
from __future__ import annotations

import hashlib
import json
import re

from .base import BaseAdapter, ModelCall, ModelResponse



def _role_bucket(user: str) -> str:
    """Classify a job role into a scoring bucket from the user prompt text.

    Returns one of: "iam" | "security" | "data" | "default"
    """
    u = (user or "").lower()
    role_m = re.search(r"role:\s*(.+)", u)
    role_str = role_m.group(1).strip() if role_m else ""

    if any(t in role_str for t in ("identity", "iam", "okta", "sso", "provisioning", "access management")):
        return "iam"
    if any(t in role_str for t in ("security engineer", "security analyst", "soc", "siem", "cloud security")):
        return "security"
    if any(t in role_str for t in ("data engineer", "analytics engineer", "etl", "data platform")):
        return "data"

    # Fallback: scan full user text for strong signals
    if any(kw in u for kw in ("okta", "saml", "oidc", "scim", "sso", "provisioning")):
        return "iam"
    if any(kw in u for kw in ("spark", "kafka", "dbt", "snowflake", "airflow", "pyspark", "databricks")):
        return "data"
    if any(kw in u for kw in ("siem", "kql", "sentinel", "incident response", "cspm", "vulnerability")):
        return "security"
    return "default"


class MockAdapter(BaseAdapter):
    name = "mock"

    def call(self, req: ModelCall) -> ModelResponse:
        digest = hashlib.sha256((req.system + "|" + req.user).encode("utf-8")).hexdigest()[:8]
        if req.response_format == "json":
            text = self._canned_json(req.system, req.user, digest)
        else:
            if re.search(r"keyword", req.user, re.I):
                text = "active directory, entra id, powershell, intune, jamf"
            else:
                text = f"[mock-{digest}] " + req.user[:200]
        in_tok = max(1, len(req.user) // 4)
        out_tok = max(1, len(text) // 4)
        return ModelResponse(
            text=text,
            model=self.model_id,
            input_tokens=in_tok,
            output_tokens=out_tok,
            cost_usd=self._cost(in_tok, out_tok),
            raw={"mock": True, "digest": digest},
            finish_reason="stop",
        )

    @staticmethod
    def _extract_ids(user: str) -> list[str]:
        """Pull bullet IDs out of a JSON-ish user prompt, preserving order, deduped."""
        ids = re.findall(r'"id"\s*:\s*"([^"]+)"', user or "")
        seen: set[str] = set()
        out: list[str] = []
        for bid in ids:
            if bid not in seen:
                seen.add(bid)
                out.append(bid)
        return out

    @staticmethod
    def _extract_id_text_pairs(user: str) -> list[tuple[str, str]]:
        """For bullet-rewrite: pull (id, text) pairs in order. Falls back to id-only."""
        pairs = re.findall(
            r'"id"\s*:\s*"([^"]+)"[^{}]*?"text"\s*:\s*"((?:[^"\\]|\\.)*)"',
            user or "", re.DOTALL,
        )
        if pairs:
            # decode any escaped chars (\", \n)
            return [(bid, t.encode("utf-8").decode("unicode_escape")) for bid, t in pairs]
        return [(bid, "") for bid in MockAdapter._extract_ids(user)]

    @staticmethod
    def _canned_json(system: str, user: str, digest: str) -> str:
        s = (system or "").lower()
        # ----- bullet-rewrite (check before bullet-rank — both mention summary_focus) -----
        if "fabrication_risk" in s and "injected_keywords" in s:
            pairs = MockAdapter._extract_id_text_pairs(user)
            rewrites = []
            for bid, txt in pairs:
                base = txt.strip() or f"bullet {bid}"
                rewrites.append({
                    "id": bid,
                    "original": base,
                    "rewritten": (base + " — leveraged Entra ID and PowerShell automation.").strip(),
                    "injected_keywords": ["entra id", "powershell"],
                    "fabrication_risk": "none",
                    "notes": f"mock-{digest}: canned rewrite",
                })
            return json.dumps({
                "rewrites": rewrites,
                "summary": ("Senior infrastructure engineer with 10+ years across "
                            "hybrid identity, IAM, and incident response. Stabilizer "
                            "who turns brittle systems into runbook-driven operations. "
                            f"(mock-{digest})"),
                "notes": f"mock-{digest}: canned bullet-rewrite response",
            })
        # ----- bullet-rank -----
        if "summary_focus" in s and "matched_keywords" in s and "ranked" in s:
            ids = MockAdapter._extract_ids(user)
            ranked = []
            n = len(ids)
            top_cut = max(2, (n * 2) // 3)
            for i, bid in enumerate(ids):
                if i < top_cut:
                    score = round(max(0.40, 0.92 - (i * 0.04)), 2)
                    matched = ["entra id", "powershell"] if score >= 0.65 else ["scripting"]
                    rationale = f"directly evidences {matched[0]}"
                else:
                    score = 0.20
                    matched = []
                    rationale = "off-topic for this JD"
                ranked.append({
                    "id": bid,
                    "score": score,
                    "matched_keywords": matched,
                    "rationale": f"mock-{digest}: " + rationale,
                })
            return json.dumps({
                "ranked": ranked,
                "summary_focus": [
                    "Hybrid identity at scale",
                    "Automation-driven reliability",
                ],
                "notes": f"mock-{digest}: canned bullet-rank response",
            })
        # ----- jd-keywords -----
        if "must_haves" in s and "hard_skills" in s and "low_confidence" in s:
            bucket = _role_bucket(user)
            _kw = {
                "iam": {
                    "hard_skills": ["okta", "saml", "oauth", "oidc", "scim", "active directory", "powershell"],
                    "soft_skills": ["communication", "ownership", "documentation"],
                    "must_haves": ["okta administration", "sso configuration", "identity lifecycle management"],
                    "nice_to_haves": ["azure ad / entra id", "aws iam", "scripting automation"],
                    "seniority_signals": ["senior", "lead", "subject matter expert", "5+ years"],
                    "domain_keywords": ["iam", "sso", "mfa", "provisioning", "saas integration"],
                    "certifications": ["okta certified administrator"],
                    "tools": ["okta", "powershell", "workato", "google workspace", "microsoft 365"],
                },
                "security": {
                    "hard_skills": ["microsoft sentinel", "kql", "azure defender", "cspm", "terraform", "nist"],
                    "soft_skills": ["analytical thinking", "incident communication", "cross-team collaboration"],
                    "must_haves": ["siem operations", "cloud security posture management", "incident response"],
                    "nice_to_haves": ["azure ad conditional access", "pim", "devsecops"],
                    "seniority_signals": ["senior", "4+ years", "lead"],
                    "domain_keywords": ["soc", "threat detection", "compliance", "pci-dss", "zero trust"],
                    "certifications": ["az-500", "sc-200", "cissp", "ccsp"],
                    "tools": ["sentinel", "defender for cloud", "tenable", "terraform", "python"],
                },
                "data": {
                    "hard_skills": ["apache spark", "pyspark", "kafka", "dbt", "snowflake", "airflow", "python"],
                    "soft_skills": ["mentorship", "stakeholder communication", "technical leadership"],
                    "must_haves": ["5+ years data engineering", "pyspark / spark", "cloud data warehouse"],
                    "nice_to_haves": ["databricks", "delta lake", "mlflow", "rust", "scala"],
                    "seniority_signals": ["senior", "lead", "5+ years", "architect"],
                    "domain_keywords": ["etl", "elt", "data pipeline", "data lakehouse", "streaming"],
                    "certifications": ["databricks certified", "aws data analytics"],
                    "tools": ["spark", "kafka", "dbt", "snowflake", "airflow", "terraform", "docker"],
                },
            }
            kp = _kw.get(bucket, {
                "hard_skills": ["active directory", "entra id", "powershell"],
                "soft_skills": ["communication", "ownership"],
                "must_haves": ["systems engineering experience"],
                "nice_to_haves": ["cloud familiarity"],
                "seniority_signals": ["senior", "lead"],
                "domain_keywords": ["infrastructure", "it operations"],
                "certifications": [],
                "tools": ["powershell", "active directory"],
            })
            kp["low_confidence"] = False
            kp["notes"] = f"mock-{digest}: jd-keywords ({bucket} bucket)"
            return json.dumps(kp)
        # ----- normalize-resume -----
        if "work_history" in s and "story_seeds" in s and "core_expertise" in s:
            return json.dumps({
                "contact": {
                    "name": "Mock User",
                    "email": "mock@example.com",
                    "phone": "555-0100",
                    "location": "Remote (US)",
                    "linkedin": "https://linkedin.com/in/mock",
                },
                "summary": "Senior infrastructure engineer with 10+ years across identity, automation, and incident response. (mock-" + digest + ")",
                "core_expertise": [
                    "Hybrid Identity & IAM",
                    "Infrastructure as Code",
                    "Incident Response",
                ],
                "work_history": [
                    {
                        "company": "Acme Corp",
                        "title": "Staff Infrastructure Engineer",
                        "location": "Remote",
                        "start": "2022",
                        "end": "Present",
                        "bullets": [
                            "Led migration of 15k users to Entra ID with zero downtime.",
                            "Authored PowerShell modules adopted by 4 sister teams.",
                            "Reduced MTTR from 45m to 12m via runbook automation.",
                        ],
                    },
                    {
                        "company": "Beta LLC",
                        "title": "Senior Systems Engineer",
                        "location": "Phoenix, AZ",
                        "start": "2018",
                        "end": "2022",
                        "bullets": [
                            "Built zero-touch onboarding pipeline for 8k endpoints.",
                            "Owned SOC2 evidence collection across 12 controls.",
                        ],
                    },
                ],
                "education": [
                    {"institution": "State University", "credential": "B.S. Computer Science", "year": "2014"},
                ],
                "skills": {
                    "hard_skills": ["PowerShell", "Active Directory", "Entra ID", "Intune", "Terraform"],
                    "soft_skills": ["mentoring", "incident commander"],
                    "tools": ["Okta", "Jamf", "ServiceNow", "Splunk"],
                    "domains": ["IAM", "Endpoint Management", "Compliance"],
                },
                "certifications": ["AZ-104", "ITIL Foundation"],
                "story_seeds": [
                    {
                        "title": "Entra ID migration of 15k users",
                        "context": "Led migration with zero downtime; coordinated 6 teams.",
                        "tags": ["migration", "leadership", "identity"],
                    },
                    {
                        "title": "MTTR reduction via runbook automation",
                        "context": "Reduced incident MTTR from 45m to 12m.",
                        "tags": ["automation", "incident", "metrics"],
                    },
                ],
                "notes": "mock-" + digest + ": canned normalize-resume response",
            })
        # ----- ats-score (semantic ATS pass — runs after Tier-0 keyword script) -----
        if "semantic_score" in s and "still_missing" in s and "recovered" in s:
            # Pull a couple of "missing" keywords out of the user prompt so the
            # canned advice references something realistic. Falls back gracefully
            # if the prompt isn't shaped as expected.
            missing_kws = re.findall(
                r'"keyword"\s*:\s*"([^"]+)"', user or "", flags=re.I
            )
            # The user prompt embeds both matched + missing keyword JSON; the
            # missing block comes second, so take the latter half if we can.
            cut = len(missing_kws) // 2
            tail = missing_kws[cut:] if cut else missing_kws
            recovered = []
            still = []
            # Mock heuristic: any "entra" / "azure ad" / "ad" keyword recovers
            # against the resume's Entra ID phrasing; everything else stays missing.
            for kw in tail:
                kl = kw.lower()
                if "entra" in kl or "azure ad" in kl or kl in {"ad", "active directory"}:
                    recovered.append({
                        "keyword": kw,
                        "evidence": "migration of 15k users to Entra ID",
                    })
                else:
                    still.append({
                        "keyword": kw,
                        "priority": "high" if any(t in kl for t in ("year", "lead", "senior", "okta", "mfa")) else "medium",
                        "fabrication_risk": "high" if "year" in kl else "medium",
                    })
            # Always include at least one advice item to satisfy schema minItems=1.
            advice = [{
                "action": "inject",
                "target": "summary",
                "why": "Add explicit '5+ years identity engineering' phrase to the summary.",
            }]
            for item in still[:3]:
                advice.append({
                    "action": "flag" if item["fabrication_risk"] == "high" else "inject",
                    "target": item["keyword"],
                    "why": f"JD asks for '{item['keyword']}' — no honest evidence in the resume yet.",
                })
            advice = advice[:6]
            # Score: base varies by role bucket; recoveries lift it further.
            _floors = {"iam": 70, "security": 42, "data": 16, "default": 58}
            base_score = _floors.get(_role_bucket(user), 58) + (5 * len(recovered))
            sem_score = min(92, base_score)
            verdict = "PASS" if sem_score >= 85 else "BORDERLINE" if sem_score >= 60 else "FAIL"
            return json.dumps({
                "semantic_score": sem_score,
                "verdict": verdict,
                "recovered": recovered,
                "still_missing": still,
                "advice": advice,
                "notes": (f"mock-{digest}: canned ats-score response — "
                          f"recovered {len(recovered)} keyword(s) via synonyms, "
                          f"{len(still)} still missing; verdict {verdict}."),
            })
        # ----- skills-check -----
        if "verdict" in s and "match_score" in s and "bridge_strategy" in s:
            bucket = _role_bucket(user)
            _sc = {
                "iam": {
                    "verdict": "Green", "match_score": 85,
                    "strengths": ["okta administration", "saml/oauth/oidc", "powershell automation", "azure ad / entra id"],
                    "gaps": ["workato (nice-to-have)", "gcp iam (nice-to-have)"],
                    "bridge_strategy": "Lead with Okta SME depth and measurable provisioning outcomes.",
                    "confidence": "high",
                },
                "security": {
                    "verdict": "Yellow", "match_score": 54,
                    "strengths": ["active directory", "powershell", "azure ad conditional access"],
                    "gaps": ["siem / kql", "pci-dss compliance programs", "terraform / iac", "vulnerability management"],
                    "bridge_strategy": "Acknowledge SIEM gap. Frame identity work as security foundation. Show eagerness to grow.",
                    "confidence": "medium",
                },
                "data": {
                    "verdict": "Hard Pass", "match_score": 28,
                    "strengths": ["scripting (powershell)", "cloud familiarity"],
                    "gaps": ["apache spark / pyspark", "kafka", "dbt", "snowflake", "airflow", "data modeling"],
                    "bridge_strategy": "Not recommended. Core stack has no resume evidence. 12-18 months reskilling required.",
                    "confidence": "high",
                },
            }
            sc = _sc.get(bucket, {
                "verdict": "Yellow", "match_score": 65,
                "strengths": ["infrastructure background", "scripting"],
                "gaps": ["role-specific tooling not clearly matched"],
                "bridge_strategy": "Clarify alignment during screening call.",
                "confidence": "medium",
            })
            sc["rationale"] = f"mock-{digest}: skills-check ({bucket} bucket)"
            sc["hard_pass_triggers"] = []
            return json.dumps(sc)
        # ----- cover-letter-write -----
        if "cover_letter_body" in s and "anchor_stories" in s and "tone" in s:
            # Extract company/role from user prompt for a slightly realistic letter
            company_m = re.search(r"Company:\s+(.+)", user or "")
            role_m = re.search(r"Role:\s+(.+)", user or "")
            company_str = company_m.group(1).strip() if company_m else "the company"
            role_str = role_m.group(1).strip() if role_m else "the role"
            body = (
                f"Hiring Team at {company_str},\n\n"
                f"The opportunity to contribute as a {role_str} at {company_str} "
                f"aligns directly with fifteen years of infrastructure and identity work — "
                f"most recently leading a migration of 15,000 users to Entra ID with zero "
                f"downtime across six coordinated teams.\n\n"
                f"Where others see complexity, I see runbook gaps. At Acme Corp I reduced "
                f"MTTR from 45 minutes to 12 by systematically automating incident response "
                f"playbooks — the kind of stabilizing work your team described when "
                f"mentioning the need to 'reduce firefighting and scale operations.'\n\n"
                f"My background combining hybrid identity, endpoint management (Intune/Jamf), "
                f"and cross-team coordination maps cleanly to what you've outlined. "
                f"I would welcome the chance to show you the specifics.\n\n"
                f"[mock-{digest}]"
            )
            word_count = len(body.split())
            return json.dumps({
                "cover_letter_body": body,
                "tone": "enterprise",
                "anchor_stories": ["Entra ID migration of 15k users"],
                "company_insight": (
                    f"Used JD signal about 'reducing firefighting' as the opening hook "
                    f"for {company_str}."
                ),
                "word_count": word_count,
                "warnings": [],
                "notes": (
                    f"mock-{digest}: enterprise tone, anchored on Entra ID migration "
                    f"STAR story."
                ),
            })
        # ----- outcome-process -----
        if "outcome_notes" in s and "suggest_interview_prep" in s and "confidence" in s:
            msg = (user or "").lower()
            # Detect common outcome patterns
            if any(w in msg for w in ("phone", "screen", "recruiter call", "hr call")):
                status = "\ud83d\udc64 Phone Screen"
                itype = "phone"
                prep = True
                notes_txt = "Phone screen scheduled; follow-up in 5 business days."
            elif any(w in msg for w in ("interview", "technical", "panel", "onsite")):
                status = "\ud83d\udd34 Interview"
                itype = "video"
                prep = True
                notes_txt = "Interview scheduled; prepare STAR stories."
            elif any(w in msg for w in ("offer", "offered", "compensation", "salary")):
                status = "\ud83e\udd1d Offer"
                itype = None
                prep = False
                notes_txt = "Offer received; review compensation details."
            elif any(w in msg for w in ("reject", "pass", "not moving forward", "no longer")):
                status = "\u274c Rejected"
                itype = None
                prep = False
                notes_txt = "Rejected; note for pipeline tracking."
            else:
                status = "\ud83d\udd35 Applied"
                itype = None
                prep = False
                notes_txt = "Application status updated."
            import datetime
            today = datetime.date.today()
            follow_up = (today + datetime.timedelta(days=5)).isoformat() if prep else None
            return json.dumps({
                "status": status,
                "interview_date": None,
                "interview_type": itype,
                "follow_up_date": follow_up,
                "outcome_notes": notes_txt,
                "suggest_interview_prep": prep,
                "confidence": "medium",
                "notes": f"mock-{digest}: canned outcome-process response",
            })
        # ----- funnel-analyze -----
        if "pipeline_health" in s and "top_priority" in s and "action_items" in s:
            import json as _json
            apps_m = re.search(r"Applications.*?\[(.+?)\]", user or "", re.DOTALL)
            # Simple heuristic: count applications from user prompt
            app_count = len(re.findall(r'"slug"', user or ""))
            health = "adequate" if app_count >= 2 else "thin"
            # Try to extract first slug as top priority
            slug_m = re.search(r'"slug"\s*:\s*"([^"]+)"', user or "")
            top = slug_m.group(1) if slug_m else "general"
            return json.dumps({
                "pipeline_health": health,
                "top_priority": top,
                "action_items": [
                    {"slug": top, "action": f"Run career apply --slug {top}", "urgency": "this-week"},
                    {"slug": "general", "action": "Review ats-report.md for missing keywords", "urgency": "this-week"},
                    {"slug": "general", "action": "Add 2 new JDs to pipeline this week", "urgency": "next-week"},
                ],
                "risks": ["Pipeline has no applications past Applied stage yet"],
                "summary": f"mock-{digest}: You have {app_count} active application(s). Focus on {top} first — it has the highest match score. Keep sourcing new JDs to maintain a healthy pipeline of 5+ active roles.",
            })
        # ----- career-director -----
        if "pipeline_health" in s and "director brief" in s.lower() or ("top_priority" in s and "brief" in s and "forward-looking" in s.lower()):
            health_m = re.search(r"Pipeline health:\s*(\S+)", user or "")
            health = health_m.group(1) if health_m else "adequate"
            top_m = re.search(r"Top priority:\s*(\S+)", user or "")
            top = top_m.group(1) if top_m else "your top application"
            return json.dumps({
                "brief": (
                    f"Your pipeline is {health} with a clear lead candidate: {top}. "
                    f"The data shows you are in a good position to move forward — "
                    f"your ATS scores are competitive and your tailored resume is ready.\n\n"
                    f"This week, your single most important action is to run the full apply "
                    f"pipeline on {top}. The cover letter and application package will be "
                    f"ready in minutes. Do not let this one sit — apply today.\n\n"
                    f"In parallel, keep sourcing. A healthy pipeline means 5 active "
                    f"applications at all times. You currently have room to add more. "
                    f"Success this week looks like: {top} submitted and two new JDs intake\'d. "
                    f"[mock-{digest}]"
                )
            })
        # ----- company-research -----
        if "culture_signal" in s and "layoff_risk" in s and "dossier_md" in s:
            co_m = re.search(r"Company:\s+(.+)", user or "")
            co = co_m.group(1).strip() if co_m else "the company"
            return json.dumps({
                "culture_signal": "Mixed",
                "layoff_risk": "Unknown",
                "glassdoor_rating": 3.8,
                "summary": f"{co} is a mid-size organization. Role appears to be a growth hire based on the JD. (mock-{digest} — no web data available)",
                "strengths": ["Active hiring signals", "JD mentions career growth"],
                "red_flags": [],
                "hiring_signals": "Company appears to be actively hiring; no related open roles detected in mock.",
                "dossier_md": f"## Quick Summary\n\n{co} is a mid-size organization. This role appears to be a growth hire.\n\n## Culture Assessment\n\n**Glassdoor Rating:** 3.8/5.0 (estimated)\n\nNo live Glassdoor data available in offline mode. Culture signal: Mixed.\n\n## Financial Health\n\n**Stage:** Unknown (no web data)\n\n## Layoff / Stability Risk\n\n**Risk Level:** Unknown — no public data retrieved.\n\n## Hiring Signals\n\nActive hiring indicated by JD recency.\n\n## Red Flags\n\n- No major red flags detected (estimated from JD only).\n\n## Bottom Line\n\nProceed with standard diligence. _(mock-{digest}: estimated from JD — no web data available)_",
                "notes": f"mock-{digest}: offline stub — no web content fetched",
            })
        # ----- interview-prep -----
        if "likely_questions" in s and "cheat_sheet_md" in s and "story_map" in s:
            co_m = re.search(r"Company:\s+(.+)", user or "")
            co = co_m.group(1).strip() if co_m else "the company"
            role_m = re.search(r"Role:\s+(.+)", user or "")
            role = role_m.group(1).strip() if role_m else "the role"
            return json.dumps({
                "likely_questions": [
                    {"question": f"Tell me about a time you led a complex technical migration.", "category": "behavioral", "why_likely": "JD emphasizes migration and transformation experience."},
                    {"question": f"How do you approach root cause analysis when a critical system fails?", "category": "situational", "why_likely": "Reliability and incident response are core to this role."},
                    {"question": f"Walk me through your experience with identity and access management.", "category": "competency", "why_likely": "IAM is listed as a primary skill requirement."},
                    {"question": f"Why {co}?", "category": "cultural", "why_likely": "Standard culture-fit screen for all candidates."},
                    {"question": f"Describe a time you influenced a decision without direct authority.", "category": "behavioral", "why_likely": "Senior IC roles require cross-functional influence."},
                ],
                "story_map": [
                    {
                        "question_category": "behavioral",
                        "star_id": None,
                        "headline": "Large-scale technical migration with zero downtime",
                        "talking_points": [
                            "Situation: Legacy system with [N] users at risk of downtime",
                            "Task: Lead migration with no service interruption",
                            "Action: Phased rollout, automated validation scripts, stakeholder alignment",
                            "Result: [X]% users migrated in [Y] weeks, zero incidents",
                        ],
                        "template": None,
                    },
                    {
                        "question_category": "situational",
                        "star_id": None,
                        "headline": "Incident root cause + runbook improvement",
                        "talking_points": [
                            "Situation: P1 incident affecting [N] users",
                            "Task: Resolve and prevent recurrence",
                            "Action: RCA, runbook update, team training",
                            "Result: MTTR reduced by [X]%",
                        ],
                        "template": None,
                    },
                ],
                "technical_prep": [
                    {"topic": "Identity & Access Management", "depth_required": "deep", "your_angle": "Reference specific IAM platforms and migration scale from your resume."},
                    {"topic": "Scripting / Automation", "depth_required": "working", "your_angle": "Highlight PowerShell/Python scripts that reduced manual toil."},
                    {"topic": "Incident Response", "depth_required": "working", "your_angle": "Lead with MTTR reduction metrics and runbook authorship."},
                ],
                "culture_prep": {
                    "tone": "collaborative and direct",
                    "key_signals": ["reliability over speed", "documentation culture", "cross-team ownership"],
                    "what_to_emphasize": f"Your track record of clean, large-scale migrations at {co}-appropriate scale.",
                },
                "questions_for_them": [
                    f"What does success look like in the first 90 days for this role at {co}?",
                    "How does the team balance new project work with ongoing operational support?",
                    "What's the biggest technical challenge the team is facing right now?",
                ],
                "cheat_sheet_md": f"## Quick Facts\n\n- **Role:** {role} at {co}\n- **Top keywords:** IAM, automation, incident response\n- **ATS score:** see Job_Analysis.md\n\n## Top 3 Stories\n\n- **Migration:** Led large-scale migration — zero downtime, measurable outcome\n- **Incident:** RCA + runbook that cut MTTR significantly\n- **Cross-team:** Influenced decision without authority — alignment story\n\n## Technical Watch-Outs\n\n- IAM platforms: be specific about tools you've configured\n- Scripting: have a code example ready (PowerShell or Python)\n- Incident response: lead with numbers (MTTR, users affected, time to resolve)\n\n## Questions to Ask\n\n- What does 90-day success look like?\n- How is the team structured between projects and operations?\n- Biggest technical challenge right now?",
                "warnings": [],
                "notes": f"mock-{digest}: canned interview-prep cheat sheet for {co} — {role}",
            })
                # ----- follow-up-templates -----
        if "best_channel" in s and "send_by_date" in s and "7-day-check-in" in s:
            import datetime as _dt_mock
            co_m = re.search(r"Company:\s+(.+)", user or "")
            co = co_m.group(1).strip() if co_m else "the company"
            role_m = re.search(r"Role:\s+(.+)", user or "")
            role_val = role_m.group(1).strip() if role_m else "the role"
            status_m = re.search(r"Current status:\s+(.+)", user or "")
            status_val = status_m.group(1).strip() if status_m else "Applied"
            today_iso = _dt_mock.date.today().isoformat()
            send_by = today_iso
            next_fu = (_dt_mock.date.today() + _dt_mock.timedelta(days=7)).isoformat()
            # Pick template based on status keyword
            s_low = (status_val or "").lower()
            if "phone screen" in s_low or "phone" in s_low:
                tmpl = "post-phone-screen"
                subj = f"Thank You — {role_val} at {co}"
                body = (
                    f"Thank you for taking the time to speak with me about the {role_val} "
                    f"position at {co}. I really enjoyed learning more about the team and "
                    f"the challenges you are solving. I remain very excited about this "
                    f"opportunity and look forward to hearing about next steps."
                )
            elif "technical" in s_low or "interview" in s_low:
                tmpl = "post-technical"
                subj = f"Following Up — {role_val} Technical Interview"
                body = (
                    f"Thank you again for the technical interview for the {role_val} role at {co}. "
                    f"I appreciated the depth of the discussion and am confident in my ability "
                    f"to contribute meaningfully to your team. I look forward to the next phase."
                )
            elif "final" in s_low:
                tmpl = "post-final-round"
                subj = f"Excited About {role_val} — Next Steps"
                body = (
                    f"Following up on our recent conversation about the {role_val} position at {co}. "
                    f"I am genuinely excited about this opportunity and ready to move forward. "
                    f"Please let me know what the next steps are in the process."
                )
            else:
                tmpl = "7-day-check-in"
                subj = f"[Inquiry] {role_val} at {co}"
                body = (
                    f"I applied for the {role_val} position at {co} and wanted to check on "
                    f"the status of my application. I remain very interested in this role and "
                    f"would be happy to provide any additional information you might need."
                )
            return json.dumps({
                "template_name": tmpl,
                "message_subject": subj,
                "message_body": body,
                "best_channel": "email",
                "rationale": f"mock-{digest}: {tmpl} selected based on status '{status_val}'.",
                "send_by_date": send_by,
                "next_follow_up_date": next_fu,
                "warnings": [],
                "notes": f"mock-{digest}: canned follow-up for {co} — {role_val}",
            })
                # ----- verify-output -----
        if "drift_detected" in s and "intent_satisfied" in s and "fabrication_risk" in s:
            return json.dumps({
                "drift_detected": False,
                "intent_satisfied": True,
                "drift_items": [],
                "fabrication_risk": "none",
                "verdict": "pass",
                "notes": f"mock-{digest}: no drift detected in offline stub",
            })
        # ----- hr-review -----
        if ("three-persona" in s or "hr recruiter" in s) and "hiring panel" in s and "overall_verdict" in s:
            co_m = re.search(r"Company:\s+(.+)", user or "")
            co = co_m.group(1).strip() if co_m else "the company"
            role_m = re.search(r"Role:\s+(.+)", user or "")
            role = role_m.group(1).strip() if role_m else "the role"
            return json.dumps({
                "recruiter_verdict": "advance",
                "recruiter_notes": f"Resume title and trajectory match the {role} opening at {co}. No disqualifying gaps or red flags. Format is clean and scannable.",
                "recruiter_top_concern": "",
                "manager_verdict": "advance",
                "manager_notes": "Key JD requirements are addressed with quantified outcomes. Technical claims align with Skills_Master green stack. Depth is appropriate for role level.",
                "manager_top_concern": "Some bullets lean on duties language — adding one more impact number would strengthen the case.",
                "vp_verdict": "fit",
                "vp_notes": f"Motivation narrative is clear and compensation band is appropriate. Tenure patterns suggest stability and genuine interest in {co}.",
                "vp_top_concern": "",
                "overall_verdict": "submit",
                "differentiator": f"Demonstrated impact at scale with measurable outcomes directly matching {co}s top JD requirements — this is the headline proof point for the phone screen.",
                "action_items": [],
                "warnings": [],
                "notes": f"mock-{digest}: canned hr-review pass — all three personas advance",
            })
        # ----- red-team-audit -----
        if "failure_points" in s and "fabrication_risks" in s and "trust_score" in s:
            co_m = re.search(r"Company:\s+(.+)", user or "")
            co = co_m.group(1).strip() if co_m else "the company"
            role_m = re.search(r"Role:\s+(.+)", user or "")
            role = role_m.group(1).strip() if role_m else "the role"
            return json.dumps({
                "verdict": "viable",
                "failure_points": [
                    {
                        "category": "narrative_weakness",
                        "claim": "Managed cross-functional teams",
                        "reason": "No headcount, timeline, or outcome cited — this is a duty not an achievement.",
                    },
                    {
                        "category": "skill_gap",
                        "claim": "Experience with cloud platforms",
                        "reason": "JD specifies a named platform but resume uses a generic phrase — this will not survive a technical screen.",
                    },
                    {
                        "category": "structural_flaw",
                        "claim": "Resume length",
                        "reason": "Borderline at current length — any recruiter using a strict 1-page filter will auto-reject.",
                    },
                ],
                "fabrication_risks": [],
                "unknowns": [
                    {
                        "item": "Compensation band alignment",
                        "why_uncertain": "Salary range not verified against public comp data for this market.",
                    }
                ],
                "mandatory_fixes": [
                    {
                        "fix": "Quantify the management bullet: add headcount and a measurable outcome.",
                        "priority": "high",
                    },
                    {
                        "fix": "Replace generic cloud phrase with the specific platform named in the JD.",
                        "priority": "high",
                    },
                ],
                "trust_score": 74,
                "warnings": [],
                "notes": f"mock-{digest}: canned FORCE audit — viable with two high-priority fixes",
            })
        return json.dumps({
            "ok": True,
            "echo_chars": len(user),
            "digest": digest,
            "note": "mock-adapter response",
        })
