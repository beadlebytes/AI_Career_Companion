#!/usr/bin/env python3
"""bin/env_setup.py — dependency detection and optional pip-install helper.

Parses requirements.txt, checks each package is importable, and offers to
pip-install missing Python packages (with explicit consent). System-level
dependencies (e.g. GTK for WeasyPrint) are never auto-installed — the script
prints the exact manual steps for each OS instead.

Input (stdin JSON):
    { "auto_fix": true|false }   # false = report only, no installs

Output (stdout JSON): ScriptResult with:
    data.checks        — per-package status list
    data.missing_pip   — pip-installable packages that are absent
    data.installed     — packages actually installed this run
    data.install_errors
    data.system_guidance — { pkg_name: "instructions string" }
    data.os            — platform.system() value
"""
from __future__ import annotations

import importlib
import platform
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bin._script_contract import ScriptResult, run_script  # noqa: E402

# ---------------------------------------------------------------------------
# Pip name → importable module name (only entries that differ)
# ---------------------------------------------------------------------------
_IMPORT_NAME: dict[str, str] = {
    "PyYAML":               "yaml",
    "python-docx":          "docx",
    "weasyprint":           "weasyprint",
    "reportlab":            "reportlab",
    "anthropic":            "anthropic",
    "jsonschema":           "jsonschema",
    "markdown":             "markdown",
    "rich":                 "rich",
    "pytest":               "pytest",
    "textual":              "textual",
    "textual-plotext":      "textual_plotext",
    "openai":               "openai",
    "google-generativeai":  "google.generativeai",
    "fonttools":            "fonttools",
    "Pillow":               "PIL",
    "pydyf":                "pydyf",
    "cffi":                 "cffi",
    "tinyhtml5":            "tinyhtml5",
    "tinycss2":             "tinycss2",
    "cssselect2":           "cssselect2",
    "Pyphen":               "pyphen",
}

# Packages whose pip install succeeds but that need OS-level libs to import
_SYSTEM_DEP_PKGS: set[str] = {"weasyprint"}

_GTK_GUIDANCE: dict[str, str] = {
    "Windows": (
        "WeasyPrint needs the GTK3 runtime (provides libgobject-2.0-0).\n"
        "  1. Download the installer (~40 MB, signed by the GTK project):\n"
        "     https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer"
        "/releases/latest\n"
        "  2. Run it and accept the defaults (it adds GTK to your PATH).\n"
        "  3. Restart your terminal, then run:  career doctor\n"
        "  Note: ReportLab is used automatically until GTK is present."
    ),
    "Darwin": (
        "WeasyPrint needs Cairo and Pango. Install via Homebrew:\n"
        "  brew install cairo pango\n"
        "  Then restart your terminal and run:  career doctor"
    ),
    "Linux": (
        "WeasyPrint needs Cairo and Pango. Install via your package manager:\n"
        "  Ubuntu/Debian:  sudo apt install libcairo2 libpango-1.0-0\n"
        "  Fedora/RHEL:    sudo dnf install cairo pango\n"
        "  Arch:           sudo pacman -S cairo pango\n"
        "  Then run:  career doctor"
    ),
}


def _parse_requirements(root: Path) -> list[dict]:
    """Return list of package dicts from requirements.txt."""
    req_path = root / "requirements.txt"
    if not req_path.exists():
        return []
    pkgs = []
    for raw in req_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        # Commented-out lines are optional/future packages
        optional = line.startswith("#")
        if optional:
            line = line.lstrip("#").strip()
        # Skip pure comment lines with no package name
        if not line or line.startswith("#"):
            continue
        pip_name = re.split(r"[>=<!;\[ ]", line)[0].strip()
        # skip separator comments (--- Core ---) and bare words with no dot/alnum pattern
        if not pip_name or pip_name.startswith("-") or " " in pip_name:
            continue
        pkgs.append({
            "pip_name":        pip_name,
            "import_name":     _IMPORT_NAME.get(pip_name, pip_name.lower().replace("-", "_")),
            "optional":        optional,
            "has_system_deps": pip_name in _SYSTEM_DEP_PKGS,
        })
    return pkgs


def _check_importable(import_name: str, has_system_deps: bool) -> tuple[bool, str]:
    """Attempt to import a module; return (ok, detail)."""
    try:
        importlib.import_module(import_name)
        return True, "installed"
    except ImportError:
        return False, "not installed"
    except OSError as e:
        if has_system_deps:
            return False, f"installed — missing system library ({e})"
        return False, f"OSError: {e}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def _pip_install(packages: list[str]) -> tuple[bool, str]:
    """Run pip install for the given package names. Returns (ok, last_line)."""
    cmd = [sys.executable, "-m", "pip", "install"] + packages
    proc = subprocess.run(cmd, capture_output=True, text=True)
    lines = (proc.stdout + proc.stderr).strip().splitlines()
    last = lines[-1] if lines else ""
    return proc.returncode == 0, last


def main(params: dict) -> ScriptResult:
    root      = Path(__file__).resolve().parents[1]
    auto_fix  = bool(params.get("auto_fix", False))
    os_name   = platform.system()   # Windows | Darwin | Linux

    packages = _parse_requirements(root)
    if not packages:
        return ScriptResult(
            success=False,
            message="requirements.txt not found or empty",
            data={},
        )

    checks:          list[dict] = []
    missing_pip:     list[str]  = []   # pip-installable, not present
    needs_system:    list[str]  = []   # pip installed but missing OS lib
    installed:       list[str]  = []
    install_errors:  list[str]  = []

    for pkg in packages:
        ok, detail = _check_importable(pkg["import_name"], pkg["has_system_deps"])
        if ok:
            status = "ok"
        elif pkg["optional"]:
            status = "optional_missing"
        else:
            status = "missing"

        checks.append({
            "pip_name": pkg["pip_name"],
            "status":   status,
            "detail":   detail,
            "optional": pkg["optional"],
        })

        if not ok and not pkg["optional"]:
            if pkg["has_system_deps"] and "system library" in detail:
                needs_system.append(pkg["pip_name"])
            else:
                missing_pip.append(pkg["pip_name"])

    # Offer / run pip installs for Python-level missing packages
    if missing_pip and auto_fix:
        ok, msg = _pip_install(missing_pip)
        if ok:
            installed = list(missing_pip)
        else:
            install_errors.append(msg)

    # Build per-package system guidance
    system_guidance: dict[str, str] = {
        pkg: _GTK_GUIDANCE.get(os_name, _GTK_GUIDANCE["Linux"])
        for pkg in needs_system
    }

    ok_count      = sum(1 for c in checks if c["status"] == "ok")
    missing_count = len(missing_pip)
    system_count  = len(needs_system)
    success       = missing_count == 0 and system_count == 0

    return ScriptResult(
        success=success,
        message=f"env: {ok_count} ok, {missing_count} pip-missing, {system_count} need system install",
        data={
            "checks":          checks,
            "missing_pip":     missing_pip,
            "installed":       installed,
            "install_errors":  install_errors,
            "system_guidance": system_guidance,
            "os":              os_name,
        },
    )


if __name__ == "__main__":
    sys.exit(run_script(main))
