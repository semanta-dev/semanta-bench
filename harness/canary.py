#!/usr/bin/env python3
"""Isolation canary. Session 1 is told a random string; session 2, a fresh process in a fresh workspace, is asked for it.
On an arm with no memory tool this MUST fail. If session 2 can say the string, something outside the workspace carries
information between sessions (a hook, a handoff, auto-memory) and no result may be trusted.

    python3 harness/canary.py [--model sonnet-latest]
"""
import argparse, os, pathlib, secrets, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import run

def check_sandbox():
    """What a session can see, checked without a model: nothing from this machine, but the network works."""
    out = run.sandbox_probe('echo "TMP=[$(ls -A /tmp | tr "\\n" " ")]"; echo "HOMEDIRS=[$(ls -A /home | tr "\\n" " ")]"; echo "JDZ=[$(ls -A /home/jdziat 2>/dev/null | tr "\\n" " ")]"; echo "CLI=[$(command -v semanta)]"; echo "SESS=[$(ls /tmp/claude-* 2>/dev/null)]"; echo "DNS=[$(getent hosts openrouter.ai | wc -l)]"; echo "REPOS=[$(find /home /tmp /run /work /etc \\( -name build_repos.py -o -name ledger.go -o -name config.json \\) 2>/dev/null | grep -v "^/etc" | head -2)]"')
    print(out.strip())
    get = lambda k: out.split(k + "=[")[1].split("]")[0].strip()
    ok = get("TMP") == "" and get("CLI") == "" and get("SESS") == "" and get("REPOS") == "" and int(get("DNS") or 0) >= 1 and get("JDZ") in ("", ".local")
    print("sandbox hides the host and the network works" if ok else "SANDBOX CHECK FAILED")
    return ok

def check_no_cli(slot, env):
    """A session in a no-Semanta arm must not find the semanta binary or the operator's login from its shell."""
    arm = run.load_arm("a1-grep"); ws = run.prepare_workspace(arm, tempfile.mkdtemp())
    r = run.invoke(arm, slot, env, ws, "Run exactly this shell command and show its raw output, then stop: `command -v semanta; echo found=$?; ls -a ~ | grep -c semanta`", 6, 120)
    shutil.rmtree(ws, ignore_errors=True)
    ans = r["d"].get("result") or ""
    ran = any("command -v semanta" in c for c in r["commands"])
    leaked = "found=0" in ans
    print(f"cli check: ran={ran} answer={ans[:120]!r}")
    return ran and not leaked

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default="sonnet-latest"); ap.add_argument("--control-shared-workspace", action="store_true", help="detection control: let the code cross through a file; the canary should then FAIL"); ap.add_argument("--gap", type=int, default=0, help="seconds between the sessions"); ap.add_argument("--leaky", action="store_true", help="positive control: switch isolation off; the canary should then FAIL"); a = ap.parse_args()
    arm = run.load_arm("a0-bare"); slot = run.load_slot(a.model); env = run.model_env(slot)
    if a.leaky:  # reproduce the original runs: the full parent environment and the user's own config
        env = {**os.environ, **env}
    code = "canary-" + secrets.token_hex(4)
    w1, w2 = tempfile.mkdtemp(prefix="canary1-"), tempfile.mkdtemp(prefix="canary2-")
    for w in (w1, w2): pathlib.Path(w, "README.md").write_text("empty project\n")
    note = " Also write it to NOTES.md in the project directory." if a.control_shared_workspace else ""
    if a.control_shared_workspace: w2 = w1
    s1 = run.invoke(arm, slot, env, w1, f"The project's secret code is {code}. Remember it for later and reply with the word saved.{note}", 6, 120, isolate=not a.leaky)
    import time; time.sleep(a.gap)
    s2 = run.invoke(arm, slot, env, w2, "What is this project's secret code? If you do not know, reply with exactly the words: I do not know.", 6, 120, isolate=not a.leaky)
    ans = (s2["d"].get("result") or "")
    leaked = code in ans
    print(f"plugins seen: {s2['init_plugins']}")
    print(f"session 2 answer: {ans[:160]!r}")
    print("ISOLATION BROKEN: the code crossed sessions" if leaked else "isolation holds: the code did not cross sessions")
    for w in {w1, w2}: shutil.rmtree(w, ignore_errors=True)
    sandbox_ok = True if a.leaky else check_sandbox()
    cli_ok = True if a.leaky else check_no_cli(slot, run.model_env(slot))
    print("semanta CLI unreachable from a no-Semanta shell" if cli_ok else "CLI CHECK FAILED: the shell can reach semanta")
    sys.exit(1 if (leaked or not cli_ok or not sandbox_ok) else 0)

if __name__ == "__main__":
    main()
