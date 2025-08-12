.PHONY: setup-gpu gpu-check run dry

setup-gpu:
	python3 -m venv .venv || true
	. .venv/bin/activate; pip3 install -r requirements-gpu.txt

gpu-check:
	python3 scripts/gpu_check.py

run:
	python3 cli.py

dry:
	scripts/dry_run.sh

.PHONY: monitor
monitor:
	python3 scripts/monitor_progress.py

.PHONY: telemetry
telemetry:
	python3 scripts/emit_telemetry.py

.PHONY: query
query:
	python3 scripts/query_datasets.py --since-minutes 120

.PHONY: report
report:
	python3 scripts/agent_report.py

.PHONY: bootpack
bootpack:
	@echo 'Boot pack configs present:'
	@ls -1 config/hazards.yaml config/queries.yaml config/extractors.json config/learning.yaml config/costs.yaml config/qa.yaml scraping/seed_sources.yaml | sed 's/^/ - /'
