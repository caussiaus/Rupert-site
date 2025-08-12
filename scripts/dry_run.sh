set -euo pipefail
export AGENT_SEED_PATH=/home/tempuser/03_projects/canadian_natural_disaster_impact_dataset_1980_present_production_whitepaper.md
python3 cli.py | cat
echo
echo 'Latest run record:'
ls -t storage/runs/*.json 2>/dev/null | head -n1 | xargs -r -I{} sh -c 'echo {}; cat {}' | cat
echo
echo 'Latest trace:'
ls -t storage/runs/*.trace.json 2>/dev/null | head -n1 | xargs -r -I{} sh -c 'echo {}; cat {}' | cat
