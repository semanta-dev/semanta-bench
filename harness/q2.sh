#!/usr/bin/env bash
# Q2 shared context: arms A1 and A3, both workspace conditions, three models in parallel, isolated sessions.
set -u; cd "$(dirname "$0")/.."
export OPENROUTER_API_KEY="$(grep -E '^OPENROUTER_API_KEY=' ../.env | cut -d= -f2- | tr -d "\"'")"
export SEMANTA_MCP_CONFIG="$PWD/arms/semanta-mcp.local.json"
OUT="runs/q2-20261213"; mkdir -p "$OUT"
run_slot() { slot="$1"
  for arm in a1-grep a3-semanta-routing; do
    python3 harness/run_q2.py --arm $arm --model $slot --runs 1 --out "$OUT/q2-$slot.jsonl" >> "$OUT/log-$slot.txt" 2>&1 || echo "FAILED $slot/$arm" >> "$OUT/log-$slot.txt"
  done; echo "SLOT DONE $slot" >> "$OUT/log-$slot.txt"; }
for slot in sonnet-latest glm-flash deepseek-flash; do run_slot $slot & done
wait; echo done > "$OUT/DONE"
