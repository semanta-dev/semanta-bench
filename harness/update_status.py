#!/usr/bin/env python3
"""Copy the Headline bullets of results/REPORT.md into the FINDINGS block of STATUS.md, so no number in STATUS.md is typed by hand."""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
START, END = "<!-- FINDINGS:START -->", "<!-- FINDINGS:END -->"

def headline(report_text):
    m = re.search(r"## Headline\n\n(.*?)\n\n## ", report_text, re.S)
    if not m: sys.exit("no Headline section in the report")
    return m.group(1).strip()

def render(status_text, report_text):
    a, b = status_text.index(START), status_text.index(END)
    return status_text[:a] + START + "\n" + headline(report_text) + "\n" + status_text[b:]

if __name__ == "__main__":
    st = ROOT / "STATUS.md"
    st.write_text(render(st.read_text(), (ROOT / "results" / "REPORT.md").read_text()))
