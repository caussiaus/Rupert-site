from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List


STORAGE_ROOT = Path(os.getenv("STORAGE_ROOT", "/home/tempuser/03_projects/storage"))
TRIAL_DIR = STORAGE_ROOT / "trial"
ACCEPTED_DIR = STORAGE_ROOT / "accepted"


def list_snapshots(root: Path) -> List[Dict]:
    out: List[Dict] = []
    if not root.exists():
        return out
    for f in root.glob("*.json"):
        try:
            doc = json.loads(f.read_text())
        except Exception:
            doc = {}
        out.append(
            {
                "file": f.name,
                "path": str(f),
                "name": doc.get("name"),
                "size_bytes": f.stat().st_size,
                "mtime": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
            }
        )
    out.sort(key=lambda d: d["mtime"], reverse=True)
    return out


def filter_since(items: List[Dict], since_minutes: int) -> List[Dict]:
    if since_minutes <= 0:
        return items
    cutoff = datetime.now() - timedelta(minutes=since_minutes)
    return [i for i in items if datetime.fromisoformat(i["mtime"]) >= cutoff]


def main() -> None:
    ap = argparse.ArgumentParser(description="Query dataset snapshots from storage")
    ap.add_argument("--since-minutes", type=int, default=0, help="Only show items modified within N minutes")
    ap.add_argument("--accepted-only", action="store_true", help="Only show accepted snapshots")
    args = ap.parse_args()

    trial = list_snapshots(TRIAL_DIR)
    acc = list_snapshots(ACCEPTED_DIR)

    if args.since_minutes:
        trial = filter_since(trial, args.since_minutes)
        acc = filter_since(acc, args.since_minutes)

    result = {
        "since_minutes": args.since_minutes,
        "trial_count": len(trial) if not args.accepted_only else 0,
        "accepted_count": len(acc),
        "trial": trial if not args.accepted_only else [],
        "accepted": acc,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()


