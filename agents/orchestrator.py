"""
Agent orchestrator: builds plan, runs dataset pipeline trial→accept checks, then dispatches to sandbox executor.
Produces a RunManifest stub and returns a minimal status.
"""

from __future__ import annotations

import os
from typing import Dict

from protocols.objects import AnalysisPlan, Dataset, DatasetPhase, Request, RunManifest
from agents.seed_loader import derive_persona_from_seed
from providers.hf_inference import summarize_texts
from agents.planner import plan_analysis
from pipelines.dataset_pipeline import ensure_datasets
from sandbox.executor import run_in_sandbox


def orchestrate_request(request: Request) -> Dict[str, str]:
    plan: AnalysisPlan = plan_analysis(request)

    datasets = ensure_datasets(plan)

    # Attempt to derive an agent persona from the seed whitepaper if present
    seed_path = os.getenv(
        "AGENT_SEED_PATH",
        "/home/tempuser/03_projects/canadian_natural_disaster_impact_dataset_1980_present_production_whitepaper.md",
    )
    persona = None
    try:
        persona = derive_persona_from_seed(seed_path)
    except Exception:
        persona = None

    # Optional: warm-up a short GPU summarization using HF if token present
    if os.getenv("HUGGINGFACE_HUB_TOKEN"):
        try:
            # small warmup to validate pipeline availability
            _ = summarize_texts(["Dataset seed persona loaded successfully."], max_tokens=64)
        except Exception:
            pass

    manifest = RunManifest(
        tools=plan.tools,
        versions={"agents": "0.1"},
        seeds={"global": 42},
        parameters={"objective": request.objective},
        datasets=datasets,
        environment={"SANDBOX_DRIVER": plan.sandbox_policy.driver},
        walltime_seconds=plan.sandbox_policy.walltime_seconds,
        agent_seed_path=seed_path,
        agent_persona=persona,
    )

    run_id = run_in_sandbox(request, plan, manifest)
    return {"request_id": request.id, "run_id": run_id, "status": "submitted"}


