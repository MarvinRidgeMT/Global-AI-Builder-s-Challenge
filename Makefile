# Release helpers (session 7). The app itself is run as the README says.
.PHONY: smoke env-audit

# make smoke URL=https://billback-ten.vercel.app   [OUT=eval/results/smoke_live.json] [ARGS=--skip-rate-limit]
smoke:
	@test -n "$(URL)" || (echo "usage: make smoke URL=https://<deployment>" && exit 2)
	python scripts/smoke_live.py $(URL) $(if $(OUT),--out $(OUT),) $(ARGS)

env-audit:
	python scripts/env_audit.py
