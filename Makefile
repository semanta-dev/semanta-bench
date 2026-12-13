.PHONY: test verify report
test:
	python3 -m unittest discover -s tests -v
verify: test
	python3 harness/report_all.py | diff -q - results/REPORT.md && echo "report matches the committed runs"
report:
	python3 harness/report_all.py > results/REPORT.md
