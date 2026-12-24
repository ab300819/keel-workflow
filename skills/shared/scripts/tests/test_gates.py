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

from helpers import (
    CLEAN_ENV,
    KEEL,
    add_card,
    add_record,
    dangling_merge,
    git,
    make_guarded,
    make_project,
    new_requirements,
    run_keel,
    start_requirement,
    try_git,
)
import keel  # noqa: E402  须在 helpers 把 scripts 加进 sys.path 之后
from keellib import gates, records, store

DESIGN = "docs/devdocs/02-system-design.md"
PLAIN = "docs/devdocs/patterns/verify-blindspots.md"  # 自由格式，不查骨架，只受体积门管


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

    # K4
    def k4(self, rel: str, size: int) -> list:
        return [(f.gate, f.level) for f in gates.check_k4(self.p, rel, b"a" * size)]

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
        self.assertEqual(run_keel(self.root, "check", "--paths", rel, "--paths", "docs/devdocs/00-baseline.md")[0], 1)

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
        rel = "docs/devdocs/archive/04-dev-tasks-archive.md"
        self.assertEqual(self.k4(rel, 50000), [("K4", "warn")])
        self.write(rel, ("a" * 99 + "\n") * 500)  # 50000 字节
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
        rel = PLAIN
        start_requirement(self.root)
        self.write(rel, "a" * 30000)  # warn 区：默认配置 rc=0
        self.assertEqual(run_keel(self.root, "check", "--paths", rel)[0], 0)
        self.write(rel, "a" * 40000)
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
        main, split = "docs/devdocs/02-system-design.md", "docs/devdocs/02-system-design-api.md"
        self.write(main, "# 主\n")
        self.commit()
        self.write(split, "x\n")
        self.write(main, "# 主\n02-system-design-api.md\n")  # 工作区已加索引，未暂存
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

    # K8 与项目级记录校验：钩子和 git 都真跑
    def guarded(self) -> None:
        self.root = make_guarded(os.path.join(self._t.name, "g"))
        self.p = store.Project(self.root)

    def requirement_branch(self) -> None:
        git(self.root, "checkout", "-q", "-b", "feat/x")
        self.assertEqual(run_keel(self.root, "req", "start", "--title", "需求")[0], 0)
        new_requirements(self.root)
        self.commit()
        git(self.root, "checkout", "-q", "main")

    def test_k8_blocks_commit_and_both_merge_forms(self) -> None:
        self.guarded()
        self.requirement_branch()
        head = git(self.root, "rev-parse", "HEAD")
        for form in ("可快进", "普通"):
            with self.subTest(form=form):
                p = try_git(self.root, "merge", "feat/x")
                self.assertNotEqual(p.returncode, 0, p.stdout)
                self.assertIn("K8 `docs/devdocs/01-requirements.md`", p.stderr)
                self.assertIn("K8 `docs/devdocs/state/meta.json`", p.stderr)
                p = try_git(self.root, "commit", "-qm", "接着提交这次合并")
                self.assertEqual(p.returncode, 1)
                self.assertIn("K8", p.stderr)
                git(self.root, "merge", "--abort")
                self.assertEqual(git(self.root, "rev-parse", "HEAD"), head)
                self.assertEqual(git(self.root, "status", "--porcelain"), "")
            git(self.root, "commit", "-q", "--allow-empty", "-m", "main 前进")
            head = git(self.root, "rev-parse", "HEAD")
        self.write("docs/devdocs/01-requirements.md", "# 需求\n")
        git(self.root, "add", "-A")
        p = try_git(self.root, "commit", "-qm", "x")
        self.assertEqual(p.returncode, 1)
        self.assertIn("K8", p.stderr)
        git(self.root, "tag", "main")  # 同名 tag 不影响分支判断
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 1)

    def test_k8_allows_deletion_and_unmanaged(self) -> None:
        rel = "docs/devdocs/01-requirements.md"
        self.write(rel, "# 需求\n")  # 未受管的项目不查
        git(self.root, "add", "-A")
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 0)
        self.guarded()
        self.write(rel, "# 需求\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "误提交", "--no-verify")
        self.write(rel, "# 改\n")
        git(self.root, "add", "-A")
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 1)
        git(self.root, "rm", "-qf", rel)
        self.commit()

    def test_k8_survives_config_removed_in_same_commit(self) -> None:
        self.guarded()
        git(self.root, "rm", "-q", store.RECORDS_META)
        self.write("docs/devdocs/01-requirements.md", "# 需求\n")
        git(self.root, "add", "-A")
        rc, _, err = run_keel(self.root, "check", "--staged")
        self.assertEqual(rc, 1)
        self.assertIn("K8", err)

    def test_k8_lists_only_first_files(self) -> None:
        self.guarded()
        for n in range(8):
            self.write(f"docs/devdocs/audit/T-{n}/a.txt", "x")
        git(self.root, "add", "-A")
        rc, _, err = run_keel(self.root, "check", "--staged")
        self.assertEqual(rc, 1)
        self.assertEqual(err.count("K8 `"), gates.K8_SHOWN + 1)
        self.assertIn("另有 3 个需求级文件", err)

    def test_dangling_adr_after_merge_blocked(self) -> None:
        self.guarded()
        old = dangling_merge(self.root, conflict=False)
        p = try_git(self.root, "merge", "feat/x")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(f"{old} 不存在", p.stderr)
        self.assertIn("git merge --abort", p.stderr)

    def test_merge_checks_references_in_docs(self) -> None:
        """一边删记录、一边在文档里引用它：各自合法，哪边先合入都要拦；历史档案不查。"""
        doc, history = "docs/devdocs/patterns/retry.md", "docs/devdocs/archive/old.md"
        for order in (("feat/gone", "feat/cite"), ("feat/cite", "feat/gone")):
            with self.subTest(order), tempfile.TemporaryDirectory() as tmp:
                self.root = make_guarded(tmp)
                old = add_record(self.root, "adr", "old-way")
                self.commit()
                git(self.root, "checkout", "-q", "-b", "feat/gone")
                self.assertEqual(run_keel(self.root, "rm", old)[0], 0)
                self.commit()
                git(self.root, "checkout", "-q", "-b", "feat/cite", "main")
                self.write(history, f"当时按 {old} 做\n")
                self.commit()
                git(self.root, "branch", "feat/history")
                self.write(doc, f"经验\n\n依据 {old}\n")
                self.commit()
                git(self.root, "checkout", "-q", "main")
                git(self.root, "merge", "-q", "--no-edit", order[0])
                p = try_git(self.root, "merge", "--no-edit", order[1])
                self.assertNotEqual(p.returncode, 0)
                self.assertIn(f"K7 `{doc}`", p.stderr)
                self.assertIn(old, p.stderr)
                self.assertNotIn(history, p.stderr)
                git(self.root, "merge", "--abort")
                if order[0] == "feat/gone":
                    git(self.root, "merge", "-q", "--no-edit", "feat/history")

    def test_dangling_adr_plain_commit(self) -> None:
        self.guarded()
        old = dangling_merge(self.root, conflict=True)
        self.assertIn("CONFLICT", try_git(self.root, "merge", "feat/x").stdout)
        self.write("app.txt", "merged")
        git(self.root, "add", "-A")
        p = try_git(self.root, "commit", "-qm", "merge")
        self.assertEqual(p.returncode, 1)
        self.assertIn(f"{old} 不存在", p.stderr)
        self.assertNotIn("K1", p.stderr)

    def test_validate_dir_sources(self) -> None:
        self.guarded()
        old = add_record(self.root, "adr", "old-way")
        add_record(self.root, "adr", "older-way", status="已取代", superseded_by=old)
        self.commit()
        rel = f"docs/devdocs/records/adr/{old}.json"
        os.remove(os.path.join(self.root, rel))
        self.assertEqual(records.validate_dir(self.p, store.RECORDS_REL, "index"), [])
        self.assertIn(f"{old} 不存在", "".join(records.validate_dir(self.p, store.RECORDS_REL, "worktree")))
        self.write(rel, "<<<<<<< HEAD\n")
        git(self.root, "add", "-A")
        git(self.root, "checkout", "-q", "HEAD", "--", "docs/devdocs/records/meta.json")
        self.assertIn(rel, "".join(records.validate_dir(self.p, store.RECORDS_REL, "index")))

    def test_half_written_batch_blocked_on_commit(self) -> None:
        """成组写入中途被强杀：记录本身是工具写的，K1 看不出，提交时报悬空引用。"""
        start_requirement(self.root)
        self.assertEqual(run_keel(self.root, "git-hook", "install")[0], 0)
        code, out, err = run_keel(self.root, "add", "goal", stdin='{"title": "目标", "priority": "P0"}')
        self.assertEqual(code, 0, err)
        self.commit()
        req = {"kind": "req", "goal": out.strip(), "type": "非功能", "title": "响应快", "ref": "@r"}
        ac = {"kind": "ac", "req": "@r", "subject": "系统", "response": "在一秒内返回", "verify": "压测"}
        code, out, err = run_keel(self.root, "add", stdin=json.dumps([req, ac]))
        self.assertEqual(code, 0, err)
        rid, aid = out.split()
        with self.p.lock():  # 模拟只写了 AC 就断掉
            store.remove(self.p, f"docs/devdocs/state/reqs/{rid}.json")
        self.assertEqual(store.integrity_violations(self.p), [])
        self.assertEqual(run_keel(self.root, "list", "ac")[0], 0)
        git(self.root, "add", "-A")
        p = try_git(self.root, "commit", "-qm", "c")
        self.assertEqual(p.returncode, 1)
        self.assertIn(f"{aid} `req`：{rid} 不存在", p.stderr)
        self.assertEqual(run_keel(self.root, "rm", aid)[0], 0)
        self.commit()

    def test_dangling_task_dependency_blocked_on_commit(self) -> None:
        start_requirement(self.root)
        add_card(self.root)
        add_card(self.root, refs=["AC-1"], depends_on=["T-1"])
        git(self.root, "add", "-A")
        self.assertEqual(run_keel(self.root, "check", "--staged")[0], 0)
        with self.p.lock():
            store.remove(self.p, "docs/devdocs/state/tasks/T-1.json")
        git(self.root, "add", "-A")
        rc, _, err = run_keel(self.root, "check", "--staged")
        self.assertEqual(rc, 1)
        self.assertIn("T-2 `depends_on`：T-1 不存在", err)

    def test_normal_merge_with_new_records_passes(self) -> None:
        self.guarded()
        wt = os.path.join(os.path.realpath(self._t.name), "wt")  # 另一个工作树里登记：主检出的 manifest 不认识这些记录
        git(self.root, "worktree", "add", "-q", "-b", "feat/x", wt)
        add_record(wt, "bug", "login-500")
        add_record(wt, "adr", "use-queue")
        git(wt, "add", "docs")
        git(wt, "commit", "-qm", "c")
        p = try_git(self.root, "merge", "feat/x")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, "")
        self.assertEqual(len(git(self.root, "log", "-1", "--format=%P").split()), 2)  # 一定产生合并提交
        self.assertEqual(run_keel(self.root, "check"), (0, "", ""))

    # 档位与 CLI
    def test_gate_set_and_levels(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(run_keel(self.root, "gate", "set", "K5", "off", "--reason", "x")[0], 2)
        self.assertEqual(run_keel(self.root, "gate", "set", "K4", "bogus", "--reason", "x")[0], 2)
        self.assertEqual(self.main_accept("gate", "set", "K4", "warn", "--reason", "x"), 0)
        self.assertEqual(gates.levels(self.p)["K4"], "warn")
        self.assertEqual(gates.levels(self.p)["K1"], "block")
        self.write(PLAIN, "a" * 40000)
        rc, _, err = run_keel(self.root, "check", "--paths", PLAIN)
        self.assertEqual(rc, 0)
        self.assertIn("K4", err)
        self.assertEqual([e["result"] for e in self.log()], ["gate-set", "warn"])
        self.assertEqual(self.log()[1]["client"], "cli")

    def test_check_blocks_by_default_and_off_skips(self) -> None:
        self.write(DESIGN, "a" * 40000)
        rc, _, err = run_keel(self.root, "check")  # 未迁移项目也跑 K4
        self.assertEqual(rc, 1)
        self.assertIn("拆分形态", err)
        self.assertEqual(self.log()[0]["result"], "block")
        blocks, warns = gates.apply_levels(self.p, [], "cli", "check")
        self.assertEqual((blocks, warns), ([], []))

    def test_check_staged_state_file(self) -> None:
        start_requirement(self.root)
        add_card(self.root)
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
        self.assertEqual(self.main_accept("gate", "set", "K4", "warn", "--reason", "x"), 0)
        for n in range(20):
            self.write(f"docs/devdocs/patterns/p{n}.md", "a" * 40000)
        with mock.patch.object(store, "integrity_violations", wraps=store.integrity_violations) as m:
            findings, _ = gates.collect(self.p, None)
            _, warns = gates.apply_levels(self.p, findings, "cli", "check")
        self.assertEqual(len(warns), 20)
        self.assertEqual(m.call_count, 2)  # collect 的 K1/K2 一次 + 档位一次

    def test_check_skips_k1k2_while_writer_holds_lock(self) -> None:
        """M3：写方持锁时，Post 1 秒拿不到共享锁就跳过 K1/K2 并说明（K4 照常）；check / pre-commit 退出码 3。"""
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.write("docs/devdocs/state/tasks/T-1.json", "{}\n")
        self.write(DESIGN, "a" * 40000)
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
        self.assertIn("K4", reason)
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
        start_requirement(self.root)
        add_card(self.root)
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

    def test_accept_covers_deletion(self) -> None:
        """人确认过的删除不再报；工具删了还没提交的登记，不因接受别的改动而丢。"""
        start_requirement(self.root)
        for _ in range(2):
            self.assertEqual(run_keel(self.root, "add", "goal", stdin='{"title": "x", "priority": "P0"}')[0], 0)
        self.commit()
        self.assertEqual(run_keel(self.root, "rm", "F-1")[0], 0)
        os.remove(os.path.join(self.root, "docs/devdocs/state/goals/F-2.json"))
        self.assertEqual(store.integrity_violations(self.p), ["docs/devdocs/state/goals/F-2.json"])
        self.assertEqual(self.main_accept("state", "accept"), 0)
        self.assertEqual(store.integrity_violations(self.p), [])

    # report
    def test_report(self) -> None:
        for g, path in (("K4", "a.md"), ("K4", "b.md"), ("K4", "a.md"), ("K1", "s.json")):
            gates.log_hit(self.p, g, "block", "block", "cli", "check", path, "d")
        rc, out, _ = run_keel(self.root, "gate", "report")
        self.assertEqual(rc, 0)
        self.assertIn("K4 2（共命中 3 次）", out)
        self.assertIn("K1 1（共命中 1 次）", out)
        self.assertIn("每卡派生数", out)
        rc, out, err = run_keel(self.root, "gate", "report", "--since", "2999-01-01")
        self.assertEqual((rc, out.strip()), (0, "每卡派生数"), err)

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
        self.assertEqual(self.main_accept("gate", "set", "K4", "warn", "--reason", "x"), 0)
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
        self.write(DESIGN, "a" * 40000)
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
        start_requirement(self.root)
        add_card(self.root)
        rel = "docs/devdocs/state/tasks/T-1.json"
        self.write(rel, '{"id": "T-1", "hand": 1}\n')

        def sneaky(_prompt: str) -> str:
            self.write(rel, '{"id": "T-1", "hand": 2}\n')
            return "accept"
        with mock.patch("keellib.gates.read_tty", side_effect=sneaky):
            self.assertEqual(keel.main(["--root", self.root, "state", "accept"]), 1)
        self.assertTrue(store.integrity_violations(self.p))

    def test_root_subdir(self) -> None:
        start_requirement(self.root)
        add_card(self.root)
        rel = "docs/devdocs/state/tasks/T-1.json"
        self.write(rel, '{"id": "T-1", "hand": true}\n')
        git(self.root, "add", rel)
        rc, _, err = run_keel(os.path.join(self.root, "docs"), "check", "--staged")
        self.assertEqual(rc, 1)
        self.assertIn("K1", err)

    def test_report_counts_distinct_findings(self) -> None:
        for _ in range(5):
            gates.log_hit(self.p, "K4", "block", "block", "claude", "Bash", "a.md", "同一条")
        rc, out, _ = run_keel(self.root, "gate", "report")
        self.assertEqual(rc, 0)
        self.assertIn("K4 1（共命中 5 次）  a.md", out)

    def test_report_skips_malformed_lines(self) -> None:
        gates.log_hit(self.p, "K4", "block", "block", "cli", "check", "a.md", "d")
        with open(os.path.join(self.root, gates.LOG_REL), "a") as f:
            f.write("garbage\n{\"x\": 1}\n")
        rc, out, _ = run_keel(self.root, "gate", "report")
        self.assertEqual(rc, 0)
        self.assertRegex(out, r"K4\s+1")


if __name__ == "__main__":
    unittest.main()
