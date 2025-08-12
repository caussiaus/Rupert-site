"""
Sandbox executor shell. In production this would spin a docker/k8s/microVM.
Here we just write a run record and return a run_id.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Dict, List
import threading
import json

from protocols.objects import AnalysisPlan, RunManifest, Request


RUNS_DIR = Path(os.getenv("RUNS_DIR", "/home/tempuser/03_projects/storage/runs"))


def _sys_usage() -> Dict[str, float]:
    try:
        import psutil  # type: ignore
        return {
            "cpu_pct": psutil.cpu_percent(interval=None),
            "mem_pct": psutil.virtual_memory().percent,
        }
    except Exception:
        return {"cpu_pct": 0.0, "mem_pct": 0.0}


def _write_trace(run_id: str, tools: List[str]) -> None:
    """Background writer that simulates stepwise progress for UI demo."""
    trace_path = RUNS_DIR / f"{run_id}.trace.json"
    steps = []
    for idx, tool in enumerate(tools, start=1):
        steps.append({"step": idx, "tool": tool, "status": "started", "rationale": f"Executing tool '{tool}' for objective parsing and data acquisition"})
        trace_path.write_text(json.dumps({
            "steps": steps,
            "progress": int(idx * 100 / max(1, len(tools))),
            "sys": _sys_usage()
        }))
        time.sleep(1)
        steps[-1]["status"] = "completed"
        trace_path.write_text(json.dumps({
            "steps": steps,
            "progress": int(idx * 100 / max(1, len(tools))),
            "sys": _sys_usage()
        }))
        time.sleep(0.5)


def run_in_sandbox(request: Request, plan: AnalysisPlan, manifest: RunManifest) -> str:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    run_id = f"run_{int(time.time())}"
    record = {
        "request_id": request.id,
        "objective": request.objective,
        "tools": [t.value for t in plan.tools],
        "sandbox_driver": plan.sandbox_policy.driver,
        "manifest_walltime": manifest.walltime_seconds,
        "agent_seed_path": manifest.agent_seed_path,
        "agent_persona": manifest.agent_persona,
    }
    # Write valid JSON so /agent/{id}/status can parse it
    (RUNS_DIR / f"{run_id}.json").write_text(json.dumps(record))
    # Start background trace writer (non-blocking)
    try:
        tools = [t.value for t in plan.tools]
        th = threading.Thread(target=_write_trace, args=(run_id, tools), daemon=True)
        th.start()
    except Exception:
        pass
    return run_id


