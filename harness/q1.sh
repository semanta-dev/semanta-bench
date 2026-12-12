#!/usr/bin/env bash
# Q1 code search. A1 always runs. A2 and A3 run only when the server preflight passes (semantic search answering).
set -u; cd "$(dirname "$0")/.."
export OPENROUTER_API_KEY="$(grep -E '^OPENROUTER_API_KEY=' ../.env | cut -d= -f2- | tr -d "\"'")"
export SEMANTA_MCP_CONFIG="$PWD/arms/semanta-mcp.local.json"
OUT="runs/q1-20261213"; mkdir -p "$OUT"
run_slot() { slot="$1"
  for arm in a1-grep a2-semanta a3-semanta-routing; do
    python3 harness/run.py --arm $arm --family q1 --model $slot --runs 2 --max-turns 20 --timeout 240 --out "$OUT/q1-$slot.jsonl" >> "$OUT/log-$slot.txt" 2>&1 || echo "SKIPPED OR FAILED $slot/$arm" >> "$OUT/log-$slot.txt"
  done; echo "SLOT DONE $slot" >> "$OUT/log-$slot.txt"; }
for slot in sonnet-latest glm-flash deepseek-flash; do run_slot $slot & done
wait; echo done > "$OUT/DONE"
