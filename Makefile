# LMC CalibrAI (lmc-calibrai). Requires: Docker running, git, uv (https://docs.astral.sh/uv/).
CONFIG ?= configs/click.yaml
UV ?= uv

.PHONY: setup init generate replay validate report demo demo-live attack test

setup:            ## install Python deps (incl. Harbor 0.25.x) into .venv
	$(UV) sync --extra dev
	$(UV) run harbor --version

init:             ## interactive wizard: writes $(CONFIG)
	$(UV) run factory init --output $(CONFIG)

generate:         ## full factory run (needs model keys, see README)
	$(UV) run factory run --config $(CONFIG)

replay:           ## rebuild every task from the committed model cache (no keys, no model calls)
	$(UV) run factory run --config $(CONFIG) --replay --name click-replay --tasks-dir .work/replay-tasks --no-validate && diff -r tasks .work/replay-tasks && echo "REPLAY IDENTICAL"

validate:         ## judges' exact nop/oracle commands on every task in tasks/ (asserts 0.0 / 1.0)
	./scripts/validate_all.sh tasks

report:           ## evidence/report.md + evidence/report.html
	$(UV) run factory report --config $(CONFIG)

demo:             ## short live demo: readiness table, then nop/oracle on one task
	$(UV) run factory readiness --config $(CONFIG)
	./scripts/validate_all.sh tasks/$$(ls tasks | head -1)

demo-live:        ## safe live demo: replay one task from cache, nop/oracle, attacks (video is the fallback)
	./scripts/demo_live.sh

attack:           ## grade every patch in attacks/ against its task (reward hack, wrong fixes)
	@for p in attacks/pass-root-*.patch; do echo "-- $$p"; ./scripts/attack.sh tasks/click-pass-root-context-decorator-cf19179 $$p; done
	@for p in attacks/choice-prefix-*.patch; do echo "-- $$p"; ./scripts/attack.sh tasks/click-choice-prefix-matching-cf19179 $$p; done
	@for p in attacks/group-case-*.patch; do echo "-- $$p"; ./scripts/attack.sh tasks/click-group-case-insensitive-cf19179 $$p; done

test:             ## factory unit tests
	$(UV) run pytest -q tests
