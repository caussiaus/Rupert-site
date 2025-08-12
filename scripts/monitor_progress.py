from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple


RUNS_DIR = Path(os.getenv("RUNS_DIR", "/home/tempuser/03_projects/storage/runs"))
TRIAL_DIR = Path(os.getenv("TRIAL_DIR", "/home/tempuser/03_projects/storage/trial"))
ACCEPTED_DIR = Path(os.getenv("ACCEPTED_DIR", "/home/tempuser/03_projects/storage/accepted"))


def _latest_file(glob_pattern: str) -> Optional[Path]:
    files = sorted(RUNS_DIR.glob(glob_pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def _load_json(path: Path) -> Dict:
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def load_latest_run() -> Tuple[Optional[str], Dict, Dict]:
    """Return latest run JSON and its matching trace, if present.

    Previously this selected the latest run.json and the latest trace.json independently,
    which could mismatch. We now select the trace with the same stem as the run file.
    """
    run_json = _latest_file("*.json")
    run_id = None
    run_data: Dict = {}
    trace_data: Dict = {}
    if run_json:
        run_id = run_json.stem
        run_data = _load_json(run_json)
        trace_file = RUNS_DIR / f"{run_id}.trace.json"
        if trace_file.exists():
            trace_data = _load_json(trace_file)
    return run_id, run_data, trace_data


def _dataset_summaries(root: Path) -> List[Dict]:
    if not root.exists():
        return []
    out: List[Dict] = []
    for f in sorted(root.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            doc = json.loads(f.read_text())
        except Exception:
            doc = {}
        out.append({
            "file": f.name,
            "name": doc.get("name"),
            "size_bytes": f.stat().st_size,
            "age_seconds": int(max(0.0, (Path().stat().st_mtime - f.stat().st_mtime))) if hasattr(Path(), 'stat') else 0,
        })
    return out


def _read_telemetry_tail(n: int = 10) -> List[str]:
    tel = RUNS_DIR / "telemetry.jsonl"
    if not tel.exists():
        return []
    try:
        lines = tel.read_text().splitlines()
        return lines[-n:]
    except Exception:
        return []


def main() -> None:
    run_id, run_data, trace_data = load_latest_run()
    print("== Latest run ==")
    print(json.dumps({
        "run_id": run_id,
        "objective": run_data.get("objective"),
        "tools": run_data.get("tools"),
        "agent_seed_path": run_data.get("agent_seed_path"),
        "persona_name": (run_data.get("agent_persona") or {}).get("name"),
        "progress_pct": trace_data.get("progress"),
        "steps": trace_data.get("steps"),
        "sys": trace_data.get("sys"),
    }, indent=2))

    trial = _dataset_summaries(TRIAL_DIR)
    acc = _dataset_summaries(ACCEPTED_DIR)
    print("\n== Datasets ==")
    print(json.dumps({
        "trial_count": len(trial),
        "accepted_count": len(acc),
        "trial": trial[:10],
        "accepted": acc[:10],
    }, indent=2))

    tel = _read_telemetry_tail(10)
    if tel:
        print("\n== Telemetry (tail) ==")
        for line in tel:
            print(line)


if __name__ == "__main__":
    main()


