"""tui/screens/menu.py — Main menu screen.

Shown when the user presses Escape or q from the dashboard.
Three options: Dashboard, Settings, Exit.
"""
from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Footer, Header, Label, ListItem, ListView, Static


_MENU_ITEMS = [
    ("dashboard", "  Dashboard     Return to the pipeline dashboard"),
    ("settings",  "  Settings      Configure AI provider"),
    ("exit",      "  Exit          Quit AI Career Companion"),
]


class MainMenuScreen(Screen):
    """Top-level navigation menu."""

    BINDINGS = [
        Binding("escape", "go_dashboard", "Dashboard", show=False),
        Binding("d",      "go_dashboard", "Dashboard"),
        Binding("c",      "go_settings",  "Settings"),
        Binding("x",      "go_exit",      "Exit"),
    ]

    # ---------------------------------------------------------------- layout

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("", id="menu-spacer")
        yield Static(
            "  AI Career Companion",
            id="menu-title",
        )
        yield Static(
            "  ─────────────────────────────────────",
            id="menu-rule",
        )
        yield ListView(id="menu-list")
        yield Static("", id="menu-footer")
        yield Footer()

    def on_mount(self) -> None:
        self.title     = "AI Career Companion"
        self.sub_title = "Main Menu"
        lv = self.query_one("#menu-list", ListView)
        for _id, label in _MENU_ITEMS:
            lv.append(ListItem(Label(label)))
        lv.focus()

    # ---------------------------------------------------------------- events

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        idx = self.query_one("#menu-list", ListView).index
        if idx == 0:
            self.action_go_dashboard()
        elif idx == 1:
            self.action_go_settings()
        elif idx == 2:
            self.action_go_exit()

    # ---------------------------------------------------------------- actions

    def action_go_dashboard(self) -> None:
        self.dismiss(False)          # False = "don't exit"

    def action_go_settings(self) -> None:
        from .config import ConfigScreen
        self.app.push_screen(ConfigScreen())

    def action_go_exit(self) -> None:
        self.dismiss(True)           # True = "exit the app"
