.PHONY: test verify report status hooks sanitize secrets
test:
	python3 -m unittest discover -s tests -v
verify: test
	python3 harness/report_all.py | diff -q - results/REPORT.md && echo "report matches the committed runs"
report:
	python3 harness/report_all.py > results/REPORT.md
status:
	python3 harness/update_status.py
hooks:
	git config core.hooksPath .githooks
sanitize:
	python3 scripts/sanitize-runs.py
secrets:
	python3 scripts/sanitize-runs.py --check
	gitleaks git . --staged --redact --no-banner --config .gitleaks.toml
	gitleaks dir . --redact --no-banner --config .gitleaks.toml
	gitleaks git . --redact --no-banner --config .gitleaks.toml
