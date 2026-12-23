import json
import os
import pty
import select
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from helpers import CLEAN_ENV, KEEL, git, make_project, run_keel
import keel  # noqa: E402  须在 helpers 把 scripts 加进 sys.path 之后
from keellib import gates, store

TASKS = "docs/devdocs/04-dev-tasks.md"


class GatesTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(self._t.name)
        self.p = store.Project(self.root)

    def write(self, rel: str, text: str) -> None:
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def commit(self) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "c")

    def main_accept(self, *args: str, answer: str = "accept") -> int:
        with mock.patch("keellib.gates.read_tty", return_value=answer):
            return keel.main(["--root", self.root, *args])

    def notty(self, *args: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run([sys.executable, KEEL, "--root", self.root, *args], capture_output=True, text=True,
                              env=CLEAN_ENV, start_new_session=True, stdin=subprocess.DEVNULL)

    def log(self) -> list:
        with open(os.path.join(self.root, ".keel", "gate-log.jsonl"), encoding="utf-8") as f:
            return [json.loads(x) for x in f]

    # K3
    def test_k3_unchanged_long_line_ok_new_long_line_hit(self) -> None:
        old = "旧" * 600
        self.write(TASKS, old + "\n短\n")
        self.commit()
        self.assertEqual(gates.check_k3(self.p, TASKS, old + "\n改\n"), [])
        hit = gates.check_k3(self.p, TASKS, old + "\n" + "新" * 501 + "\n")
        self.assertEqual([(f.gate, f.line) for f in hit], [("K3", 2)])
        self.assertEqual(gates.check_k3(self.p, TASKS, old + "\n" + "新" * 500 + "\n"), [])
        self.assertEqual(len(gates.check_k3(self.p, TASKS, old + "x\n")), 1)

    def test_k3_not_carrier_and_no_head(self) -> None:
        self.assertFalse(gates.is_carrier("docs/devdocs/audit/T-1/x.md"))
        self.assertTrue(gates.is_carrier(TASKS))
        self.assertFalse(gates.is_carrier(".claude/rules/devdocs-state.md"))
        self.assertEqual(len(gates.check_k3(self.p, TASKS, "新" * 501)), 1)  # 无 HEAD 版本

    def test_k3_repo_without_commit(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            p = store.Project(make_project(t, commit=False))
            self.assertEqual(len(gates.check_k3(p, TASKS, "新" * 501)), 1)

    # K4
    def k4(self, rel: str, size: int) -> list:
        return [(f.gate, f.level) for f in gates.check_k4(self.p, rel, size)]

    def test_k4_bands(self) -> None:
        rel = "docs/devdocs/02-system-design.md"
        self.assertEqual(self.k4(rel, 26000), [])
        self.assertEqual(self.k4(rel, 30000), [("K4", "warn")])
        self.assertEqual(self.k4(rel, 40000), [("K4", "block")])  # 新文件视为变大

    def test_k4_shrink_passes_grow_blocks(self) -> None:
        rel = "docs/devdocs/02-system-design.md"
        self.write(rel, "a" * 45000)
        self.commit()
        self.write(rel, "a" * 44000)
        rc, _, err = run_keel(self.root, "check", "--paths", rel)
        self.assertEqual(rc, 0)
        self.assertIn("K4", err)
        self.write(rel, "a" * 46000)
        self.assertEqual(run_keel(self.root, "check", "--paths", rel)[0], 1)

    def test_k4_staged_reads_index_not_worktree(self) -> None:
        rel = "docs/devdocs/02-system-design.md"
        self.write(rel, "a" * 20000)
        self.commit()
        self.write(rel, "a" * 40000)
        git(self.root, "add", rel)
        self.write(rel, "a" * 10000)  # 工作区改小，index 仍是 40000
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 1)
        self.write(rel, "a" * 15000)
        git(self.root, "add", rel)  # 暂存改小后的版本
        self.write(rel, "a" * 45000)  # 工作区继续写大
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 0)

    def test_k4_scope_all_devdocs(self) -> None:
        self.write("docs/devdocs/01-requirements.md", "a" * 40000)
        rc, _, err = run_keel(self.root, "check")
        self.assertEqual(rc, 1)
        self.assertIn("01-requirements.md", err)

    def test_k4_warn_only_files(self) -> None:
        rels = ["docs/devdocs/archive/04-dev-tasks-archive.md", "docs/devdocs/00-feature-log.md",
                "docs/devdocs/backlog.md"]
        for rel in rels:
            self.assertEqual(self.k4(rel, 50000), [("K4", "warn")], rel)
        for rel in rels:
            self.write(rel, ("a" * 99 + "\n") * 500)  # 50000 字节，行不超 K3 上限
        rc, _, err = run_keel(self.root, "check")
        self.assertEqual(rc, 0)
        self.assertIn("K4", err)

    def test_k4_migration_archives_warn_only(self) -> None:
        for rel in ("docs/devdocs/audit/migration-v3.md", "docs/devdocs/audit/migration-v3-backlog.md"):
            self.assertEqual(self.k4(rel, 40000), [("K4", "warn")], rel)
        self.write("docs/devdocs/audit/migration-v3.md", ("a" * 99 + "\n") * 400)  # 40000 字节
        self.assertEqual(run_keel(self.root, "check", "--paths", "docs/devdocs/audit/migration-v3.md")[0], 0)

    def test_k4_unregistered_path_blocks(self) -> None:
        self.assertEqual(self.k4("docs/devdocs/zz-unknown.md", 40000), [("K4", "block")])

    def test_k4_project_level_caps_not_raises(self) -> None:
        rel = "docs/devdocs/02-system-design.md"
        self.write(rel, "a" * 30000)  # warn 区：默认配置 rc=0
        self.assertEqual(run_keel(self.root, "check", "--paths", rel)[0], 0)
        self.write(rel, "a" * 40000)
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(self.main_accept("gate", "set", "K4", "warn", "--reason", "x"), 0)
        self.assertEqual(run_keel(self.root, "check", "--paths", rel)[0], 0)
        self.assertEqual(self.main_accept("gate", "set", "K4", "off", "--reason", "x"), 0)
        rc, _, err = run_keel(self.root, "check", "--paths", rel)
        self.assertEqual((rc, err), (0, ""))

    # K6
    def test_k6_unregistered_new_file_blocked(self) -> None:
        self.write("docs/devdocs/design/x.md", "x\n")
        rc, _, err = run_keel(self.root, "check", "--paths", "docs/devdocs/design/x.md")
        self.assertEqual(rc, 1)
        self.assertIn("K6", err)
        self.write("docs/devdocs/state-extra.yaml", "a: 1\n")  # 不限 .md
        self.assertEqual(run_keel(self.root, "check")[0], 1)

    def test_k6_existing_unregistered_ignored(self) -> None:
        self.write("docs/devdocs/ref/y.md", "a\n")
        self.commit()
        self.write("docs/devdocs/ref/y.md", "b\n")
        rc, _, err = run_keel(self.root, "check")
        self.assertEqual((rc, err), (0, ""))

    def test_k6_audit_records_allowed(self) -> None:
        self.write("docs/devdocs/audit/F-3/external-review-r1.md", "x\n")
        self.assertEqual(run_keel(self.root, "check")[:1], (0,))
        self.assertNotIn("K6", run_keel(self.root, "check")[2])

    def test_k6_unregistered_dotfile_ignored(self) -> None:
        self.write("docs/devdocs/.DS_Store", "x\n")
        rc, _, err = run_keel(self.root, "check")
        self.assertEqual((rc, err), (0, ""))

    def test_k6_staged_new_file_removed_from_worktree(self) -> None:
        rel = "docs/devdocs/design/x.md"
        self.write(rel, "x\n")
        git(self.root, "add", rel)
        os.remove(os.path.join(self.root, rel))
        rc, _, err = run_keel(self.root, "check", "--staged")
        self.assertEqual(rc, 1)
        self.assertIn("K6", err)

    def test_k6_split_index_staged(self) -> None:
        main, split = "docs/devdocs/04-dev-tasks.md", "docs/devdocs/04-dev-tasks-api.md"
        self.write(main, "# 主\n")
        self.commit()
        self.write(split, "x\n")
        self.write(main, "# 主\n04-dev-tasks-api.md\n")  # 工作区已加索引，未暂存
        git(self.root, "add", split)
        rc, _, err = run_keel(self.root, "check", "--staged")
        self.assertEqual(rc, 1)
        self.assertIn("分册未进主文件索引", err)
        git(self.root, "add", main)
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 0)
        git(self.root, "rm", "-q", "--cached", main)  # 主文件不在 index
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 1)

    def test_gate_set_k6(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(run_keel(self.root, "gate", "set", "K6", "block", "--reason", "x")[0], 0)
        self.assertEqual(self.main_accept("gate", "set", "K6", "warn", "--reason", "x"), 0)
        self.assertEqual(run_keel(self.root, "gate", "set", "K5", "off", "--reason", "x")[0], 2)

    # 档位与 CLI
    def test_gate_set_and_levels(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(run_keel(self.root, "gate", "set", "K5", "off", "--reason", "x")[0], 2)
        self.assertEqual(run_keel(self.root, "gate", "set", "K3", "bogus", "--reason", "x")[0], 2)
        self.assertEqual(self.main_accept("gate", "set", "K3", "warn", "--reason", "x"), 0)
        self.assertEqual(gates.levels(self.p)["K3"], "warn")
        self.assertEqual(gates.levels(self.p)["K1"], "block")
        self.write(TASKS, "新" * 501 + "\n")
        rc, _, err = run_keel(self.root, "check", "--paths", TASKS)
        self.assertEqual(rc, 0)
        self.assertIn("K3", err)
        self.assertEqual([e["result"] for e in self.log()], ["gate-set", "warn"])
        self.assertEqual(self.log()[1]["client"], "cli")

    def test_check_blocks_by_default_and_off_skips(self) -> None:
        self.write(TASKS, "新" * 501 + "\n")
        rc, _, err = run_keel(self.root, "check")  # 未迁移项目也跑 K3
        self.assertEqual(rc, 1)
        self.assertIn("audit/T-xxx", err)
        self.assertEqual(self.log()[0]["result"], "block")
        blocks, warns = gates.apply_levels(self.p, [], "cli", "check")
        self.assertEqual((blocks, warns), ([], []))

    def test_check_staged_state_file(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks")[0], 0)
        rel = "docs/devdocs/state/tasks/T-1.json"
        self.write(rel, '{"id": "T-1", "hand": true}\n')
        git(self.root, "add", rel)
        rc, _, err = run_keel(self.root, "check", "--staged")
        self.assertEqual(rc, 1)
        self.assertIn("K1", err)
        self.assertIn(rel, err)

    def test_levels_resolved_once(self) -> None:
        """F-005：一次检查只做一次档位解析，不按发现条数重复完整性扫描。"""
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(self.main_accept("gate", "set", "K3", "warn", "--reason", "x"), 0)
        self.write(TASKS, ("a" * 501 + "\n") * 20)
        with mock.patch.object(store, "integrity_violations", wraps=store.integrity_violations) as m:
            findings, _ = gates.collect(self.p, None)
            _, warns = gates.apply_levels(self.p, findings, "cli", "check")
        self.assertEqual(len(warns), 20)
        self.assertEqual(m.call_count, 2)  # collect 的 K1/K2 一次 + 档位一次

    def test_check_skips_k1k2_while_writer_holds_lock(self) -> None:
        """M3：写方持锁时，Post 1 秒拿不到共享锁就跳过 K1/K2 并说明（K3/K4 照常）；check / pre-commit 退出码 3。"""
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.write("docs/devdocs/state/tasks/T-1.json", "{}\n")
        self.write(TASKS, "新" * 501 + "\n")
        code = ("import sys, time; sys.path.insert(0, sys.argv[1])\n"
                "from keellib.store import Project\n"
                "with Project.find(sys.argv[2]).lock():\n"
                "    print('held', flush=True); time.sleep(5)\n")
        p = subprocess.Popen([sys.executable, "-c", code, os.path.dirname(KEEL), self.root],
                             stdout=subprocess.PIPE, text=True, env=CLEAN_ENV)
        assert p.stdout is not None
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        self.assertEqual(p.stdout.readline().strip(), "held")
        for args in (("check",), ("check", "--staged")):
            rc, _, err = run_keel(self.root, *args)
            self.assertEqual(rc, 3, args)
            self.assertIn("拿不到 .keel/lock", err)
        rc, out, _ = run_keel(self.root, "event", "post", "--kind", "shell")
        reason = json.loads(out)["message"]
        self.assertIn("K3", reason)
        self.assertNotIn("K1 `", reason)
        self.assertIn(gates.SKIP_K12, reason)
        p.kill()
        p.wait()
        rc, _, err = run_keel(self.root, "check")
        self.assertIn("K1 `", err)

    # state accept
    def test_accept_needs_tty(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        p = subprocess.run([sys.executable, KEEL, "--root", self.root, "state", "accept"], capture_output=True,
                           text=True, env=CLEAN_ENV, start_new_session=True, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 3)
        self.assertIn("另开一个终端", p.stderr)
        self.assertIn(".keel/bin/keel state accept", p.stderr)

    def test_accept_success_and_refusal(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks")[0], 0)
        rel = "docs/devdocs/state/tasks/T-1.json"
        self.write(rel, '{"id": "T-1", "hand": true}\n')
        self.assertTrue(store.integrity_violations(self.p))
        with mock.patch("keellib.gates.read_tty", return_value="no"):
            self.assertEqual(keel.main(["--root", self.root, "state", "accept"]), 1)
        self.assertTrue(store.integrity_violations(self.p))
        with mock.patch("keellib.gates.read_tty", return_value="accept") as m:
            self.assertEqual(keel.main(["--root", self.root, "state", "accept"]), 0)
        self.assertIn(rel, m.call_args[0][0])
        self.assertEqual(store.integrity_violations(self.p), [])
        self.assertEqual(self.log()[-1]["result"], "accept")

    # report
    def test_report(self) -> None:
        for g, path in (("K3", "a.md"), ("K3", "b.md"), ("K3", "a.md"), ("K1", "s.json")):
            gates.log_hit(self.p, g, "block", "block", "cli", "check", path, "d")
        rc, out, _ = run_keel(self.root, "gate", "report")
        self.assertEqual(rc, 0)
        self.assertIn("K3 2（共命中 3 次）", out)
        self.assertIn("K1 1（共命中 1 次）", out)
        self.assertIn("每卡派生数", out)
        rc, out, _ = run_keel(self.root, "gate", "report", "--since", "2999-01-01")
        self.assertNotIn("K3", out.split("每卡派生数")[0])

    # fix round 1
    def test_read_tty_on_real_pty(self) -> None:
        pid, fd = pty.fork()
        if pid == 0:
            try:
                got = gates.read_tty("确认：")
            except BaseException:
                os._exit(7)
            os._exit(0 if got == "accept" else 5)
        deadline = time.monotonic() + 10
        buf = b""
        sent = False
        status = None
        while status is None and time.monotonic() < deadline:
            if select.select([fd], [], [], 0.1)[0]:
                try:
                    buf += os.read(fd, 1024)  # 要持续排空，否则 child 退出会卡在未读输出上
                except OSError:  # EIO：child 已退出（Linux）
                    pass
            if not sent and "确认".encode() in buf:  # 等提示出现再输入，避免输入被 tty 初始化冲掉
                os.write(fd, b"accept\n")
                sent = True
            done, st = os.waitpid(pid, os.WNOHANG)
            status = st if done else None
        os.close(fd)
        if status is None:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
            self.fail("read_tty 在 pty 上 10 秒内没有返回")
        self.assertEqual(status, 0)

    def test_forged_gates_json_ignored(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(self.main_accept("gate", "set", "K3", "warn", "--reason", "x"), 0)
        self.write(gates.GATES_REL, json.dumps({"K1": {"level": "off"}}))
        self.assertEqual(gates.levels(self.p)["K1"], "block")
        rc, _, err = run_keel(self.root, "check")
        self.assertEqual(rc, 1)
        self.assertIn("K1", err)

    def test_symlinked_log_refused(self) -> None:
        outside = os.path.join(self._t.name + "-out.txt")
        self.addCleanup(lambda: os.path.exists(outside) and os.remove(outside))
        with open(outside, "w") as f:
            f.write("keep\n")
        os.makedirs(os.path.join(self.root, ".keel"))
        os.symlink(outside, os.path.join(self.root, gates.LOG_REL))
        self.write(TASKS, "新" * 501 + "\n")
        rc, _, err = run_keel(self.root, "check")
        self.assertEqual(rc, 1)  # 日志写不了也照常拦（日志只是尽力而为）
        self.assertIn("未能写入", err)
        with open(outside) as f:
            self.assertEqual(f.read(), "keep\n")

    def test_lowering_needs_human(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        p = self.notty("gate", "set", "K1", "off", "--reason", "x")
        self.assertEqual(p.returncode, 3)
        self.assertIn("另开一个终端", p.stderr)
        self.assertIn(".keel/bin/keel gate set", p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.root, gates.GATES_REL)))
        self.assertEqual(self.main_accept("gate", "set", "K1", "off", "--reason", "x", answer="no"), 1)
        self.assertEqual(self.main_accept("gate", "set", "K1", "off", "--reason", "x"), 0)
        self.assertEqual(gates.levels(self.p)["K1"], "off")
        self.assertEqual(self.notty("gate", "set", "K1", "warn", "--reason", "x").returncode, 0)  # 抬高不需 tty
        self.assertEqual(gates.levels(self.p)["K1"], "warn")
        self.assertEqual(self.notty("gate", "set", "K1", "warn", "--reason", "y").returncode, 0)  # 同档

    def test_accept_state_changed_during_prompt(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks")[0], 0)
        rel = "docs/devdocs/state/tasks/T-1.json"
        self.write(rel, '{"id": "T-1", "hand": 1}\n')

        def sneaky(_prompt: str) -> str:
            self.write(rel, '{"id": "T-1", "hand": 2}\n')
            return "accept"
        with mock.patch("keellib.gates.read_tty", side_effect=sneaky):
            self.assertEqual(keel.main(["--root", self.root, "state", "accept"]), 1)
        self.assertTrue(store.integrity_violations(self.p))

    def test_root_subdir(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks")[0], 0)
        rel = "docs/devdocs/state/tasks/T-1.json"
        self.write(rel, '{"id": "T-1", "hand": true}\n')
        git(self.root, "add", rel)
        rc, _, err = run_keel(os.path.join(self.root, "docs"), "check", "--staged")
        self.assertEqual(rc, 1)
        self.assertIn("K1", err)

    def test_report_counts_distinct_findings(self) -> None:
        for _ in range(5):
            gates.log_hit(self.p, "K3", "block", "block", "claude", "Bash", "a.md", "同一条")
        rc, out, _ = run_keel(self.root, "gate", "report")
        self.assertEqual(rc, 0)
        self.assertIn("K3 1（共命中 5 次）  a.md", out)

    def test_report_skips_malformed_lines(self) -> None:
        gates.log_hit(self.p, "K3", "block", "block", "cli", "check", "a.md", "d")
        with open(os.path.join(self.root, gates.LOG_REL), "a") as f:
            f.write("garbage\n{\"x\": 1}\n")
        rc, out, _ = run_keel(self.root, "gate", "report")
        self.assertEqual(rc, 0)
        self.assertRegex(out, r"K3\s+1")


if __name__ == "__main__":
    unittest.main()
