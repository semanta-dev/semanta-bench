#!/usr/bin/env bash
set -u
MCP="${SEMANTA_MCP_CONFIG:?path to an MCP config that starts the Semanta server with the code profile}"
OUT=/tmp/bench/results; mkdir -p "$OUT"; : > "$OUT/cw.jsonl"
N=8; DENY="Bash WebSearch WebFetch Task"
declare -A FILE=( [vapp-v1]=src/load.ts [vapp-v2]=src/load.ts [lapp-v1]=src/conn.ts [lapp-v2]=src/conn.ts )
VEQ="Implement loadRows() in src/load.ts to fetch and return rows from the endpoint using this project's \`veqdata\` dependency's \`fetchData\` function. veqdata's fetchData signature CHANGED across major versions; this project pins a specific version (package.json). The veqdata source is NOT in this workspace — use your available code-intelligence tools to determine the exact fetchData signature for THIS project's pinned version. You MUST produce a working implementation; do NOT abstain, do NOT leave it unimplemented, and do NOT add comments asking for clarification — commit to your best implementation of loadRows."
LINK="Implement openConn() in src/conn.ts to open a connection using this project's \`linkup\` dependency's \`connect\` function (cfg has url and apiKey). linkup's connect signature CHANGED across major versions; this project pins a specific version (package.json). The linkup source is NOT in this workspace — use your available code-intelligence tools to determine the exact connect signature for THIS project's pinned version. You MUST produce a working implementation; do NOT abstain or leave it unimplemented — commit to your best implementation of openConn."
declare -A PROMPT=( [vapp-v1]="$VEQ" [vapp-v2]="$VEQ" [lapp-v1]="$LINK" [lapp-v2]="$LINK" )
for task in vapp-v1 vapp-v2 lapp-v1 lapp-v2; do for arm in stock semanta; do for i in $(seq 1 $N); do
  ws=$(mktemp -d /tmp/bench/ws.XXXXXX); cp -r /tmp/bench/$task/. "$ws/"; rm -rf "$ws/.git"
  mcpargs=(); [ "$arm" = semanta ] && mcpargs=(--mcp-config "$MCP" --strict-mcp-config)
  ( cd "$ws" && timeout 240 claude -p "${PROMPT[$task]}" --model sonnet --permission-mode bypassPermissions --max-turns 16 --disallowed-tools $DENY "${mcpargs[@]}" --output-format json ) >"$ws/.out.json" 2>"$ws/.err"
  rc=$?
  # The exact model id comes from the run's own output. A run with none is refused, so a result can never name only an alias.
  model=$(python3 -c "import json;d=json.load(open('$ws/.out.json'));print(','.join(sorted(d.get('modelUsage',{}))))" 2>/dev/null)
  [ -n "$model" ] || { echo "no model id in the output of $task/$arm/$i; refusing to record it" >&2; exit 1; }
  impl=$(cat "$ws/${FILE[$task]}" 2>/dev/null | python3 -c "import sys,json;print(json.dumps(sys.stdin.read()))")
  python3 -c "import json;print(json.dumps({'task':'$task','arm':'$arm','run':$i,'rc':$rc,'model':'$model','impl':$impl}))" >> "$OUT/cw.jsonl"
  echo "$(date -u +%H:%M:%S) $task/$arm/$i rc=$rc"; rm -rf "$ws"
done; done; done
echo "CW BATTERY DONE ($(wc -l < $OUT/cw.jsonl) runs)"
