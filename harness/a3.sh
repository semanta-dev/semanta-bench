#!/usr/bin/env bash
# A3 (Semanta plus routing block) on q3, all three models in parallel, tool calls recorded.
set -u; cd "$(dirname "$0")/.."
export OPENROUTER_API_KEY="$(grep -E '^OPENROUTER_API_KEY=' ../.env | cut -d= -f2- | tr -d "\"'")"
export SEMANTA_MCP_CONFIG="$PWD/arms/semanta-mcp.local.json"
RUNS="${RUNS:-5}"; OUT="runs/a3-$(date -u +%Y%m%d)"; mkdir -p "$OUT"
for slot in sonnet-latest glm-flash deepseek-flash; do
  ( python3 harness/run.py --arm a3-semanta-routing --family q3 --model $slot --runs "$RUNS" --max-turns 24 --timeout 300 --out "$OUT/q3-$slot.jsonl" > "$OUT/log-$slot.txt" 2>&1
    echo "SLOT DONE $slot" >> "$OUT/log-$slot.txt" ) &
done
wait; echo done > "$OUT/DONE"
