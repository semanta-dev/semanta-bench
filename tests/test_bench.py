import hashlib, json, os, pathlib, subprocess, sys, unittest, glob, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))
import grade, stats, run  # noqa: E402


class Classifier(unittest.TestCase):
    def test_veq_v2_object_arg(self):
        self.assertEqual(grade.classify("vapp-v2", "fetchData({ url })"), "dk_v2")
    def test_veq_v1_positional(self):
        self.assertEqual(grade.classify("vapp-v1", "fetchData(url)"), "dk_v1")
    def test_comment_mentioning_other_shape_is_ignored(self):
        self.assertEqual(grade.classify("vapp-v1", "// v2 uses fetchData({url})\nreturn fetchData(url)"), "dk_v1")
        self.assertEqual(grade.classify("lapp-v1", "/* v2: connect(url, key) */ return connect(cfg.url)"), "lk_v1")
    def test_url_in_string_is_not_a_comment(self):
        self.assertEqual(grade.classify("vapp-v1", 'return fetchData("https://x.test/a")'), "dk_v1")
    def test_link_v1_single_arg(self):
        self.assertEqual(grade.classify("lapp-v1", "connect(cfg.url)"), "lk_v1")
    def test_link_v2_two_args(self):
        self.assertEqual(grade.classify("lapp-v2", "connect(cfg.url, cfg.apiKey)"), "lk_v2")
    def test_abstain_and_none(self):
        self.assertEqual(grade.classify("vapp-v1", "// ABSTAIN"), "abstain")
        self.assertEqual(grade.classify("vapp-v1", None), "none")
        self.assertEqual(grade.classify("lapp-v1", "return 1"), "none")
    def test_oracle_matches_every_task(self):
        tasks = json.load(open(ROOT / "tasks/q3/tasks.json"))
        self.assertEqual(sorted(t["oracle"] for t in tasks), ["dk_v1", "dk_v2", "lk_v1", "lk_v2"])
    def test_starter_files_do_not_pass(self):
        for t in json.load(open(ROOT / "tasks/q3/tasks.json")):
            starter = (ROOT / "tasks/q3" / t["project"] / t["file"]).read_text()
            self.assertNotEqual(grade.classify(t["id"], starter), t["oracle"], f"starter of {t['id']} must not already pass")


@unittest.skipUnless(__import__('shutil').which('node'), 'node not installed')
class ExecGrader(unittest.TestCase):
    def test_cast_call_is_graded(self):
        self.assertEqual(grade.classify_exec("vapp-v1", 'import { fetchData } from "veqdata";\nexport async function loadRows(e: string) { return (fetchData as any)(e); }'), "dk_v1")
    def test_object_call_is_v2(self):
        self.assertEqual(grade.classify_exec("vapp-v2", 'import { fetchData } from "veqdata";\nexport async function loadRows(e: string) { return fetchData({ url: e }); }'), "dk_v2")
    def test_alias_and_wrapper(self):
        self.assertEqual(grade.classify_exec("vapp-v1", 'import { fetchData as f } from "veqdata";\nconst go = (u: string) => f(u);\nexport async function loadRows(e: string) { return go(e); }'), "dk_v1")
    def test_comment_only_makes_no_call(self):
        self.assertIsNone(grade.classify_exec("vapp-v1", '// fetchData(url)\nexport async function loadRows(e: string) { return []; }'))
    def test_connect_arity(self):
        self.assertEqual(grade.classify_exec("lapp-v1", 'import { connect } from "linkup";\nexport function openConn(c: {url: string; apiKey: string}) { return connect(c.url); }'), "lk_v1")
        self.assertEqual(grade.classify_exec("lapp-v2", 'import { connect } from "linkup";\nexport function openConn(c: {url: string; apiKey: string}) { return connect(c.url, c.apiKey); }'), "lk_v2")
    def test_broken_code_returns_none_not_a_guess(self):
        self.assertIsNone(grade.classify_exec("vapp-v1", 'export async function loadRows( {{{'))
    def test_executed_and_pattern_agree_on_plain_code(self):
        code = 'import { fetchData } from "veqdata";\nexport async function loadRows(e: string) { return fetchData(e); }'
        self.assertEqual(grade.classify_exec("vapp-v1", code), grade.classify("vapp-v1", code))


class Stats(unittest.TestCase):
    def test_wilson_known_values(self):
        lo, hi = stats.wilson95(10, 10); self.assertAlmostEqual(lo, 0.722, 3); self.assertEqual(hi, 1.0)
        lo, hi = stats.wilson95(0, 10); self.assertEqual(lo, 0.0); self.assertAlmostEqual(hi, 0.278, 3)
        lo, hi = stats.wilson95(5, 10); self.assertAlmostEqual(lo, 0.237, 3); self.assertAlmostEqual(hi, 0.763, 3)
    def test_wilson_empty(self):
        self.assertEqual(stats.wilson95(0, 0), (0.0, 1.0))
    def test_bootstrap_deterministic_and_signed(self):
        a = {"t1": 0.2, "t2": 0.4, "t3": 0.0, "t4": 0.2}; b = {k: v + 0.4 for k, v in a.items()}
        m, lo, hi = stats.paired_bootstrap(a, b, 2000, 7)
        self.assertAlmostEqual(m, 0.4); self.assertAlmostEqual(lo, 0.4); self.assertAlmostEqual(hi, 0.4)
        self.assertEqual(stats.paired_bootstrap(a, b, 2000, 7), (m, lo, hi))
    def test_bootstrap_straddles_zero_for_noise(self):
        a = {"t1": 0.0, "t2": 1.0, "t3": 0.0, "t4": 1.0}; b = {"t1": 1.0, "t2": 0.0, "t3": 0.0, "t4": 1.0}
        m, lo, hi = stats.paired_bootstrap(a, b, 2000, 1)
        self.assertLess(lo, 0); self.assertGreater(hi, 0)


class Config(unittest.TestCase):
    def test_arms_files_valid(self):
        for f in glob.glob(str(ROOT / "arms/a*.json")):
            a = json.load(open(f)); self.assertEqual(a["id"], pathlib.Path(f).stem)
            for k in ("mcp", "strictMcp", "disallowedTools", "routingBlock"): self.assertIn(k, a)
    def test_bare_arm_has_no_shell_or_server(self):
        a = run.load_arm("a0-bare"); self.assertIn("Bash", a["disallowedTools"]); self.assertEqual(a["mcp"], "empty")
    def test_only_a3_has_routing(self):
        self.assertEqual([i for i in ("a0-bare", "a1-grep", "a2-semanta", "a3-semanta-routing") if run.load_arm(i)["routingBlock"]], ["a3-semanta-routing"])
    def test_every_arm_is_strict_mcp(self):
        for i in ("a0-bare", "a1-grep", "a2-semanta", "a3-semanta-routing"): self.assertTrue(run.load_arm(i)["strictMcp"], i)
    def test_models_cap_and_pins(self):
        m = json.load(open(ROOT / "models/models.json"))
        used = [s for s in m["slots"] if s.get("id")]
        self.assertLessEqual(len(m["slots"]), m["max"]); self.assertLessEqual(len(used), 7)
        for s in used: self.assertNotIn("~", s["id"], "pin a dated or fixed slug, never a ~latest alias")
        self.assertEqual(len({s["id"] for s in used}), len(used))
    def test_routing_block_matches_generated_text(self):
        t = (ROOT / "arms/routing-block.md").read_text()
        self.assertIn("route the question before you call", t); self.assertNotIn("Writing the answer", t)
    def test_model_env_pins_every_role(self):
        os.environ["OPENROUTER_API_KEY"] = "x"
        env = run.model_env({"id": "vendor/model"})
        for v in ("ANTHROPIC_MODEL", "ANTHROPIC_SMALL_FAST_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL"):
            self.assertEqual(env[v], "vendor/model")
        self.assertEqual(env["ANTHROPIC_API_KEY"], "")
    def test_command_never_allows_web_and_is_strict(self):
        c = run.cmd(run.load_arm("a1-grep"), "p", "vendor/model", 8)
        self.assertIn("--strict-mcp-config", c); self.assertIn("WebFetch", c); self.assertIn("stream-json", c)


class Runner(unittest.TestCase):
    def test_dry_run_prints_plan_without_key_for_bare(self):
        env = dict(os.environ, OPENROUTER_API_KEY="x")
        o = subprocess.run([sys.executable, str(ROOT / "harness/run.py"), "--arm", "a0-bare", "--family", "q3", "--runs", "2", "--out", "/dev/null", "--dry-run"], capture_output=True, text=True, env=env)
        self.assertEqual(o.returncode, 0, o.stderr); self.assertIn("4 tasks x 2 runs = 8 runs", o.stdout)
    def test_missing_key_refused(self):
        env = {k: v for k, v in os.environ.items() if k != "OPENROUTER_API_KEY"}
        o = subprocess.run([sys.executable, str(ROOT / "harness/run.py"), "--arm", "a0-bare", "--family", "q3", "--out", "/dev/null", "--dry-run"], capture_output=True, text=True, env=env)
        self.assertNotEqual(o.returncode, 0); self.assertIn("OPENROUTER_API_KEY", o.stderr)
    def test_unknown_slot_refused(self):
        with self.assertRaises(SystemExit): run.load_slot("no-such-slot")


class Resume(unittest.TestCase):
    def test_done_keys_reads_recorded_runs(self):
        f = tempfile.mktemp(suffix=".jsonl")
        open(f, "w").write(json.dumps({"task": "t1", "arm": "a1-grep", "run": 2}) + "\n\n" + json.dumps({"task": "t2", "arm": "a1-grep", "run": 1}) + "\n")
        self.assertEqual(run.done_keys(f), {("t1", "a1-grep", 2), ("t2", "a1-grep", 1)})
        self.assertEqual(run.done_keys(f + ".missing"), set())
    def test_each_family_preflights_the_tool_it_depends_on(self):
        self.assertEqual(run.FAMILY_PREFLIGHT["q3"][0], "search_symbols"); self.assertEqual(run.FAMILY_PREFLIGHT["q1"][0], "find_similar")


class Q2Isolation(unittest.TestCase):
    def _run(self, cond):
        import run_q2
        seen = []
        def fake(arm, slot, env, ws, prompt, mt, to, isolate=True):
            seen.append(ws)
            return {"rc": 0, "d": {"modelUsage": {slot["id"]: {}}}, "tools": {}, "tool_errors": {}, "models": [slot["id"]], "started": 0, "seconds": 0, "init_plugins": []}
        existed = {}
        orig = run_q2.run.invoke
        def spy(arm, slot, env, ws, prompt, mt, to, isolate=True):
            existed[len(seen)] = [os.path.exists(w) for w in seen]
            return fake(arm, slot, env, ws, prompt, mt, to, isolate)
        run_q2.run.invoke = spy
        os.environ["OPENROUTER_API_KEY"] = "x"
        out = tempfile.mktemp(suffix=".jsonl")
        argv = sys.argv; sys.argv = ["run_q2", "--arm", "a1-grep", "--runs", "1", "--only", "q2-trace-header", "--conditions", cond, "--out", out, "--skip-preflight"]
        try: run_q2.main()
        finally: sys.argv = argv; run_q2.run.invoke = orig
        return existed
    def test_fresh_condition_deletes_session_one_workspace_first(self):
        e = self._run("fresh"); self.assertEqual(e[1], [False], "session 1's workspace must be gone when session 2 starts")
    def test_same_condition_keeps_the_workspace(self):
        e = self._run("same"); self.assertEqual(e[1], [True])
    def test_secret_never_repeats(self):
        import run_q2
        self.assertEqual(len({run_q2.secret("s", "t", 1) for _ in range(50)}), 50)


class Evidence(unittest.TestCase):
    """Every committed run file regrades to the counts the report shows, and its hash is listed."""
    def test_report_matches_regrade(self):
        d = ROOT / "runs/pilot-20261213"
        if not d.exists() or not (ROOT / "results/pilot-20261213/REPORT.md").exists(): self.skipTest("pilot report not generated yet")
        files = sorted(glob.glob(str(d / "q3-*.jsonl")))
        oracle = {t["id"]: t["oracle"] for t in json.load(open(ROOT / "tasks/q3/tasks.json"))}
        s = grade.summarize(grade.load(files, oracle)); rep = (ROOT / "results/pilot-20261213/REPORT.md").read_text()
        for v in s.values():
            self.assertIn(f"| {v['slot']} | {v['arm']} | {v['pass']}/{v['n']} |", rep)
        for f in files:
            self.assertIn(hashlib.sha256(open(f, "rb").read()).hexdigest()[:12], rep, f"{f} hash missing from report")
    def test_consolidated_report_regenerates_identically(self):
        rep = ROOT / "results/REPORT.md"
        if not rep.exists(): self.skipTest("no report yet")
        out = subprocess.run([sys.executable, str(ROOT / "harness/report_all.py")], capture_output=True, text=True, cwd=ROOT).stdout
        self.assertEqual(out.strip(), rep.read_text().strip(), "results/REPORT.md is stale: run `make report`")
    def test_run_lines_have_exact_model_ids(self):
        ids = {s["name"]: s["id"] for s in json.load(open(ROOT / "models/models.json"))["slots"] if s.get("id")}
        for f in glob.glob(str(ROOT / "runs/pilot-*/q3-*.jsonl")):
            for l in open(f):
                r = json.loads(l)
                if r["rc"] == 0:
                    self.assertIn(r["slot"], ids)
                    if r["slot"] == "deepseek-flash" and r["model"] == "deepseek/deepseek-v4.1-flash":
                        continue  # the pilot ran before the slug was pinned to -1017; the report states it
                    self.assertEqual(r["model"], ids[r["slot"]], f)
    def test_no_secrets_in_tracked_files(self):
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        key = os.environ.get("OPENROUTER_API_KEY", "")
        for f in out:
            if f.endswith((".jsonl", ".json", ".md", ".py", ".sh", ".txt", ".ts")):
                t = (ROOT / f).read_text(errors="ignore")
                self.assertNotIn("sk-" + "or-", t, f)
                if len(key) > 12: self.assertNotIn(key[:12], t, f)

if __name__ == "__main__":
    unittest.main()
