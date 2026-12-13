#!/usr/bin/env bash
# Choose the tool-calling configuration on DEV tasks only (tasks/q5/dev-tasks.json, which are never reported as results).
set -u; cd "$(dirname "$0")/.."
export OPENROUTER_API_KEY="$(grep -E '^OPENROUTER_API_KEY=' ../.env | cut -d= -f2- | tr -d "\"'")"
OUT="runs/dev-probe-20261213"; mkdir -p "$OUT"
run_slot() { slot="$1"
  for arm in dev-routing dev-skills dev-eager dev-skills-eager; do
    python3 harness/run.py --arm $arm --family q5 --tasks-file dev-tasks.json --model $slot --runs 2 --max-turns 24 --timeout 300 --out "$OUT/q5-$slot.jsonl" >> "$OUT/log-$slot.txt" 2>&1 || echo "FAILED $slot/$arm" >> "$OUT/log-$slot.txt"
  done; echo "SLOT DONE $slot" >> "$OUT/log-$slot.txt"; }
for slot in sonnet-latest glm-flash; do run_slot $slot & done
wait; echo done > "$OUT/DONE"
