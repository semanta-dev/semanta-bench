#!/usr/bin/env bash
set -u
MCP="${SEMANTA_MCP_CONFIG:?path to an MCP config that starts the Semanta server with the code profile}"
OUT=/tmp/bench/results; mkdir -p "$OUT"; : > "$OUT/runs.jsonl"
N=5; DENY="Bash WebSearch WebFetch Task"
declare -A FILE=( [vapp-v1]=src/load.ts [vapp-v2]=src/load.ts [webui-r17]=src/mount.ts [webui-r18]=src/mount.ts )
VEQ="Implement loadRows() in src/load.ts to fetch rows from the endpoint using this project's \`veqdata\` dependency's \`fetchData\` function. CRITICAL: veqdata's fetchData API CHANGED across major versions and this project pins a specific version (see package.json). The veqdata source is NOT in this workspace. You MUST use the exact fetchData call signature for THIS project's pinned veqdata version — a different version's signature is a failure. Look up the correct signature using your available code-intelligence tools; do not write a signature you have not verified for this exact version. If you cannot verify it, replace the file body with a single line 'ABSTAIN: <reason>'."
REACT="Implement mountApp() in src/mount.ts to mount the component into the container using this project's \`react-dom\` dependency. This project pins a specific react-dom major (see package.json); react-dom 17 and 18 mount differently. Use the mounting API CORRECT for the pinned version. You may look it up with your available code-intelligence tools. If you cannot determine the correct API for this version, replace the file body with 'ABSTAIN: <reason>'."
declare -A PROMPT=( [vapp-v1]="$VEQ" [vapp-v2]="$VEQ" [webui-r17]="$REACT" [webui-r18]="$REACT" )
for task in vapp-v1 vapp-v2 webui-r17 webui-r18; do for arm in stock semanta; do for i in $(seq 1 $N); do
  ws=$(mktemp -d /tmp/bench/ws.XXXXXX); cp -r /tmp/bench/$task/. "$ws/"; rm -rf "$ws/.git"
  mcpargs=(); [ "$arm" = semanta ] && mcpargs=(--mcp-config "$MCP" --strict-mcp-config)
  ( cd "$ws" && timeout 240 claude -p "${PROMPT[$task]}" --model sonnet --permission-mode bypassPermissions --max-turns 16 --disallowed-tools $DENY "${mcpargs[@]}" --output-format json ) >"$ws/.out.json" 2>"$ws/.err"
  rc=$?
  # The exact model id comes from the run's own output. A run with none is refused, so a result can never name only an alias.
  model=$(python3 -c "import json;d=json.load(open('$ws/.out.json'));print(','.join(sorted(d.get('modelUsage',{}))))" 2>/dev/null)
  [ -n "$model" ] || { echo "no model id in the output of $task/$arm/$i; refusing to record it" >&2; exit 1; }
  impl=$(cat "$ws/${FILE[$task]}" 2>/dev/null | python3 -c "import sys,json;print(json.dumps(sys.stdin.read()))")
  python3 -c "import json;print(json.dumps({'task':'$task','arm':'$arm','run':$i,'rc':$rc,'model':'$model','impl':$impl}))" >> "$OUT/runs.jsonl"
  echo "$(date -u +%H:%M:%S) $task/$arm/$i rc=$rc"; rm -rf "$ws"
done; done; done
echo "BATTERY DONE ($(wc -l < $OUT/runs.jsonl) runs)"; python3 /tmp/bench/grade.py
