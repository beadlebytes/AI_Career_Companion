"""agents._runner — Shared agent helpers.

Agents are Python orchestrators; they call scripts (deterministic) and skills
(LLM-prompted). This module is the glue:
  * run_script(): subprocess a bin/<script>.py, write a state envelope.
  * run_skill():  subprocess bin/run_skill.py for an LLM skill — the runner
                  writes its own (richer) envelope, so we don't duplicate.
"""
from __future__ import annotations

import datetime as _dt
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from runtime.kernel import Kernel
from runtime.state import StateEnvelope, write_step
from runtime.logger import get_logger


def run_script(
    kernel: Kernel,
    *,
    script: str,
    payload: dict,
    skill_name: str,
    step: int,
    agent: str,
) -> tuple[dict, StateEnvelope]:
    """Run bin/<script>.py with payload on stdin, capture stdout JSON.

    Returns (script_result_dict, state_envelope_written_to_disk).
    """
    log = get_logger(kernel, "runs")
    script_path = kernel.root / "bin" / f"{script}.py"
    if not script_path.is_file():
        raise FileNotFoundError(f"script not found: {script_path}")

    started = _dt.datetime.utcnow()
    log.info("script.start", run_id=kernel.run_id, agent=agent, skill=skill_name, script=script, step=step)

    proc = subprocess.run(
        [sys.executable, str(script_path)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
    )
    duration_ms = int((_dt.datetime.utcnow() - started).total_seconds() * 1000)

    stdout = proc.stdout.strip()
    stderr = proc.stderr.strip()

    try:
        result = json.loads(stdout) if stdout else {}
    except json.JSONDecodeError:
        result = {"success": False, "message": "non-JSON stdout", "data": {"stdout": stdout, "stderr": stderr}}

    success = bool(result.get("success", proc.returncode == 0))
    status = "ok" if success else "error"

    env = StateEnvelope(
        run_id=kernel.run_id,
        step=step,
        skill=skill_name,
        agent=agent,
        schema=f"{skill_name}.v1",
        status=status,
        duration_ms=duration_ms,
        cost_usd=float(result.get("cost_usd", 0.0)),
        model=None,
        tier="none",
        inputs={"payload_keys": sorted(payload.keys()), "script": script},
        payload=result,
        warnings=list(result.get("warnings", [])),
        errors=([result.get("message", "unknown")] if not success else []),
        ended_at=_dt.datetime.utcnow().isoformat() + "Z",
    )
    write_step(kernel.runs_dir(), env)

    log.info(
        "script.end",
        run_id=kernel.run_id, agent=agent, skill=skill_name, status=status,
        duration_ms=duration_ms, returncode=proc.returncode,
    )
    if not success:
        get_logger(kernel, "errors").error(
            "script.failed",
            run_id=kernel.run_id, skill=skill_name,
            message=result.get("message"), stderr=stderr[:1000],
        )
    return result, env


def run_skill(
    kernel: Kernel,
    *,
    skill_name: str,
    inputs: dict,
    step: int,
    agent: str,
) -> dict:
    """Invoke an LLM skill via bin/run_skill.py.

    Does NOT write a duplicate envelope — bin/run_skill.py already persists a
    richer one (model, tokens, parsed payload, schema warnings) at
    .runs/<run_id>/<step>_<skill>.yaml. We shell out, capture the ScriptResult,
    and let the runner own the state file.
    """
    log = get_logger(kernel, "runs")
    runner_path = kernel.root / "bin" / "run_skill.py"
    if not runner_path.is_file():
        raise FileNotFoundError(f"skill runner not found: {runner_path}")

    started = _dt.datetime.utcnow()
    log.info("skill.start", run_id=kernel.run_id, agent=agent, skill=skill_name, step=step)

    payload = {
        "skill_name": skill_name,
        "run_id": kernel.run_id,
        "step": step,
        "agent": agent,
        "inputs": inputs,
    }
    proc = subprocess.run(
        [sys.executable, str(runner_path)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
    )
    duration_ms = int((_dt.datetime.utcnow() - started).total_seconds() * 1000)

    stdout = proc.stdout.strip()
    stderr = proc.stderr.strip()
    try:
        result = json.loads(stdout) if stdout else {}
    except json.JSONDecodeError:
        result = {"success": False, "message": "non-JSON stdout from run_skill",
                  "data": {"stdout": stdout, "stderr": stderr}}

    success = bool(result.get("success", proc.returncode == 0))
    log.info(
        "skill.end",
        run_id=kernel.run_id, agent=agent, skill=skill_name,
        status="ok" if success else "error",
        duration_ms=duration_ms, returncode=proc.returncode,
        cost_usd=float(result.get("cost_usd", 0.0)),
    )
    if not success:
        get_logger(kernel, "errors").error(
            "skill.failed",
            run_id=kernel.run_id, skill=skill_name,
            message=result.get("message"), stderr=stderr[:1000],
        )
    return result
