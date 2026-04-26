"""tui/app.py — AI Career Companion TUI (Textual).

Entry point:  python -m tui.app   or   career tui
"""
from __future__ import annotations

import sys
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import DataTable, Footer, Header, Static

from .data import ApplicationRow, get_mode_info, load_applications
from .screens import CommandOutputScreen, ConfigScreen, MainMenuScreen

ROOT  = Path(__file__).resolve().parents[1]
VAULT = ROOT / "vault"
_CAREER = str(ROOT / "career.py")

# Status priority used in sort (matches data.py)
_STATUS_ICON: dict[str, str] = {
    "🔵": "Applied",
    "📦": "Ready",
    "📝": "Tailored",
    "📋": "Intake",
    "🎯": "Evaluated",
    "👤": "Phone Screen",
}


class PipelineApp(App):
    """AI Career Companion — pipeline dashboard."""

    TITLE    = "AI Career Companion"
    CSS_PATH = [
        Path(__file__).parent / "styles" / "dark.tcss",
    ]

    BINDINGS = [
        Binding("q",      "main_menu",        "Menu"),
        Binding("escape", "main_menu",        "Menu", show=False),
        Binding("a",      "run_apply",        "Apply"),
        Binding("v",      "run_evaluate",     "Evaluate"),
        Binding("s",      "run_status",       "Status"),
        Binding("r",      "run_research",     "Research"),
        Binding("f",      "run_followup",     "Follow-up"),
        Binding("h",      "run_hr",           "HR Review"),
        Binding("T",      "run_redteam",      "Red Team"),
        Binding("i",      "run_interview",    "Interview"),
        Binding("o",      "run_outcome",      "Outcome"),
        Binding("e",      "run_export",       "Export"),
        Binding("d",      "run_director",     "Director"),
        Binding("c",      "open_config",      "Settings"),
        Binding("t",      "toggle_theme",     "Theme",   show=False),
        Binding("ctrl+r", "refresh_data",     "Refresh", show=False),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._rows: list[ApplicationRow] = []

    # ------------------------------------------------------------------ layout

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("", id="mode-banner")
        with Vertical(id="main"):
            yield DataTable(id="pipeline", cursor_type="row", zebra_stripes=True)
            yield Static("", id="detail-pane", markup=True)
        yield Footer()

    def on_mount(self) -> None:
        self.sub_title = "Pipeline Dashboard"
        self._set_mode_banner()
        self._populate_table()

    # ---------------------------------------------------------- mode banner

    def _set_mode_banner(self) -> None:
        info   = get_mode_info(ROOT)
        banner = self.query_one("#mode-banner", Static)
        if info["mode"] == "mock":
            missing = info.get("missing_key")
            if missing:
                msg = (f" ⚠  MOCK MODE  —  {missing} is not set. "
                       f"Responses are canned/fake. "
                       f"Set {missing} in your environment to use real AI.")
            else:
                msg = f" ⚠  MOCK MODE  —  {info.get('reason', '')}  Responses are canned/fake."
            banner.update(msg)
            banner.add_class("mock-banner")
            banner.remove_class("live-banner")
        elif info["mode"] == "live":
            msg = (f" ✓  LIVE  —  {info['family']}  "
                   f"(tier1: {info['tier1']} / tier2: {info['tier2']})")
            banner.update(msg)
            banner.add_class("live-banner")
            banner.remove_class("mock-banner")
        else:
            banner.update(f" ?  Mode unknown: {info.get('reason', '')}")

    # ---------------------------------------------------------- table builder

    def _populate_table(self) -> None:
        table = self.query_one("#pipeline", DataTable)
        table.clear(columns=True)
        table.add_columns(
            "Company", "Role", "Status",
            "Match", "ATS", "HR", "Trust",
            "Pay Range", "Location", "Follow-up", "Source",
        )
        self._rows = load_applications(VAULT)
        for row in self._rows:
            table.add_row(
                self._trunc(row.company, 22),
                self._trunc(row.role, 20),
                row.status_text,
                row.match_text,
                row.ats_text,
                row.hr_text,
                row.trust_text,
                row.pay_text,
                row.location_text,
                row.followup_text,
                row.source or "—",
            )
        if self._rows:
            table.focus()
            self._update_detail(0)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        self._update_detail(event.cursor_row)

    def _update_detail(self, cursor_row: int) -> None:
        pane = self.query_one("#detail-pane", Static)
        if 0 <= cursor_row < len(self._rows):
            pane.update(self._rows[cursor_row].detail_markup)
        else:
            pane.update("[dim] No application selected[/dim]")

    @staticmethod
    def _trunc(s: str, n: int) -> str:
        return s if len(s) <= n else s[: n - 1] + "…"

    # ---------------------------------------------------------- selection helper

    def _selected(self) -> ApplicationRow | None:
        table  = self.query_one("#pipeline", DataTable)
        cursor = table.cursor_row
        if 0 <= cursor < len(self._rows):
            return self._rows[cursor]
        return None

    # ---------------------------------------------------------- career runner

    def _run(self, *args: str) -> None:
        """Push a full-screen output viewer for the given career command."""
        screen = CommandOutputScreen(list(args))
        # Refresh dashboard table when we return from the output screen
        self.push_screen(screen, callback=lambda _: self._populate_table())

    # ---------------------------------------------------------- actions

    def action_run_apply(self) -> None:
        row = self._selected()
        if row:
            self._run("apply", "--slug", row.slug)

    def action_run_status(self) -> None:
        row = self._selected()
        if row:
            self._run("status", "--slug", row.slug)

    def action_run_research(self) -> None:
        row = self._selected()
        if row:
            self._run("research", "--slug", row.slug)

    def action_run_followup(self) -> None:
        row = self._selected()
        if row:
            self._run("follow-up", "--slug", row.slug)

    def action_run_hr(self) -> None:
        row = self._selected()
        if row:
            self._run("hr-review", "--slug", row.slug)

    def action_run_export(self) -> None:
        row = self._selected()
        if row:
            self._run("export", "--slug", row.slug, "--pdf")

    def action_run_director(self) -> None:
        self._run("director", "--save")

    def action_run_evaluate(self) -> None:
        row = self._selected()
        if row:
            self._run("evaluate", "--slug", row.slug)

    def action_run_redteam(self) -> None:
        row = self._selected()
        if row:
            self._run("red-team", "--slug", row.slug)

    def action_run_interview(self) -> None:
        row = self._selected()
        if row:
            self._run("interview-prep", "--slug", row.slug)

    def action_run_outcome(self) -> None:
        row = self._selected()
        if row:
            # Outcome requires a message; open status screen with a hint
            self._run("status", "--slug", row.slug)
            self.notify(
                "To record an outcome run: career outcome --slug "
                f"{row.slug} '<message>'",
                title="Outcome",
                severity="information",
                timeout=8,
            )

    def action_main_menu(self) -> None:
        """Push the main menu. Dismiss result=True means exit the app."""
        def _on_menu_dismiss(exit_app: object) -> None:
            if exit_app:
                self.exit()
            else:
                # Returning to dashboard — refresh banner and table
                self._set_mode_banner()
                self._populate_table()
        self.push_screen(MainMenuScreen(), callback=_on_menu_dismiss)

    def action_open_config(self) -> None:
        """Open the AI provider config screen."""
        def _on_dismiss(result: object) -> None:
            # Refresh banner in case the active family changed
            self._set_mode_banner()
        self.push_screen(ConfigScreen(), callback=_on_dismiss)

    def action_toggle_theme(self) -> None:
        self.dark = not self.dark

    def action_refresh_data(self) -> None:
        self._populate_table()


# --------------------------------------------------------------------------- #
# Light-theme variant — same layout, different CSS                             #
# --------------------------------------------------------------------------- #

class PipelineAppLight(PipelineApp):
    CSS_PATH = [
        Path(__file__).parent / "styles" / "light.tcss",
    ]


def run(dark: bool = True) -> None:
    app = PipelineApp() if dark else PipelineAppLight()
    app.run()


if __name__ == "__main__":
    run()
