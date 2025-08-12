from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path


RUNS_DIR = Path(os.getenv("RUNS_DIR", "/home/tempuser/03_projects/storage/runs"))


def main() -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    tel_path = RUNS_DIR / "telemetry.jsonl"
    # Minimal heartbeat emitter; in production, wire to real stages
    events = [
        "seed_loaded", "discovery_started", "fetch_completed", "extract_completed",
        "normalize_completed", "qa_gates_passed", "publish_completed"
    ]
    for ev in events:
        rec = {
            "ts": int(time.time()),
            "event": ev,
            "latency_ms": random.randint(50, 1500),
        }
        with tel_path.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        time.sleep(0.1)


if __name__ == "__main__":
    main()


