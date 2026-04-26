"""tui/screens/output.py — full-screen command output viewer.

Pushed on top of the dashboard when any career command runs.
Press Escape or q to pop back to the dashboard.
"""
from __future__ import annotations

import asyncio
import sys
import os
from pathlib import Path

from textual import work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Footer, Header, RichLog, Static

ROOT    = Path(__file__).resolve().parents[2]
_CAREER = str(ROOT / "career.py")

# Lazy import so we don't force a circular dep at module load time
def _get_mode_info() -> dict:
    from tui.data import get_mode_info
    return get_mode_info(ROOT)


class CommandOutputScreen(Screen):
    """Full-screen output viewer for a single career command."""

    BINDINGS = [
        Binding("escape", "go_back", "Back to Dashboard"),
        Binding("q",      "go_back", "Back to Dashboard"),
    ]

    def __init__(self, command: list[str]) -> None:
        super().__init__()
        self._command = command          # e.g. ["status", "--slug", "acme"]
        self._title_label = f"career {' '.join(command)}"

    # ---------------------------------------------------------------- layout

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("", id="mode-banner")          # amber if mock, green if live
        yield Static(
            f" [bold cyan]$ career {' '.join(self._command)}[/bold cyan]",
            id="cmd-label",
        )
        yield RichLog(
            id="output-log",
            highlight=True,
            markup=True,
            wrap=True,
        )
        yield Footer()

    def on_mount(self) -> None:
        self.title     = "AI Career Companion"
        self.sub_title = self._title_label
        self._apply_mode_banner()
        self._stream_output()

    # ---------------------------------------------------------- mode banner

    def _apply_mode_banner(self) -> None:
        info   = _get_mode_info()
        banner = self.query_one("#mode-banner", Static)
        if info["mode"] == "mock":
            missing = info.get("missing_key", "")
            if missing:
                msg = (f" \u26a0  MOCK MODE  \u2014  {missing} is not set.  "
                       f"No AI is being contacted. Output below is canned/fake.")
            else:
                msg = (f" \u26a0  MOCK MODE  \u2014  {info.get('reason', '')}  "
                       f"No AI is being contacted. Output below is canned/fake.")
            banner.update(msg)
            banner.add_class("mock-banner")
        elif info["mode"] == "live":
            msg = (f" \u2713  LIVE  \u2014  {info['family']}  "
                   f"(tier1: {info['tier1']} / tier2: {info['tier2']})")
            banner.update(msg)
            banner.add_class("live-banner")

    # ---------------------------------------------------------------- runner

    @work(exclusive=False, thread=False)
    async def _stream_output(self) -> None:
        log  = self.query_one("#output-log", RichLog)
        info = _get_mode_info()
        env  = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"]       = "1"

        # If mock — write a hard warning block before any output
        if info["mode"] == "mock":
            missing = info.get("missing_key", "")
            log.write("[bold yellow on dark_red]" + "─" * 72 + "[/]")
            log.write("[bold yellow on dark_red]  ⚠  MOCK MODE — NO AI IS BEING CONTACTED                              [/]")
            if missing:
                log.write(f"[bold yellow on dark_red]  {missing} is not set in your environment.                    [/]")
            log.write("[bold yellow on dark_red]  All output below is pre-canned / fake. Nothing real will happen.   [/]")
            log.write("[bold yellow on dark_red]  To use real AI: set your API key, then restart the TUI.            [/]")
            log.write("[bold yellow on dark_red]" + "─" * 72 + "[/]")
            log.write("")

        try:
            proc = await asyncio.create_subprocess_exec(
                sys.executable, _CAREER, *self._command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                cwd=str(ROOT),
                env=env,
            )
            assert proc.stdout
            async for raw in proc.stdout:
                log.write(raw.decode(errors="replace").rstrip())
            await proc.wait()
            if proc.returncode == 0:
                log.write("\n[bold green]✓ Done — press Escape or q to return[/bold green]")
            else:
                log.write(
                    f"\n[bold red]✗ Exit {proc.returncode} — press Escape or q to return[/bold red]"
                )
        except Exception as exc:
            log.write(f"[bold red]Error: {exc}[/bold red]")
            log.write("[dim]Press Escape or q to return[/dim]")

    # ---------------------------------------------------------------- actions

    def action_go_back(self) -> None:
        self.app.pop_screen()
