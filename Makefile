.PHONY: test verify report status
test:
	python3 -m unittest discover -s tests -v
verify: test
	python3 harness/report_all.py | diff -q - results/REPORT.md && echo "report matches the committed runs"
report:
	python3 harness/report_all.py > results/REPORT.md
status:
	python3 harness/update_status.py
