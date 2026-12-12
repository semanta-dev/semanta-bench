#!/usr/bin/env bash
# Pilot: every slot x arm on q3. Key is read from ../.env, only OPENROUTER_API_KEY is exported.
set -u; cd "$(dirname "$0")/.."
export OPENROUTER_API_KEY="$(grep -E '^OPENROUTER_API_KEY=' ../.env | cut -d= -f2- | tr -d "\"'")"
export SEMANTA_MCP_CONFIG="$PWD/arms/semanta-mcp.local.json"
RUNS="${RUNS:-5}"; OUT="runs/pilot-$(date -u +%Y%m%d)"; mkdir -p "$OUT"
run_slot() {
  slot="$1"
  for arm in a0-bare a1-grep a2-semanta; do
    python3 harness/run.py --arm $arm --family q3 --model $slot --runs "$RUNS" --max-turns 24 --timeout 300 --out "$OUT/q3-$slot.jsonl" >> "$OUT/log-$slot.txt" 2>&1 \
      || echo "FAILED $slot/$arm" >> "$OUT/log-$slot.txt"
  done
  echo "SLOT DONE $slot $(wc -l < $OUT/q3-$slot.jsonl) runs" >> "$OUT/log-$slot.txt"
}
for slot in sonnet-latest glm-flash deepseek-flash; do run_slot $slot & done
wait
echo "PILOT DONE" > "$OUT/DONE"
