"""runtime.budget — Per-run + per-day cost guardrails.

A run's cumulative spend is tracked in .runs/<run-id>/.budget.json.
Daily spend is tracked in logs/.budget-daily.json (rolling).
"""
from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path
from typing import Any


class BudgetExceeded(RuntimeError):
    pass


class BudgetTracker:
    def __init__(self, kernel, run_id: str):
        self.k = kernel
        self.run_id = run_id
        b = kernel.skills.budget()
        self.per_run_limit = float(b.get("per_run_usd", 1.5))
        self.per_day_limit = float(b.get("per_day_usd", 10.0))
        self.warn_at = float(b.get("warn_at_pct", 75)) / 100.0
        self._run_file = kernel.runs_dir() / run_id / ".budget.json"
        self._day_file = kernel.logs_dir() / ".budget-daily.json"

    # -- per-run --------------------------------------------------------------
    def _load_run(self) -> dict:
        if not self._run_file.is_file():
            return {"total_usd": 0.0, "calls": []}
        return json.loads(self._run_file.read_text(encoding="utf-8"))

    def _save_run(self, data: dict) -> None:
        self._run_file.parent.mkdir(parents=True, exist_ok=True)
        self._run_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # -- per-day --------------------------------------------------------------
    def _today(self) -> str:
        return _dt.date.today().isoformat()

    def _load_day(self) -> dict:
        if not self._day_file.is_file():
            return {}
        return json.loads(self._day_file.read_text(encoding="utf-8"))

    def _save_day(self, data: dict) -> None:
        self._day_file.parent.mkdir(parents=True, exist_ok=True)
        self._day_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # -- public ---------------------------------------------------------------
    def add(self, cost_usd: float, *, skill: str, tier: str | None) -> None:
        if cost_usd <= 0:
            return
        run = self._load_run()
        run["total_usd"] = round(run["total_usd"] + cost_usd, 6)
        run["calls"].append({
            "ts": _dt.datetime.utcnow().isoformat() + "Z",
            "skill": skill, "tier": tier, "cost_usd": cost_usd,
        })
        self._save_run(run)

        day = self._load_day()
        today = self._today()
        day[today] = round(day.get(today, 0.0) + cost_usd, 6)
        self._save_day(day)

        if run["total_usd"] >= self.per_run_limit:
            raise BudgetExceeded(
                f"Per-run budget exceeded: ${run['total_usd']:.4f} >= ${self.per_run_limit}"
            )
        if day[today] >= self.per_day_limit:
            raise BudgetExceeded(
                f"Per-day budget exceeded: ${day[today]:.4f} >= ${self.per_day_limit}"
            )

    def status(self) -> dict:
        run = self._load_run()
        day = self._load_day().get(self._today(), 0.0)
        return {
            "run_total_usd": run.get("total_usd", 0.0),
            "run_limit_usd": self.per_run_limit,
            "day_total_usd": day,
            "day_limit_usd": self.per_day_limit,
        }
