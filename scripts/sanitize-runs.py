#!/usr/bin/env python3
"""Redact credentials from runs/ in place. Usage: sanitize-runs.py [--check] [paths...]
Exit 1 if --check finds anything. Values are never printed."""
import re, sys, pathlib

PATTERNS = [
    (re.compile(r"sk_(?:live|test)_[A-Za-z0-9_]{20,}"), "REDACTED_SEMANTA_KEY"),
    (re.compile(r"(?<![A-Za-z0-9])sk-(?:or-v1-|ant-)?[A-Za-z0-9_-]{24,}"), "REDACTED_API_KEY"),
    (re.compile(r"(?:ghp|gho|ghs)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"), "REDACTED_GITHUB_TOKEN"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "REDACTED_AWS_KEY"),
    (re.compile(r"(?i)(Bearer )(?!REDACTED_)[^\s\x22'\\]{20,}"), r"\1REDACTED_TOKEN"),
    (re.compile(r"((?:[A-Z][A-Z0-9_]*)(?:API_KEY|TOKEN|SECRET|PASSWORD)=)(?!REDACTED_|\$)[^\s\"'\\]{8,}"), r"\1REDACTED_SECRET"),
]

def clean(text):
    n = 0
    for rx, rep in PATTERNS:
        text, k = rx.subn(rep, text)
        n += k
    return text, n

def main(argv):
    check = "--check" in argv
    roots = [pathlib.Path(a) for a in argv if not a.startswith("--")] or [pathlib.Path(__file__).resolve().parent.parent / "runs"]
    files = [f for r in roots for f in ([r] if r.is_file() else r.rglob("*")) if f.is_file()]
    bad = 0
    unreadable = 0
    for f in files:
        try:
            src = f.read_text(encoding="utf-8", errors="surrogateescape")
        except OSError as e:
            print(f"UNREADABLE {f}: {e.strerror}", file=sys.stderr)
            unreadable += 1
            continue
        out, n = clean(src)
        if n:
            bad += n
            print(f"{'FOUND' if check else 'redacted'} {n} in {f}")
            if not check:
                f.write_text(out, encoding="utf-8", errors="surrogateescape")
    return 1 if unreadable or (check and bad) else 0

sys.exit(main(sys.argv[1:]))
