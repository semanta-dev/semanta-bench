#!/usr/bin/env bash
# The evaluation: one worker per model, in parallel. Order inside a worker: Q5 (cross-repo quality), Q2 (shared context),
# Q1 and Q3 reruns of the no-Semanta arm and the skills arm under the isolated runner. Q5 and Q2 first because they carry the result.
# Resumable: finished runs are skipped. Costs money.
set -u; cd "$(dirname "$0")/.."
export OPENROUTER_API_KEY="$(grep -E '^OPENROUTER_API_KEY=' ../.env | cut -d= -f2- | tr -d "\"'")"
D=20261214
mkdir -p runs/q5-$D runs/q2-$D runs/q1-$D runs/q3-$D
python3 harness/canary.py >/dev/null 2>&1 || { echo "canary failed: isolation is broken, not running" >&2; exit 1; }
worker() { slot="$1"
  for arm in a1-grep a2-semanta a3-semanta-routing a4-semanta-skills; do
    python3 harness/run.py --arm $arm --family q5 --model $slot --runs 2 --max-turns 24 --timeout 300 --out runs/q5-$D/q5-$slot.jsonl >> runs/q5-$D/log-$slot.txt 2>&1 || echo "FAILED q5 $slot/$arm" >> runs/q5-$D/log-$slot.txt
  done
  for arm in a3-semanta-routing a4-semanta-skills; do
    python3 harness/run_q2.py --arm $arm --model $slot --runs 1 --out runs/q2-$D/q2-$slot.jsonl >> runs/q2-$D/log-$slot.txt 2>&1 || echo "FAILED q2 $slot/$arm" >> runs/q2-$D/log-$slot.txt
  done
  for arm in a1-grep a4-semanta-skills; do
    python3 harness/run.py --arm $arm --family q1 --model $slot --runs 2 --max-turns 20 --timeout 240 --out runs/q1-$D/q1-$slot.jsonl >> runs/q1-$D/log-$slot.txt 2>&1 || echo "FAILED q1 $slot/$arm" >> runs/q1-$D/log-$slot.txt
  done
  for arm in a1-grep a4-semanta-skills; do
    python3 harness/run.py --arm $arm --family q3 --model $slot --runs 5 --max-turns 24 --timeout 300 --out runs/q3-$D/q3-$slot.jsonl >> runs/q3-$D/log-$slot.txt 2>&1 || echo "FAILED q3 $slot/$arm" >> runs/q3-$D/log-$slot.txt
  done
  echo "WORKER DONE $slot" >> runs/q5-$D/log-$slot.txt
}
for slot in sonnet-latest glm-flash deepseek-flash; do worker $slot & done
wait
for d in q5 q2 q1 q3; do echo done > runs/$d-$D/DONE; done
