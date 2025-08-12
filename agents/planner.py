"""
Agent planner that maps a high-level Request into an AnalysisPlan.

Dependency-light: only uses standard library and protocols.
"""

from __future__ import annotations

import os
from typing import List

from protocols.objects import (
    AnalysisPlan,
    AnalysisTool,
    Request,
    SandboxPolicy,
)


DEFAULT_TOOLS_FOR_OBJECTIVE = {
    "valuation": [AnalysisTool.DCF, AnalysisTool.NLP_READ],
    "portfolio_optimization": [AnalysisTool.FACTOR, AnalysisTool.RISK, AnalysisTool.OPTIMIZER],
    "research": [AnalysisTool.SCRAPER, AnalysisTool.NLP_READ],
}


def _read_sandbox_policy_from_env() -> SandboxPolicy:
    driver = os.getenv("SANDBOX_DRIVER", "docker")
    cpu_limit = float(os.getenv("SANDBOX_CPU_LIMIT", "1.0"))
    memory_limit_mb = int(os.getenv("SANDBOX_MEM_LIMIT_MB", "2048"))
    walltime_seconds = int(os.getenv("SANDBOX_WALLTIME_S", "900"))
    egress_allowlist_env = os.getenv("EGRESS_ALLOWLIST", "")
    egress_allowlist = [e.strip() for e in egress_allowlist_env.split(",") if e.strip()]
    return SandboxPolicy(
        driver=driver,
        cpu_limit=cpu_limit,
        memory_limit_mb=memory_limit_mb,
        walltime_seconds=walltime_seconds,
        egress_allowlist=egress_allowlist,
    )


def plan_analysis(request: Request) -> AnalysisPlan:
    objective_key = request.objective.lower().replace(" ", "_")
    tools: List[AnalysisTool] = DEFAULT_TOOLS_FOR_OBJECTIVE.get(objective_key, [AnalysisTool.NLP_READ])

    # Minimal rule-based augmentation from constraints/entities
    if any("risk" in c.lower() for c in request.constraints):
        if AnalysisTool.RISK not in tools:
            tools.append(AnalysisTool.RISK)
    if any("edgar" in c.lower() for c in request.constraints) or any(
        "10-k" in e.lower() or "10q" in e.lower() for e in request.entities
    ):
        if AnalysisTool.NLP_READ not in tools:
            tools.append(AnalysisTool.NLP_READ)

    sandbox_policy = _read_sandbox_policy_from_env()
    required_datasets = ["market_data", "fundamentals"] if AnalysisTool.DCF in tools or AnalysisTool.FACTOR in tools else ["research_corpus"]
    validation_gates = [
        "data_schema",
        "data_freshness",
        "cross_source_agreement",
        "model_sanity",
        "claim_corroboration",
    ]

    return AnalysisPlan(
        tools=tools,
        required_datasets=required_datasets,
        sandbox_policy=sandbox_policy,
        validation_gates=validation_gates,
        budget_seconds=int(os.getenv("BUDGET_SECONDS", "900")),
        budget_cost=None,
    )


