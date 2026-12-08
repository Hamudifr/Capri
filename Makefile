# Capri developer entry points. Run from the repository root.
# Toolchain: .toolchain/py315 (CPython 3.15 + bundled SQLite); C targets use cc.

PY := .toolchain/py315/bin/python3
export CPATH := .toolchain/sqlite2/include
export LIBRARY_PATH := .toolchain/sqlite2/lib
export LD_LIBRARY_PATH := .toolchain/sqlite2/lib:.toolchain/prefix/lib

.PHONY: help compile lint coverage test doctor parity profile check

help: ## Show this help
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

compile: ## Byte-compile source, tests, benchmarks, scripts
	$(PY) -m compileall -q capri_core capri_runtime tests benchmarks scripts

lint: ## Static analysis: pyflakes over production code (tests intentionally hold references)
	$(PY) -m pyflakes capri_core capri_runtime scripts benchmarks || python3 -m pyflakes capri_core capri_runtime scripts benchmarks

coverage: ## Audit module coverage; fail if any module is unreferenced by tests (LL-08/LL-09)
	$(PY) -m capri_runtime.coverage_audit_cli || python3 -m capri_runtime.coverage_audit_cli

test: ## Full unit suite (~1000 tests, ~15-20s)
	$(PY) -m unittest discover -s tests

doctor: ## Read-only repository health checks (7/7) + operational health (8/8)
	$(PY) -m capri_core doctor

parity: ## C session-store parity contract (exactly-4-lines stdout)
	$(PY) -m unittest tests.test_sqlite_session_parity

profile: ## cProfile the suite; print top cumulative frames
	$(PY) -m cProfile -s cumtime -o /tmp/capri-suite.prof -m unittest discover -s tests
	$(PY) -c "import pstats; pstats.Stats('/tmp/capri-suite.prof').sort_stats('cumulative').print_stats(25)"

check: compile lint test doctor ## Compile + lint + tests + doctor (pre-push gate)
	@echo "check: OK"

# ---------------------------------------------------------------------------
# Always-on skills mechanism (S566): routing + evolution + audit
# ---------------------------------------------------------------------------

.PHONY: skills-index skills-bootstrap skills-route skills-audit skills-audit-history skills-audit-suggest skills-suggest skills-dedup skills-evolve skills-plan skills-apply

skills-index: ## Build the skill routing index
	$(PY) skill_dispatcher.py index || python3 skill_dispatcher.py index

skills-bootstrap: ## Session-start always-on skill summary
	$(PY) skill_dispatcher.py bootstrap || python3 skill_dispatcher.py bootstrap

skills-route: ## Route a task: make skills-route "task text"
	$(PY) skill_dispatcher.py route "$(TASK)" || python3 skill_dispatcher.py route "$(TASK)"

skills-audit: ## Routing quality audit (probe mode)
	$(PY) skill_dispatcher.py audit || python3 skill_dispatcher.py audit

skills-audit-history: ## Routing audit replaying real ledger tasks (history mode)
	$(PY) skill_dispatcher.py audit --history || python3 skill_dispatcher.py audit --history

skills-audit-suggest: ## Routing audit with advisory evolution actions
	$(PY) skill_dispatcher.py audit --suggest || python3 skill_dispatcher.py audit --suggest

skills-suggest: ## Ledger-driven evolution suggestions (capture/retire)
	$(PY) skill_dispatcher.py suggest || python3 skill_dispatcher.py suggest

skills-dedup: ## Read-only redundancy detection (merge candidates)
	$(PY) skill_dispatcher.py dedup || python3 skill_dispatcher.py dedup

skills-evolve: ## Evolution report: skill system health
	$(PY) skill_dispatcher.py evolve || python3 skill_dispatcher.py evolve

skills-plan: ## Read-only evolution plan (reviewable capture/retire/refine proposals)
	$(PY) skill_dispatcher.py plan || python3 skill_dispatcher.py plan

skills-apply: ## Execute the evolution plan (opt-in: make skills-apply CATEGORIES="refine")
	$(PY) skill_dispatcher.py apply $(addprefix --,$(CATEGORIES)) || python3 skill_dispatcher.py apply $(addprefix --,$(CATEGORIES))
