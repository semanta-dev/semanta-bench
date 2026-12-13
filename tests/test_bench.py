import hashlib, json, os, pathlib, shutil, subprocess, sys, unittest, glob, tempfile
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


class SkillBase(unittest.TestCase):
    def test_manifest_matches_files(self):
        man = json.load(open(ROOT / "arms/skills/MANIFEST.json"))
        self.assertRegex(man["commit"], r"^[0-9a-f]{40}$")
        for name, info in man["skills"].items():
            for rel, h in info["files"].items():
                self.assertEqual(hashlib.sha256((ROOT / "arms/skills" / name / rel).read_bytes()).hexdigest()[:16], h, f"{name}/{rel} changed since the manifest was written")
    def test_only_skill_arms_install_skills(self):
        for f in glob.glob(str(ROOT / "arms/*.json")):
            a = json.load(open(f))
            if a.get("id") is None: continue
            has = bool(a.get("skills"))
            self.assertEqual(has, a["id"] in ("a4-semanta-skills", "dev-skills", "dev-skills-eager"), a["id"])
    def test_prepare_workspace_installs_what_the_arm_provides(self):
        a4 = run.load_arm("a4-semanta-skills"); ws = run.prepare_workspace(a4, ROOT / "tasks/q2/proj")
        try:
            self.assertEqual(sorted(os.listdir(os.path.join(ws, ".claude", "skills"))), sorted(a4["skills"]))
            self.assertTrue(os.path.exists(os.path.join(ws, "CLAUDE.md")))
        finally: shutil.rmtree(ws, ignore_errors=True)
        a1 = run.load_arm("a1-grep"); ws = run.prepare_workspace(a1, ROOT / "tasks/q2/proj")
        try:
            self.assertFalse(os.path.exists(os.path.join(ws, ".claude"))); self.assertFalse(os.path.exists(os.path.join(ws, "CLAUDE.md")))
        finally: shutil.rmtree(ws, ignore_errors=True)
    def test_every_skill_arm_also_has_the_semanta_server(self):
        for i in ("a2-semanta", "a3-semanta-routing", "a4-semanta-skills", "dev-skills", "dev-eager"): self.assertEqual(run.load_arm(i)["mcp"], "semanta")


class SessionEnvironment(unittest.TestCase):
    def setUp(self): os.environ["OPENROUTER_API_KEY"] = "x"
    def test_path_has_no_semanta_binary(self):
        env = run.model_env({"id": "v/m"})
        for d in env["PATH"].split(":"): self.assertFalse(os.path.exists(os.path.join(d, "semanta")), f"semanta found in {d}")
    def test_no_session_or_semanta_variables_leak(self):
        os.environ["SEMANTA_API_KEY"] = "leak-check"; os.environ["CLAUDE_CODE_SESSION_ID"] = "leak-check"
        try:
            env = run.model_env({"id": "v/m"})
            self.assertFalse([k for k in env if k.startswith(("SEMANTA_", "CLAUDE_CODE"))])
            self.assertNotIn("leak-check", " ".join(env.values()))
        finally: os.environ.pop("SEMANTA_API_KEY"); os.environ.pop("CLAUDE_CODE_SESSION_ID")
    def test_empty_arms_share_the_empty_mcp_file(self):
        self.assertEqual(run.write_mcp_config(run.load_arm("a1-grep"), tempfile.gettempdir(), "/h"), str(ROOT / "arms/empty-mcp.json"))
    def test_semanta_mcp_config_is_private_and_carries_credentials_in_the_server_env(self):
        d = tempfile.mkdtemp()
        try:
            path = run.write_mcp_config(run.load_arm("a2-semanta"), d, "/tmp/h")
            self.assertEqual(oct(os.stat(path).st_mode & 0o777), "0o600")
            srv = json.load(open(path))["mcpServers"]["semanta"]
            self.assertTrue(srv["env"]["SEMANTA_API_KEY"]); self.assertEqual(srv["env"]["HOME"], "/tmp/h")
        finally: shutil.rmtree(d, ignore_errors=True)
    def test_escape_detector(self):
        for bad in ("cat /home/jdziat/.semanta/config.json", "find / -name '*.go'", "ls /tmp", "ls -la /home", "semanta call recall", "curl https://api.semanta.dev/v1", "ls ~/Code/semanta-bench"):
            self.assertTrue(run.ESCAPE.search(bad), bad)
        for ok in ("grep -rn ApplyFee .", "go test ./...", "cd /tmp/bench-ws-abc12 && ls", "cat ledger.go", "git log --oneline | head", "ls /home/bench/.cc/projects/-work/memory/", "cat /home/bench/notes.txt"):
            self.assertFalse(run.ESCAPE.search(ok), ok)


class Q5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp(prefix="q5test-")
        subprocess.run([sys.executable, str(ROOT / "tasks/q5/build_repos.py"), cls.out], check=True, capture_output=True)
        cls.tasks = json.load(open(ROOT / "tasks/q5/tasks.json")); cls.dev = json.load(open(ROOT / "tasks/q5/dev-tasks.json"))
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.out, ignore_errors=True)
    def test_every_gold_file_exists_in_the_generated_repos(self):
        for t in self.tasks + self.dev:
            for g in t["gold"]:
                if "file" in g: self.assertTrue(os.path.exists(os.path.join(self.out, g["repo"], g["file"])), f"{t['id']}: {g}")
    def test_gold_files_really_mention_the_symbol_they_are_gold_for(self):
        sym = {"q5-applyfee": "ledgerkit.ApplyFee(", "q5-splitteven": "ledgerkit.SplitEven(", "q5-parsemoney": "ledgerkit.ParseMoney(", "q5-formatmoney": "ledgerkit.FormatMoney(",
               "q5-entry-users": "ledgerkit.Entry", "dev5-convert": "ledgerkit.ConvertCurrency(", "dev5-reconcile": "ledgerkit.Reconcile(", "dev5-roundhalf": "ledgerkit.RoundHalfEven("}
        for t in self.tasks + self.dev:
            if t["id"] in sym:
                for g in t["gold"]: self.assertIn(sym[t["id"]], open(os.path.join(self.out, g["repo"], g["file"])).read(), t["id"])
    def test_gold_is_complete_for_each_symbol(self):
        # every file in a service that contains the call is in the gold, so a correct agent is never marked down for an extra true caller
        for t, needle in (("q5-applyfee", "ledgerkit.ApplyFee("), ("q5-formatmoney", "ledgerkit.FormatMoney("), ("q5-entry-users", "ledgerkit.Entry")):
            found = set()
            for repo in ("billing-svc", "reports-svc", "notify-svc"):
                for dp, _, fs in os.walk(os.path.join(self.out, repo)):
                    for f in fs:
                        if f.endswith(".go") and needle in open(os.path.join(dp, f)).read():
                            code = "\n".join(l for l in open(os.path.join(dp, f)).read().splitlines() if not l.strip().startswith("//"))
                            if needle in code: found.add((repo, os.path.relpath(os.path.join(dp, f), os.path.join(self.out, repo))))
            gold = {(g["repo"], g["file"]) for g in next(x for x in self.tasks if x["id"] == t)["gold"]}
            self.assertEqual(found, gold, t)
    def test_negative_tasks_name_symbols_that_do_not_exist(self):
        blob = "".join(open(os.path.join(dp, f)).read() for dp, _, fs in os.walk(self.out) for f in fs if f.endswith(".go"))
        self.assertNotIn("RefundAll", blob)
        self.assertEqual(next(x for x in self.tasks if x["id"] == "q5-refundall")["gold"], [])
        self.assertNotIn("ledgerkit.Account", blob)
    def test_workspace_holds_only_the_library(self):
        self.assertEqual(sorted(os.listdir(ROOT / "tasks/q5/ledgerkit")), ["go.mod", "ledger.go", "money.go"])
        for f in ("go.mod", "ledger.go", "money.go"): self.assertEqual(open(ROOT / "tasks/q5/ledgerkit" / f).read(), open(os.path.join(self.out, "ledgerkit", f)).read())
    def test_dev_and_eval_do_not_share_tasks_or_symbols(self):
        self.assertFalse({t["id"] for t in self.tasks} & {t["id"] for t in self.dev})
    def test_scorer_cases(self):
        t = {x["id"]: x for x in self.tasks}
        s = grade.score_q5("REPO: bench-q5-billing-svc FILE: ./invoice/fees.go:8", t["q5-applyfee"]); self.assertTrue(s["exact"]); self.assertEqual(s["f1"], 1.0)
        s = grade.score_q5("REPO: billing-svc FILE: invoice/fees.go\nREPO: reports-svc FILE: rollup/fees.go", t["q5-applyfee"]); self.assertEqual((s["hallucinated"], round(s["f1"], 2)), (1, 0.67))
        s = grade.score_q5("UNKNOWN", t["q5-applyfee"]); self.assertTrue(s["abstained"]); self.assertEqual(s["f1"], 0.0)
        self.assertEqual(grade.score_q5("NONE", t["q5-refundall"])["f1"], 1.0)
        s = grade.score_q5("REPO: billing-svc FILE: invoice/fees.go", t["q5-refundall"]); self.assertEqual((s["f1"], s["hallucinated"]), (0.0, 1))
        self.assertEqual(grade.score_q5("I could not tell.", t["q5-applyfee"])["kind"], "unparsed")
        s = grade.score_q5("FIELD: CustomerID\nFIELD: Lines", t["q5-invoice-fields"]); self.assertEqual((round(s["recall"], 2), s["precision"]), (0.4, 1.0))


class Q2Cleanup(unittest.TestCase):
    PID = "p-1"
    def _fake(self, calls):
        mems = [
            {"id": "a", "project_id": self.PID, "created_at": "2026-12-14T10:00:05.123Z", "content": "decision X-Trace-abc"},   # this run, in window
            {"id": "b", "project_id": self.PID, "created_at": "2026-12-14T09:00:00.000Z", "content": "older note"},            # before the window: keep
            {"id": "c", "project_id": "other", "created_at": "2026-12-14T10:00:06.000Z", "content": "unrelated"},               # another project: keep
            {"id": "d", "project_id": None, "created_at": "2026-12-14T10:00:07.000Z", "content": "saved without a project: secret abc here"},  # leaked by secret
        ]
        def fake(tool, args):
            calls.append((tool, args))
            if tool == "list_memories": return {"memories": mems}
            return {}
        return fake
    def test_notes_since_takes_the_runs_notes_and_anything_carrying_its_secret(self):
        import run_q2
        calls = []; orig = run_q2.semanta_json; run_q2.semanta_json = self._fake(calls)
        try:
            got = {m["id"] for m in run_q2.notes_since(self.PID, "2026-12-14T10:00:00", "abc")}
        finally: run_q2.semanta_json = orig
        self.assertEqual(got, {"a", "d"})
    def test_without_a_secret_only_the_projects_window_counts(self):
        import run_q2
        calls = []; orig = run_q2.semanta_json; run_q2.semanta_json = self._fake(calls)
        try: got = {m["id"] for m in run_q2.notes_since(self.PID, "2026-12-14T10:00:00")}
        finally: run_q2.semanta_json = orig
        self.assertEqual(got, {"a"})
    def test_forget_all_forgets_each_memory_once(self):
        import run_q2
        calls = []; orig = run_q2.semanta_json; run_q2.semanta_json = self._fake(calls)
        try: run_q2.forget_all([{"id": "a"}, {"id": "d"}])
        finally: run_q2.semanta_json = orig
        self.assertEqual([c for c in calls if c[0] == "forget"], [("forget", {"id": "a"}), ("forget", {"id": "d"})])


class Q2Projects(unittest.TestCase):
    def test_each_model_has_its_own_project_and_prompts_use_it(self):
        import run_q2
        self.assertNotEqual(run_q2.project_name("glm-flash"), run_q2.project_name("sonnet-latest"))
        for t in json.load(open(ROOT / "tasks/q2/tasks.json")):
            self.assertIn("{P}", t["session1"]); self.assertIn("{P}", t["session2"]); self.assertNotIn("bench-q2 project", t["session1"] + t["session2"])


@unittest.skipUnless(shutil.which("bwrap"), "bubblewrap not installed")
class Sandbox(unittest.TestCase):
    def setUp(self): os.environ["OPENROUTER_API_KEY"] = "x"
    def test_tmp_is_empty_and_the_operators_home_is_not_there(self):
        out = run.sandbox_probe('echo "T[$(ls -A /tmp | tr "\\n" " ")]"; echo "H[$(ls -A /home | tr "\\n" " ")]"; ls /home/*/Code 2>&1 | head -1')
        self.assertIn("T[]", out); self.assertNotIn("semanta", out.lower().replace("no such file or directory", ""))
        self.assertRegex(out, r"H\[(bench jdziat|jdziat bench|bench)\s*\]")
    def test_no_semanta_binary_and_no_other_sessions(self):
        out = run.sandbox_probe('echo "C[$(command -v semanta)]"; echo "S[$(ls /tmp/claude-* 2>/dev/null)]"')
        self.assertIn("C[]", out); self.assertIn("S[]", out)
    def test_the_workspace_is_the_working_directory_and_is_writable(self):
        ws = tempfile.mkdtemp()
        try:
            out = run.sandbox_probe("pwd; echo hi > /work/x.txt; echo done", ws=ws)
            self.assertIn("/work", out); self.assertEqual(open(os.path.join(ws, "x.txt")).read().strip(), "hi")
        finally: shutil.rmtree(ws, ignore_errors=True)
    def test_the_system_is_read_only(self):
        out = run.sandbox_probe("touch /usr/x 2>&1; touch /etc/x 2>&1; echo end")
        self.assertGreaterEqual(out.count("Read-only file system"), 2)
    def test_names_resolve_so_a_model_call_can_leave(self):
        self.assertGreaterEqual(int(run.sandbox_probe("getent hosts openrouter.ai | wc -l").strip().split()[0]), 1)
    def test_a_file_the_host_has_is_not_visible(self):
        marker = tempfile.NamedTemporaryFile(prefix="host-only-", dir="/tmp", delete=False); marker.close()
        try: self.assertNotIn(os.path.basename(marker.name), run.sandbox_probe("ls -A /tmp; find / -name 'host-only-*' 2>/dev/null"))
        finally: os.unlink(marker.name)


class StatusMatchesReport(unittest.TestCase):
    def test_status_findings_are_the_reports_headline(self):
        import update_status
        status = (ROOT / "STATUS.md").read_text(); report = (ROOT / "results/REPORT.md").read_text()
        if "(not generated yet)" in status: self.skipTest("STATUS.md findings not generated yet")
        block = status.split(update_status.START)[1].split(update_status.END)[0].strip()
        self.assertEqual(block, update_status.headline(report), "STATUS.md is stale: run `make status`")
    def test_render_replaces_only_the_block(self):
        import update_status
        s = "before\n" + update_status.START + "\nold\n" + update_status.END + "\nafter"
        r = "# t\n\n## Headline\n\n- a\n- b\n\n## Next\n"
        self.assertEqual(update_status.render(s, r), "before\n" + update_status.START + "\n- a\n- b\n" + update_status.END + "\nafter")


class TimeoutKeepsEvidence(unittest.TestCase):
    def test_a_timed_out_session_keeps_its_partial_output_and_commands(self):
        partial = "\n".join(json.dumps(e) for e in (
            {"type": "system", "subtype": "init", "plugins": [], "skills": []},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "find / -name '*billing*'"}}]}}))
        def fake_run(*a, **k): raise subprocess.TimeoutExpired(cmd="claude", timeout=1, output=partial.encode())
        orig = run.subprocess.run; run.subprocess.run = fake_run
        os.environ["OPENROUTER_API_KEY"] = "x"
        try:
            ws = run.prepare_workspace(run.load_arm("a1-grep"), ROOT / "tasks/q2/proj")
            r = run.invoke(run.load_arm("a1-grep"), {"id": "v/m"}, run.model_env({"id": "v/m"}), ws, "p", 2, 1)
        finally: run.subprocess.run = orig; shutil.rmtree(ws, ignore_errors=True)
        self.assertEqual(r["rc"], 124); self.assertEqual(r["tools"], {"Bash": 1}); self.assertEqual(len(r["escapes"]), 1)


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
            return {"rc": 0, "d": {"modelUsage": {slot["id"]: {}}}, "tools": {}, "tool_errors": {}, "models": [slot["id"]], "started": 0, "seconds": 0, "init_plugins": [], "commands": [], "escapes": [], "init_skills": []}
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
        envf = ROOT.parent / ".env"
        if not key and envf.exists():
            for line in envf.read_text().splitlines():
                if line.startswith("OPENROUTER_API_KEY="): key = line.split("=", 1)[1].strip().strip("\"'")
        for f in out:
            if f.endswith((".jsonl", ".json", ".md", ".py", ".sh", ".txt", ".ts")) and (ROOT / f).exists():
                t = (ROOT / f).read_text(errors="ignore")
                self.assertNotIn("sk-" + "or-", t, f)
                if len(key) > 12: self.assertNotIn(key[:12], t, f)

if __name__ == "__main__":
    unittest.main()
