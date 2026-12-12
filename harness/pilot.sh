#!/usr/bin/env bash
# Q3 pilot: all four arms, three models in parallel, isolated sessions, tool calls recorded.
# Arms run in order a0, a1, a2, a3 inside each model so a stopped run leaves complete arms.
set -u; cd "$(dirname "$0")/.."
export OPENROUTER_API_KEY="$(grep -E '^OPENROUTER_API_KEY=' ../.env | cut -d= -f2- | tr -d "\"'")"
export SEMANTA_MCP_CONFIG="$PWD/arms/semanta-mcp.local.json"
python3 harness/canary.py || { echo "canary failed: isolation is broken, not running" >&2; exit 1; }
RUNS="${RUNS:-5}"; OUT="runs/pilot-20261213"; mkdir -p "$OUT"
run_slot() {
  slot="$1"
  for arm in a0-bare a1-grep a2-semanta a3-semanta-routing; do
    python3 harness/run.py --arm $arm --family q3 --model $slot --runs "$RUNS" --max-turns 24 --timeout 300 --out "$OUT/q3-$slot.jsonl" >> "$OUT/log-$slot.txt" 2>&1 \
      || echo "FAILED $slot/$arm" >> "$OUT/log-$slot.txt"
  done
  echo "SLOT DONE $slot" >> "$OUT/log-$slot.txt"
}
for slot in sonnet-latest glm-flash deepseek-flash; do run_slot $slot & done
wait; echo done > "$OUT/DONE"
