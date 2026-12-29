override FORCE := $(value FORCE)
override CLAIMS := $(value CLAIMS)
override RUNNING := $(value RUNNING)
override ONLY := $(value ONLY)
override PROJECT := $(value PROJECT)
override BASE := $(if $(filter undefined,$(origin BASE)),HEAD,$(value BASE))

export FORCE CLAIMS RUNNING ONLY PROJECT BASE

.DEFAULT_GOAL := help
.NOTPARALLEL:
.PHONY: help check deps lint test change evidence engines refute hooks guard

help:
	@echo "make check     every check side by side, each outcome recorded in .verify/result.json (what CI runs)"
	@echo "make check ONLY=\"lint change\"   those checks alone, reported as PARTIAL"
	@echo "make deps      fail unless each pinned package is installed at its pinned version"
	@echo "make lint      ruff over the tools, with the rules in coding-tools/ruff.toml"
	@echo "make test      test the tools"
	@echo "make refute CLAIMS=claims.json RUNNING=claude   put each claim to the engines that did not make it"
	@echo "make engines   ask each checker engine for one object; reports what is unreachable"
	@echo "make change    sweep what this branch adds: notes, hedges, debug calls, skipped tests, credentials, comments"
	@echo "make evidence BASE=main   sweep what was written since BASE, taking evidence from the last make check of this tree"
	@echo "make hooks     install the pre-commit hook (FORCE=1 over a shared or foreign one)"
	@echo "make guard PROJECT=/path   hold that checkout's Claude Code sessions to the guard and the sweep"

check:
	@python3 coding-tools/check.py $$ONLY

deps:
	@python3 coding-tools/pins.py

lint:
	@python3 -m ruff --version >/dev/null 2>&1 || { echo "lint: ruff is not installed; run python3 -m pip install -r coding-tools/requirements.txt"; exit 1; }
	@python3 -m ruff check --no-cache --quiet coding-tools

test:
	@python3 -m unittest discover -s coding-tools -p 'test_*.py'

change:
	@python3 coding-tools/check.py change

evidence:
	@python3 coding-tools/sweep.py --base="$$BASE" --record

engines:
	@python3 coding-tools/engine.py --selftest

refute:
	@test -n "$$CLAIMS" && test -n "$$RUNNING" || { \
		echo "usage: make refute CLAIMS=claims.json RUNNING=claude|codex|agy"; exit 2; }
	@python3 coding-tools/refute.py --running "$$RUNNING" "$$CLAIMS"

hooks:
	@hooks=$$(git rev-parse --path-format=absolute --git-path hooks) && \
	common=$$(git rev-parse --path-format=absolute --git-common-dir) && \
	top=$$(git rev-parse --show-toplevel) || exit 1; \
	case "$$hooks/" in "$$common"/*|"$$top"/*) ;; *) \
		if [ "$$FORCE" != 1 ]; then echo "refusing: $$hooks is outside this repository (a shared core.hooksPath); FORCE=1 installs there anyway"; exit 1; fi;; esac; \
	if [ "$$hooks/pre-commit" -ef coding-tools/githooks/pre-commit ]; then \
		chmod +x "$$hooks/pre-commit" || exit 1; \
		echo "pre-commit active: the installed hook is this repo's source"; exit 0; fi; \
	if { [ -e "$$hooks/pre-commit" ] || [ -L "$$hooks/pre-commit" ]; } && \
			! cmp -s coding-tools/githooks/pre-commit "$$hooks/pre-commit" 2>/dev/null && \
			! { [ -f "$$hooks/pre-commit" ] && [ ! -L "$$hooks/pre-commit" ] && \
				blob=$$(git hash-object "$$hooks/pre-commit" 2>/dev/null) && [ -n "$$blob" ] && \
				git log --all --root --format= --raw --no-abbrev -- coding-tools/githooks/pre-commit | \
				awk 'NF > 3 { print $$4 }' | grep -qxF "$$blob"; } && [ "$$FORCE" != 1 ]; then \
		echo "refusing: $$hooks/pre-commit exists and is not a version of this repo's hook in this clone's history; FORCE=1 replaces it"; exit 1; fi; \
	mkdir -p "$$hooks" && rm -f "$$hooks/pre-commit" && cp coding-tools/githooks/pre-commit "$$hooks/pre-commit" && \
	chmod +x "$$hooks/pre-commit" && echo "pre-commit installed in $$hooks"

guard:
	@test -n "$$PROJECT" || { echo "usage: make guard PROJECT=/path/to/checkout"; exit 2; }
	@python3 coding-tools/session.py install "$$PROJECT"
