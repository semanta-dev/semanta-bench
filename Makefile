.PHONY: test verify report
test:
	python3 -m unittest discover -s tests -v
verify: test
	python3 harness/report.py runs/pilot-20261213 | diff -q - results/pilot-20261213/REPORT.md && echo "report matches the committed runs"
report:
	python3 harness/report.py runs/pilot-20261213 > results/pilot-20261213/REPORT.md
