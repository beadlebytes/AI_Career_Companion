"""tui/data.py — reads vault Job_Analysis frontmatter into display-ready models."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml
from rich.text import Text


# Status → next action map (module-level constant — keeps it out of the dataclass)
_NEXT_ACTION: dict[str, tuple[str, str]] = {
    "📋 Intake Complete": ("apply",       "career apply --slug {slug}"),
    "📝 Tailored":        ("evaluate",    "career evaluate --slug {slug}"),
    "🎯 Evaluated":       ("apply",       "career apply --slug {slug}"),
    "📦 Ready to Apply":  ("hr-review",   "career hr-review --slug {slug}  →  then submit"),
    "🔵 Applied":         ("follow-up",   "career follow-up --slug {slug}  (if not sent)"),
    "👤 Phone Screen":    ("interview",   "career interview-prep --slug {slug}"),
    "🔴 Interview":       ("interview",   "career interview-prep --slug {slug}  (refresh)"),
    "🤝 Offer":           ("outcome",     "career outcome --slug {slug} '<negotiate>'"),
    "✅ Accepted":        ("done",        "(complete — congrats!)"),
    "❌ Rejected":        ("follow-up",   "career follow-up --slug {slug}  (after-rejection)"),
}


@dataclass
class ApplicationRow:
    slug:            str
    company:         str
    role:            str
    status:          str
    match_score:     int   | None
    ats_score:       float | None
    ats_verdict:     str   | None
    hr_verdict:      str   | None
    red_team_trust:  int   | None
    salary_listed:   str   | None
    location:        str   | None
    remote:          bool  | None
    follow_up_date:  str   | None
    follow_up_sent:  bool
    applied_date:    str   | None
    source:          str   | None
    files_present:   dict  | None   # filename -> bool, computed in load_applications

    @property
    def location_display(self) -> str:
        loc = (self.location or "").strip()
        if not loc:
            return "Remote" if self.remote else "—"
        if self.remote and "remote" not in loc.lower():
            return "Remote"
        return loc

    @property
    def pay_display(self) -> str:
        s = (self.salary_listed or "").strip()
        # normalise common formats: $130,000 - $155,000 → $130k–$155k
        import re
        m = re.findall(r"\$?([\d,]+)", s)
        if len(m) >= 2:
            def k(v: str) -> str:
                n = int(v.replace(",", ""))
                return f"${n // 1000}k"
            return f"{k(m[0])}–{k(m[1])}"
        return s or "—"

    def mini_bar(self, score: float | None, width: int = 4) -> str:
        if score is None:
            return "—"
        filled = round((float(score) / 100) * width)
        filled = max(0, min(width, filled))
        return "█" * filled + "░" * (width - filled)

    @property
    def match_display(self) -> str:
        if self.match_score is None:
            return "—"
        return f"{self.match_score:3d} {self.mini_bar(self.match_score)}"

    @property
    def ats_display(self) -> str:
        if self.ats_score is None:
            return "—"
        return f"{self.ats_score:4.1f} {self.mini_bar(self.ats_score)}"

    @property
    def hr_display(self) -> str:
        return {
            "submit": "✅ submit",
            "fix":    "⚠  fix",
            "rework": "❌ rework",
        }.get(self.hr_verdict or "", "—")

    @property
    def trust_display(self) -> str:
        return f"{self.red_team_trust}/100" if self.red_team_trust else "—"

    @property
    def followup_display(self) -> str:
        if not self.follow_up_date:
            return "—"
        icon = "✅" if self.follow_up_sent else "📅"
        # shorten date: 2026-05-03 → May 03
        try:
            from datetime import date
            d = date.fromisoformat(self.follow_up_date)
            return f"{icon} {d.strftime('%b %d')}"
        except ValueError:
            return f"{icon} {self.follow_up_date}"

    # ---------------------------------------------------------------- color helpers

    @staticmethod
    def _score_color(score: float) -> str:
        """Return a hex color from red (low) through yellow to green (high)."""
        if score >= 85: return "#44cc44"   # bright green
        if score >= 70: return "#88cc44"   # yellow-green
        if score >= 55: return "#cccc00"   # yellow
        if score >= 40: return "#ff8800"   # orange
        return "#ff4444"                   # red

    @property
    def match_text(self) -> Text:
        if self.match_score is None:
            return Text("—", style="dim")
        color = self._score_color(self.match_score)
        label = f"{self.match_score:3d} {self.mini_bar(self.match_score)}"
        return Text(label, style=f"bold {color}")

    @property
    def ats_text(self) -> Text:
        if self.ats_score is None:
            return Text("—", style="dim")
        color = self._score_color(self.ats_score)
        label = f"{self.ats_score:4.1f} {self.mini_bar(self.ats_score)}"
        return Text(label, style=f"bold {color}")

    @property
    def hr_text(self) -> Text:
        mapping = {
            "submit": ("✅ submit", "bold #44cc44"),
            "fix":    ("⚠  fix",   "bold #ffcc00"),
            "rework": ("❌ rework", "bold #ff4444"),
        }
        label, style = mapping.get(self.hr_verdict or "", ("—", "dim"))
        return Text(label, style=style)

    @property
    def trust_text(self) -> Text:
        if self.red_team_trust is None:
            return Text("—", style="dim")
        color = self._score_color(self.red_team_trust)
        return Text(f"{self.red_team_trust}/100", style=f"bold {color}")

    @property
    def status_text(self) -> Text:
        status = self.status or "—"
        style_map = {
            "🔵": "bold #5dade2",   # Applied — blue
            "📦": "bold #48c9b0",   # Ready   — teal
            "📝": "bold #f39c12",   # Tailored — amber
            "📋": "dim",            # Intake   — dim
            "🎯": "bold #a569bd",   # Evaluated — purple
            "👤": "bold #52be80",   # Phone screen — green
        }
        icon = status[:2] if status else ""
        style = style_map.get(icon, "")
        return Text(status, style=style)

    @property
    def followup_text(self) -> Text:
        label = self.followup_display
        if label == "—":
            return Text("—", style="dim")
        from datetime import date
        try:
            d = date.fromisoformat(self.follow_up_date or "")
            overdue = d < date.today() and not self.follow_up_sent
            style = "bold #ff4444" if overdue else ("dim #888888" if self.follow_up_sent else "#f39c12")
        except ValueError:
            style = "#f39c12"
        return Text(label, style=style)

    @property
    def pay_text(self) -> Text:
        label = self.pay_display
        return Text(label, style="dim" if label == "—" else "#a8d8ea")


    @property
    def location_text(self) -> Text:
        label = self.location_display
        if label == "—":
            return Text("—", style="dim")
        remote = "remote" in label.lower()
        style = "#52be80" if remote else "#e0e0e0"
        return Text(label, style=style)

    # -------------------------------------------------------------- detail pane

    @property
    def detail_markup(self) -> str:
        """Rich markup for the live detail pane (4 lines, height: 6 in CSS)."""

        # ── Line 1: company · role · status  (context anchor) ──────────────
        line1 = (
            f"[bold #a8d8ea]{self.company}[/]"
            f"  [dim]·[/]  [bold]{self.role}[/]"
            f"  [dim]·[/]  {self.status or '—'}"
        )

        # ── Line 2: compact file checklist ──────────────────────────────────
        _CHECK = {
            "JD":         "JD.md",
            "Résumé":     "resume-tailored.md",
            "Cover":      "cover-letter.md",
            "ATS":        "ats-report.md",
            "HR":         "hr-review.md",
            "RedTeam":    "red-team-report.md",
            "Prep":       "interview-prep.md",
            "Follow-up":  "follow-up.md",
        }
        fp = self.files_present or {}
        parts = []
        for label, fname in _CHECK.items():
            present = fp.get(fname, False)
            if present:
                parts.append(f"[#44cc44]✔ {label}[/]")
            else:
                parts.append(f"[dim]✗ {label}[/]")
        line2 = "  " + "  ".join(parts)

        # ── Line 3: meta not shown in table ─────────────────────────────────
        loc   = self.location_display
        loc_s = f"[#52be80]{loc}[/]" if "remote" in loc.lower() else f"[#c0c0c0]{loc}[/]"
        applied_s = (
            f"[#a8d8ea]{self.applied_date}[/]"
            if self.applied_date else "[dim]not yet applied[/]"
        )
        line3 = (
            f"  Applied: {applied_s}"
            f"   Pay: [#a8d8ea]{self.pay_display}[/]"
            f"   Loc: {loc_s}"
            f"   Source: [dim]{self.source or '—'}[/]"
        )

        # ── Line 4: next action ─────────────────────────────────────────────
        status_key = (self.status or "").strip()
        _, action_cmd = _NEXT_ACTION.get(
            status_key,
            ("funnel", "career funnel  (check pipeline)"),
        )
        action_cmd = action_cmd.replace("{slug}", self.slug)
        line4 = f"  [dim]Next:[/]  [bold #ffd580]{action_cmd}[/bold #ffd580]"

        return f"{line1}\n{line2}\n{line3}\n{line4}"


def get_mode_info(root: Path) -> dict:
    """Detect whether the runtime is in mock or live mode and why.

    Returns a dict with keys:
        mode        "mock" | "live" | "unknown"
        family      active model family name
        reason      human-readable explanation (mock only)
        missing_key env-var name that is absent (mock due to missing key)
        tier1/tier2 provider names (live only)
    """
    import os
    try:
        models_cfg = yaml.safe_load(
            (root / "config" / "models.yaml").read_text(encoding="utf-8")
        ) or {}
        user_path = root / "config" / "user.yaml"
        user_cfg = yaml.safe_load(user_path.read_text(encoding="utf-8")) or {}                    if user_path.exists() else {}
    except Exception as exc:
        return {"mode": "unknown", "reason": f"Could not read config: {exc}"}

    family_override = (user_cfg.get("models") or {}).get("family") or ""
    active_family   = family_override or models_cfg.get("active_family", "mock")

    families  = models_cfg.get("families",  {})
    providers = models_cfg.get("providers", {})

    family_cfg   = families.get(active_family, {})
    tier1_name   = family_cfg.get("tier1", "mock")
    tier2_name   = family_cfg.get("tier2", "mock")
    tier1_spec   = providers.get(tier1_name, {})

    # Explicit mock adapter
    if tier1_spec.get("adapter") == "mock" or active_family == "mock":
        return {
            "mode":   "mock",
            "family": active_family,
            "reason": f"Model family '{active_family}' uses the mock adapter — responses are canned.",
        }

    # Missing API key → runtime will also fall back to mock
    key_env = tier1_spec.get("api_key_env", "")
    if key_env and not os.environ.get(key_env):
        return {
            "mode":        "mock",
            "family":      active_family,
            "missing_key": key_env,
            "reason": (
                f"{key_env} is not set. "
                f"Without an API key the mock adapter is used and responses are fake. "
                f"Set {key_env} in your environment to enable real AI."
            ),
        }

    return {
        "mode":  "live",
        "family": active_family,
        "tier1":  tier1_name,
        "tier2":  tier2_name,
    }


def _extract_from_run_history(run_history: list, agent: str, field: str):
    """Walk run_history in reverse and return the first matching field."""
    for run in reversed(run_history):
        if run.get("agent") == agent and field in run:
            return run[field]
    return None


def _parse_frontmatter(path: Path) -> dict:
    """Robust YAML frontmatter reader.

    Handles: missing closing ---, CRLF line endings, truncated files.
    Falls back to line-by-line regex extraction if yaml.safe_load fails.
    """
    import re as _re
    text = path.read_text(encoding="utf-8", errors="replace")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Strip the opening ---
    if text.startswith("---\n"):
        body = text[4:]
    else:
        body = text

    # Grab only the content before the closing --- (or end of file)
    fm_text = body.split("\n---")[0] if "\n---" in body else body

    # Attempt full YAML parse
    try:
        fm = yaml.safe_load(fm_text) or {}
        if isinstance(fm, dict):
            return fm
    except Exception:
        pass

    # Fallback: regex scalar extraction from first 60 lines
    fm = {}
    for line in fm_text.splitlines()[:60]:
        m = _re.match(r"^(\w+):\s*(.+)$", line)
        if m:
            key = m.group(1)
            val = m.group(2).strip().strip("'\"")
            # coerce obvious types
            if val.lower() == "true":   val = True
            elif val.lower() == "false": val = False
            else:
                try:    val = int(val)
                except ValueError:
                    try: val = float(val)
                    except ValueError: pass
            fm[key] = val
    return fm


def load_applications(vault_root: Path) -> list[ApplicationRow]:
    """Return one ApplicationRow per valid application folder, sorted by status priority."""
    apps_dir = vault_root / "300-Applications"
    if not apps_dir.is_dir():
        return []

    rows: list[ApplicationRow] = []
    for slug_dir in sorted(apps_dir.iterdir()):
        if not slug_dir.is_dir():
            continue
        ja = slug_dir / "Job_Analysis.md"
        if not ja.exists():
            continue
        try:
            fm = _parse_frontmatter(ja)
        except Exception:
            continue
        if not fm:
            continue

        run_history: list = fm.get("run_history") or []

        # hr_verdict and trust may be top-level (set by agents) or in run_history
        hr_verdict     = fm.get("hr_verdict") or _extract_from_run_history(
                             run_history, "hr-review", "overall_verdict")
        red_team_trust = fm.get("red_team_trust_score") or _extract_from_run_history(
                             run_history, "red-team-audit", "trust_score")

        # Compute file presence for the detail pane checklist
        _TRACKED = [
            "JD.md", "resume-tailored.md", "cover-letter.md",
            "ats-report.md", "hr-review.md", "red-team-report.md",
            "interview-prep.md", "follow-up.md",
        ]
        files_present = {f: (slug_dir / f).is_file() for f in _TRACKED}

        rows.append(ApplicationRow(
            slug           = slug_dir.name,
            company        = fm.get("company")      or slug_dir.name,
            role           = fm.get("role")          or "—",
            status         = fm.get("status")        or "—",
            match_score    = fm.get("match_score"),
            ats_score      = fm.get("ats_score")     or None,
            ats_verdict    = fm.get("ats_verdict"),
            hr_verdict     = hr_verdict,
            red_team_trust = int(red_team_trust) if red_team_trust else None,
            salary_listed  = fm.get("salary_listed"),
            location       = fm.get("location"),
            remote         = fm.get("remote"),
            follow_up_date = str(fm["follow_up_date"]) if fm.get("follow_up_date") else None,
            follow_up_sent = bool(fm.get("follow_up_sent", False)),
            applied_date   = str(fm["applied_date"])   if fm.get("applied_date")   else None,
            source         = fm.get("source"),
            files_present  = files_present,
        ))

    # Sort: applied first, then ready-to-apply, then tailored, then intake
    STATUS_ORDER = {"🔵": 0, "📦": 1, "📝": 2, "📋": 3, "🎯": 4}
    rows.sort(key=lambda r: STATUS_ORDER.get(r.status[:2] if r.status else "", 9))
    return rows
