"""
Core protocol objects for the Rupert agent-making architecture.

These dataclasses capture the control/data/execution plane contracts:
- Request → AnalysisPlan → Dataset → RunManifest
They are dependency-light to avoid environment issues.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence


class AnalysisTool(str, Enum):
    DCF = "dcf"
    FACTOR = "factor"
    RISK = "risk"
    EVENT_STUDY = "event_study"
    OPTIMIZER = "optimizer"
    NLP_READ = "nlp_read"
    SCRAPER = "scraper"


@dataclass
class SandboxPolicy:
    driver: str = "docker"  # docker|k8s|firecracker
    cpu_limit: float = 1.0
    memory_limit_mb: int = 2048
    walltime_seconds: int = 900
    egress_allowlist: List[str] = field(default_factory=list)


@dataclass
class Request:
    id: str
    user_profile: Dict[str, str]
    objective: str
    entities: List[str]
    timeframe: Dict[str, str]
    constraints: List[str] = field(default_factory=list)
    compliance_flags: List[str] = field(default_factory=list)


@dataclass
class AnalysisPlan:
    tools: List[AnalysisTool]
    required_datasets: List[str]
    sandbox_policy: SandboxPolicy
    validation_gates: List[str]
    budget_seconds: int = 900
    budget_cost: Optional[float] = None


class DatasetPhase(str, Enum):
    TRIAL = "trial"
    ACCEPTED = "accepted"


@dataclass
class Dataset:
    name: str
    phase: DatasetPhase
    sources: List[str]
    snapshot_hash: Optional[str]
    lineage: List[str] = field(default_factory=list)
    checks: Dict[str, bool] = field(default_factory=dict)
    size_bytes: Optional[int] = None
    coverage: Optional[Dict[str, str]] = None


@dataclass
class RunManifest:
    tools: List[AnalysisTool]
    versions: Dict[str, str]
    seeds: Dict[str, int]
    parameters: Dict[str, object]
    datasets: List[Dataset]
    environment: Dict[str, str]
    walltime_seconds: int
    # Agent seed integration (optional)
    agent_seed_path: Optional[str] = None
    agent_persona: Optional[Dict[str, Any]] = None


# Minimal state-space lattice interface to preserve the backbone semantics
@dataclass
class StateSpaceNode:
    state_id: str
    attributes: Dict[str, float]


@dataclass
class StateTransition:
    from_state: str
    to_state: str
    probability: float


@dataclass
class StateSpaceLattice:
    nodes: Dict[str, StateSpaceNode] = field(default_factory=dict)
    transitions: List[StateTransition] = field(default_factory=list)

    def record_layer_effect(self, layer: str, delta_attributes: Dict[str, float]) -> None:
        """
        Map an abstraction layer effect onto the lattice by adjusting node attributes.
        This ties added analysis layers back to the discrete state representation.
        """
        for node in self.nodes.values():
            for k, v in delta_attributes.items():
                node.attributes[k] = node.attributes.get(k, 0.0) + float(v)


