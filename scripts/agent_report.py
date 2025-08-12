from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict


RUNS_DIR = Path(os.getenv("RUNS_DIR", "/home/tempuser/03_projects/storage/runs"))


def load_latest_run() -> Dict:
    runs = sorted(RUNS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not runs:
        return {}
    try:
        return json.loads(runs[0].read_text())
    except Exception:
        return {}


def main() -> None:
    run = load_latest_run()
    if not run:
        print(json.dumps({"error": "no runs found"}))
        return
    persona = run.get("agent_persona") or {}
    summary = {
        "objective": run.get("objective"),
        "tools": run.get("tools"),
        "persona_name": persona.get("name"),
        "key_outputs": persona.get("key_outputs"),
        "core_entities": persona.get("core_entities"),
        "qa_gates": persona.get("qa_gates"),
        "pipeline_stages": persona.get("pipeline_stages"),
        "operating_principles": persona.get("operating_principles"),
        "compliance_notes": persona.get("compliance_notes"),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()


