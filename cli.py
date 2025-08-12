from __future__ import annotations
import json, os
from protocols.objects import Request
from agents.orchestrator import orchestrate_request

def main():
    _ = os.getenv('AGENT_SEED_PATH', '/home/tempuser/03_projects/canadian_natural_disaster_impact_dataset_1980_present_production_whitepaper.md')
    req = Request(id=os.getenv('RUN_ID','seed-demo-1'), user_profile={}, objective=os.getenv('OBJECTIVE','research'), entities=[], timeframe={})
    out = orchestrate_request(req)
    print(json.dumps(out, indent=2))

if __name__ == '__main__':
    main()
