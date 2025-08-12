"""
Dataset pipeline: data sufficiency check, trial creation, validation, promotion to accepted.
This is a shell that writes manifests to storage/ and returns Dataset objects.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import List, Tuple, Dict, Any

from protocols.objects import AnalysisPlan, Dataset, DatasetPhase
from validators.data_validators import run_data_validations
from pipelines.scraper_learning import DomainProfileStore
from scraping.dom_extractor import extract_from_html


STORAGE_ROOT = Path(os.getenv("STORAGE_ROOT", "/home/tempuser/03_projects/storage"))
LEARNING_STORE = STORAGE_ROOT / "learning/domain_profiles.json"
RAW_DIR = STORAGE_ROOT / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def _snapshot_hash(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _download(url: str) -> Tuple[int, str]:
    import requests
    try:
        r = requests.get(url, timeout=15)
        return r.status_code, r.text
    except Exception:
        return 0, ""


def ensure_datasets(plan: AnalysisPlan) -> List[Dataset]:
    datasets: List[Dataset] = []
    STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    trial_dir = STORAGE_ROOT / "trial"
    accepted_dir = STORAGE_ROOT / "accepted"
    trial_dir.mkdir(parents=True, exist_ok=True)
    accepted_dir.mkdir(parents=True, exist_ok=True)

    # Minimal learning-aware scrape on seed sources
    store = DomainProfileStore(LEARNING_STORE)
    extracted_signals: List[Dict[str, Any]] = []
    seed_file = Path("/home/tempuser/03_projects/scraping/seed_sources.yaml")
    if seed_file.exists():
        try:
            import yaml  # type: ignore
            seeds = yaml.safe_load(seed_file.read_text()) or {}
            for seed in seeds.get("seeds", []):
                domain = seed.get("domain")
                for url in seed.get("urls", []):
                    status, html = _download(url)
                    if status == 200 and html:
                        raw_path = RAW_DIR / f"{hash(url)}.html"
                        raw_path.write_text(html)
                        ext = extract_from_html(url, html)
                        # simple success if any field found
                        success = any([ext.money_cad, ext.province, ext.date_iso])
                        store.record_result(domain, "article", "article", success)
                        if success:
                            extracted_signals.append({
                                "url": ext.url,
                                "money_cad": ext.money_cad,
                                "province": ext.province,
                                "date_iso": ext.date_iso,
                                "domain": domain,
                            })
        except Exception:
            pass

    # If we extracted any press signals, write a dedicated trial snapshot and run checks
    if extracted_signals:
        try:
            content = json.dumps({
                "name": "press_signals",
                "rows": extracted_signals,
                "count": len(extracted_signals),
            }).encode()
            snap_hash = _snapshot_hash(content)
            press_trial = (STORAGE_ROOT / "trial") / f"press_signals-{snap_hash[:8]}.json"
            press_trial.write_bytes(content)
            checks = run_data_validations(press_trial)
            phase = DatasetPhase.ACCEPTED if all(checks.values()) else DatasetPhase.TRIAL
            if phase == DatasetPhase.ACCEPTED:
                press_acc = (STORAGE_ROOT / "accepted") / press_trial.name
                if not press_acc.exists():
                    press_acc.write_bytes(content)
            datasets.append(
                Dataset(
                    name="press_signals",
                    phase=phase,
                    sources=["press", "ibc.ca", "canada.ca"],
                    snapshot_hash=snap_hash,
                    lineage=[str(press_trial)],
                    checks=checks,
                    size_bytes=len(content),
                    coverage={"rows": str(len(extracted_signals))},
                )
            )
        except Exception:
            pass

    for name in plan.required_datasets:
        # In this shell, we create a tiny placeholder trial snapshot
        content = json.dumps({"name": name, "plan_tools": [t.value for t in plan.tools]}).encode()
        snap_hash = _snapshot_hash(content)
        trial_path = trial_dir / f"{name}-{snap_hash[:8]}.json"
        trial_path.write_bytes(content)

        checks = run_data_validations(trial_path)
        phase = DatasetPhase.ACCEPTED if all(checks.values()) else DatasetPhase.TRIAL
        if phase == DatasetPhase.ACCEPTED:
            acc_path = accepted_dir / trial_path.name
            if not acc_path.exists():
                acc_path.write_bytes(content)

        datasets.append(
            Dataset(
                name=name,
                phase=phase,
                sources=["vector_db" if name == "research_corpus" else "providers"],
                snapshot_hash=snap_hash,
                lineage=[str(trial_path)],
                checks=checks,
                size_bytes=len(content),
                coverage={"rows": "placeholder"},
            )
        )

    return datasets


