"""tui/screens/config.py — AI provider config screen.

Press `c` from the dashboard to open.
Shows detected AI tools, lets the user select one, saves to config/user.yaml.
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml
from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Footer, Header, Label, ListItem, ListView, Static

ROOT = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run_detect() -> dict:
    """Run the detection script in-process and return the manifest."""
    sys.path.insert(0, str(ROOT))
    try:
        from bin.detect_ai import detect
        return detect()
    except Exception as exc:
        return {"available": [], "unavailable": [], "error": str(exc)}


def _active_family(root: Path) -> str:
    """Read the currently active family from user.yaml (or models.yaml default)."""
    try:
        user_path = root / "config" / "user.yaml"
        if user_path.exists():
            u = yaml.safe_load(user_path.read_text(encoding="utf-8")) or {}
            fam = (u.get("models") or {}).get("family")
            if fam:
                return fam
        models_cfg = yaml.safe_load(
            (root / "config" / "models.yaml").read_text(encoding="utf-8")
        ) or {}
        return models_cfg.get("active_family", "mock")
    except Exception:
        return "mock"


def _save_family(root: Path, family: str) -> None:
    """Write the selected family to config/user.yaml."""
    user_path = root / "config" / "user.yaml"
    try:
        existing = yaml.safe_load(user_path.read_text(encoding="utf-8")) or {}
    except Exception:
        existing = {}

    if "models" not in existing or not isinstance(existing["models"], dict):
        existing["models"] = {}
    existing["models"]["family"] = family

    user_path.write_text(
        yaml.dump(existing, default_flow_style=False, allow_unicode=True),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Config screen
# ---------------------------------------------------------------------------

class ConfigScreen(Screen):
    """Select the active AI provider and save to user.yaml."""

    BINDINGS = [
        Binding("escape", "go_back", "Back"),
        Binding("q",      "go_back", "Back"),
        Binding("enter",  "select",  "Select"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._manifest: dict   = {}
        self._options:  list   = []   # list of available tool dicts
        self._current_family   = _active_family(ROOT)

    # ---------------------------------------------------------------- layout

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("", id="config-status")
        yield Static(
            "  Use ↑ ↓ to move, Enter to activate, Esc / q to go back.",
            id="config-hint",
        )
        yield ListView(id="ai-list")
        yield Static("", id="config-footer")
        yield Footer()

    def on_mount(self) -> None:
        self.title     = "AI Career Companion"
        self.sub_title = "Configure AI Provider"
        self._load_options()

    # ---------------------------------------------------------------- loader

    def _load_options(self) -> None:
        status = self.query_one("#config-status", Static)
        status.update("  Scanning for AI tools …")

        manifest = _run_detect()
        self._manifest = manifest
        self._options  = manifest.get("available", [])

        lv = self.query_one("#ai-list", ListView)
        lv.clear()

        for opt in self._options:
            is_active = (opt["family"] == self._current_family)
            tick      = "●" if is_active else "○"
            label     = opt["display"]

            # Append extra info (version, key status, models)
            extras = []
            if opt.get("version"):
                extras.append(opt["version"])
            if opt.get("binary_path"):
                extras.append(opt["binary_path"])
            if opt.get("api_key_env"):
                key_ok = opt.get("api_key_set", False)
                extras.append(
                    f"{opt['api_key_env']}: {'✔ set' if key_ok else '✗ not set'}"
                )
            if opt.get("models"):
                extras.append("models: " + ", ".join(opt["models"][:3]))

            detail = f"  [{', '.join(extras)}]" if extras else ""
            lv.append(ListItem(Label(f"  {tick}  {label}{detail}")))

        active_line = f"  Active: {self._current_family}"
        status.update(active_line)

        footer = self.query_one("#config-footer", Static)
        footer.update(
            f"  {len(self._options)} option(s) found. "
            f"Not found: {', '.join(manifest.get('unavailable', [])) or 'none'}"
        )

        # Give the list keyboard focus
        lv.focus()

    # ---------------------------------------------------------------- actions

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Fires when the user presses Enter on a list item."""
        idx = self.query_one("#ai-list", ListView).index
        if idx is None or idx < 0 or idx >= len(self._options):
            return
        self._activate(idx)

    def action_select(self) -> None:
        """Fallback: also callable via binding."""
        lv  = self.query_one("#ai-list", ListView)
        idx = lv.index
        if idx is None or idx < 0 or idx >= len(self._options):
            return
        self._activate(idx)

    def _activate(self, idx: int) -> None:
        chosen = self._options[idx]
        family = chosen["family"]
        try:
            _save_family(ROOT, family)
            self._current_family = family
            status = self.query_one("#config-status", Static)
            status.update(f"  ✔  Saved — Active: {chosen['display']}")
            self._load_options()
        except Exception as exc:
            status = self.query_one("#config-status", Static)
            status.update(f"  ✗  Error saving: {exc}")

    def action_go_back(self) -> None:
        self.dismiss(True)
