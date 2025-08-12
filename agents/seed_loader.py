"""
Seed loader that derives an agent persona/config from a markdown whitepaper.

It extracts purpose, scope, core entities, outputs, operating constraints and
pipeline overview to form a compact persona/config object usable by orchestrators.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
import re


@dataclass
class AgentPersona:
    name: str
    purpose: str
    scope: str
    key_outputs: List[str]
    core_entities: List[str]
    qa_gates: List[str]
    operating_principles: List[str]
    pipeline_stages: List[str]
    compliance_notes: List[str]


SECTION_PATTERNS = {
    "purpose": re.compile(r"^##\s*1\.\s*Purpose\s*&\s*Scope[\s\S]*?(?=^---$|^##\s)", re.M),
    "use_cases": re.compile(r"^##\s*2\.\s*Representative use cases[\s\S]*?(?=^---$|^##\s)", re.M),
    "conceptual": re.compile(r"^##\s*3\.\s*Conceptual model[\s\S]*?(?=^---$|^##\s)", re.M),
    "data_dictionary": re.compile(r"^##\s*4\.\s*Data dictionary[\s\S]*?(?=^---$|^##\s)", re.M),
    "sources": re.compile(r"^##\s*5\.\s*Source registry[\s\S]*?(?=^---$|^##\s)", re.M),
    "architecture": re.compile(r"^##\s*6\.\s*Production architecture[\s\S]*?(?=^---$|^##\s)", re.M),
    "methods": re.compile(r"^##\s*7\.\s*Scraping\s*&\s*extraction methods[\s\S]*?(?=^---$|^##\s)", re.M),
    "normalization": re.compile(r"^##\s*8\.\s*Normalization, enrichment[\s\S]*?(?=^---$|^##\s)", re.M),
    "qa": re.compile(r"^##\s*9\.\s*Quality assurance[\s\S]*?(?=^---$|^##\s)", re.M),
    "governance": re.compile(r"^##\s*10\.\s*Versioning, provenance[\s\S]*?(?=^---$|^##\s)", re.M),
    "delivery": re.compile(r"^##\s*12\.\s*Delivery formats[\s\S]*?(?=^---$|^##\s)", re.M),
    "operations": re.compile(r"^##\s*13\.\s*Operating the pipeline[\s\S]*?(?=^---$|^##\s)", re.M),
    "summary": re.compile(r"^##\s*17\.\s*Summary[\s\S]*$", re.M),
}


def _extract_list_items(section_text: str) -> List[str]:
    items: List[str] = []
    for line in section_text.splitlines():
        line = line.strip()
        if line.startswith("- "):
            items.append(line[2:].strip())
    return items


def derive_persona_from_seed(path: str) -> Dict:
    """Parse the markdown seed and map to a compact persona dict.

    The function is resilient: if sections are missing, returns what is available.
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception as e:
        raise RuntimeError(f"Failed to read seed file: {e}")

    # Purpose & scope
    purpose_section = SECTION_PATTERNS["purpose"].search(text)
    purpose_summary = ""  # fallback
    scope_summary = ""
    if purpose_section:
        block = purpose_section.group(0)
        # Extract lines after Goal., Coverage., Granularity., Key outputs
        goal_match = re.search(r"\*\*Goal\.\*\*\s*(.*)", block)
        coverage_match = re.search(r"\*\*Coverage\.\*\*\s*(.*)", block)
        purpose_summary = goal_match.group(1).strip() if goal_match else ""
        scope_summary = coverage_match.group(1).strip() if coverage_match else ""

    # Key outputs
    key_outputs: List[str] = []
    if purpose_section:
        outputs_block = re.search(r"\*\*Key outputs\.\*\*[\s\S]*?(?=^---$|^##\s)", purpose_section.group(0), re.M)
        if outputs_block:
            key_outputs = _extract_list_items(outputs_block.group(0))

    # Core entities from conceptual model
    core_entities: List[str] = []
    conceptual_section = SECTION_PATTERNS["conceptual"].search(text)
    if conceptual_section:
        for ent in ["Event", "Impact", "Loss", "DfaaPayment", "Source", "MediaSignal", "GeoFeature"]:
            if ent in conceptual_section.group(0):
                core_entities.append(ent)

    # QA gates
    qa_gates: List[str] = []
    qa_section = SECTION_PATTERNS["qa"].search(text)
    if qa_section:
        qa_gates = _extract_list_items(qa_section.group(0))

    # Operating principles from compliance + politeness in manifests
    operating_principles: List[str] = []
    compliance_section = SECTION_PATTERNS["governance"].search(text)
    methods_section = SECTION_PATTERNS["methods"].search(text)
    if methods_section:
        # simple signals
        for key in ["Headless Chromium", "residential proxies", "respect robots", "exponential backoff"]:
            if key.lower() in methods_section.group(0).lower():
                operating_principles.append(key)
    if compliance_section:
        operating_principles.append("provenance-required")

    # Compliance notes
    compliance_notes: List[str] = []
    ethics_block = re.search(r"##\s*11\.\s*Compliance\s*&\s*ethics[\s\S]*?(?=^---$|^##\s)", text, re.M)
    if ethics_block:
        compliance_notes = _extract_list_items(ethics_block.group(0))

    # Pipeline stages (architecture ascii)
    pipeline_stages: List[str] = []
    arch = SECTION_PATTERNS["architecture"].search(text)
    if arch:
        stage_order = [
            "Discovery & Seeding",
            "Fetch/Render",
            "Extractors",
            "Mapper/Normalizer",
            "Calculators & Enrichment",
            "QA & Validation gates",
            "Publisher",
            "Analysis Agent Feedback",
        ]
        for s in stage_order:
            if s in arch.group(0):
                pipeline_stages.append(s)

    persona = AgentPersona(
        name="CanadianDisasterDatasetAgent",
        purpose=purpose_summary or "Produce auditable dataset of Canadian natural-disaster impacts",
        scope=scope_summary or "Canada, 1980→present; natural hazards",
        key_outputs=key_outputs,
        core_entities=core_entities,
        qa_gates=qa_gates,
        operating_principles=operating_principles,
        pipeline_stages=pipeline_stages,
        compliance_notes=compliance_notes,
    )
    return asdict(persona)


