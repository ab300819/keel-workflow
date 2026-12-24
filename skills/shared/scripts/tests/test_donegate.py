import json
import os
import subprocess
import tempfile
import unittest

import helpers
from helpers import add_card, make_project, run_keel, start_requirement
from keellib import donegate, store, tasks
from keellib.common import dump

PENDING = ("--status", "review_pending")


class DoneGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(self._t.name)
        start_requirement(self.root)

    def add(self, profile: str = "fast") -> None:
        add_card(self.root, review_profile=profile)

    def make_commit(self, files: "dict[str, str | None]", repo: str = "") -> str:
        d = os.path.join(self.root, repo)
        for name, text in files.items():
            p = os.path.join(d, name)
            if text is None:
                os.remove(p)
            else:
                with open(p, "w", encoding="utf-8") as f:
                    f.write(text)
        helpers.git(d, "add", "--", *files)
        helpers.git(d, "commit", "-qm", "c")
        return subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True,
                              env=helpers.CLEAN_ENV, check=True).stdout.strip()

    def reg(self, sha: str, test: bool = False, repo: str = "app") -> None:
        extra = ("--kind", "test") if test else ()
        self.assertEqual(run_keel(self.root, "task", "commit", "T-1", f"{repo}@{sha}", "--note", "n", *extra)[0], 0)

    def record(self) -> None:
        rel = "docs/devdocs/audit/T-1/"
        os.makedirs(os.path.join(self.root, rel))
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--record", rel)[0], 0)

    def raw(self) -> bytes:
        with open(os.path.join(self.root, tasks.TASKS_REL, "T-1.json"), "rb") as f:
            return f.read()

    def assert_rejected(self, args: "tuple[str, ...]", needle: str) -> None:
        before = self.raw()
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *args)
        self.assertEqual(rc, 1, err)
        self.assertIn(needle, err)
        self.assertEqual(self.raw(), before)

    def test_behavior_card_without_test_rejected(self) -> None:
        self.add()
        self.reg("abcdef1")
        self.assert_rejected(("--status", "已完成"), "--test-exempt-reason")

    def test_exempt_reason_allows_code_only(self) -> None:
        self.add()
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}))
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--test-exempt-reason", "纯配置", "--status", "已完成")
        self.assertEqual(rc, 0, err)

    def test_exploration_mode_allows_code_only(self) -> None:
        self.add()
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}))
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--exploration-mode", "true", "--status", "已完成")
        self.assertEqual(rc, 0, err)

    def test_blank_exempt_reason_rejected(self) -> None:
        self.add()
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}))
        self.assert_rejected(("--test-exempt-reason", "   ", "--status", "已完成"), "没有登记测试提交")

    def test_exempt_still_checks_unresolvable_sha(self) -> None:
        self.add()
        self.reg("a" * 40)
        self.assert_rejected(("--test-exempt-reason", "纯配置", "--status", "已完成"), "解析不到")

    def test_unresolvable_sha_hint_gives_recovery(self) -> None:
        self.add()
        self.reg("a" * 40)
        self.assert_rejected(("--test-exempt-reason", "纯配置", "--status", "已完成"), "keel state accept")

    def test_exempt_still_checks_merged(self) -> None:
        self.add()
        helpers.git(self.root, "checkout", "-q", "-b", "side")
        c = self.make_commit({"cfg.yml": "a: 1\n"})
        helpers.git(self.root, "checkout", "-q", "feat/x")
        self.reg(c)
        self.assert_rejected(("--test-exempt-reason", "纯配置", "--status", "已完成"), "代码还没合入")

    def test_rewritten_and_landed_sha_gives_recovery(self) -> None:
        self.add()
        helpers.git(self.root, "checkout", "-q", "-b", "side")
        c = self.make_commit({"cfg.yml": "a: 1\n"})
        helpers.git(self.root, "checkout", "-q", "feat/x")
        helpers.git(self.root, "merge", "-q", "--squash", "side")
        helpers.git(self.root, "commit", "-qm", "squashed")  # 落地 sha 已换，旧 sha 仍可解析
        self.reg(c)
        self.assert_rejected(("--test-exempt-reason", "纯配置", "--status", "已完成"), "keel state accept")

    def test_diff_group_stops_on_unreadable_task_file(self) -> None:
        add_card(self.root)
        self.reg(self.make_commit({"a.py": "A = 1\n"}))
        with open(os.path.join(self.root, tasks.TASKS_REL, "T-2.json"), "w", encoding="utf-8") as f:
            f.write("{broken")
        rc, _, err = run_keel(self.root, "task", "diff", "F-1")
        self.assertEqual(rc, 1)
        self.assertIn("T-2.json", err)

    def test_diff_group_skips_move_cards(self) -> None:
        refs = None
        for prof in ("guarded", "move"):
            add_card(self.root, refs=refs, review_profile=prof)
            refs = ["AC-1"]
        a = self.make_commit({"a.py": "A = 1\n"})
        m = self.make_commit({"m.py": "M = 1\n"})
        self.assertEqual(run_keel(self.root, "task", "commit", "T-1", f"app@{a}", "--note", "n")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "commit", "T-2", f"app@{m}", "--note", "n")[0], 0)
        out = run_keel(self.root, "task", "diff", "F-1")[1]
        self.assertIn(f"### app@{a} T-1", out)
        self.assertNotIn(m, out)

    def test_no_commits_rejected(self) -> None:
        self.add()
        self.assert_rejected(("--status", "已完成"), "没有登记测试提交")

    def test_test_commit_without_code_rejected(self) -> None:
        self.add()
        self.reg(self.make_commit({"test_a.py": "assert f() == 1\n"}), test=True)
        self.record()
        self.assert_rejected(("--status", "已完成"), "没有代码提交")

    def test_diff_group_excludes_other_group(self) -> None:
        for refs in (None, None, ["AC-1"]):
            add_card(self.root, refs=refs)
        a = self.make_commit({"test_a.py": "assert f() == 1\n"})
        b = self.make_commit({"b.py": "B = 1\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        d = self.make_commit({"d.py": "D = 1\n"})
        for tid, sha, extra in (("T-1", a, ("--kind", "test")), ("T-2", b, ()), ("T-1", c, ()), ("T-3", d, ())):
            rc, _, err = run_keel(self.root, "task", "commit", tid, f"app@{sha}", "--note", "n", *extra)
            self.assertEqual(rc, 0, err)
        rc, out, err = run_keel(self.root, "task", "diff", "F-1")
        self.assertEqual(rc, 0, err)
        heads = [ln for ln in out.splitlines() if ln.startswith("### ")]
        self.assertEqual(heads, [f"### app@{a} T-1", f"### app@{c} T-1", f"### app@{d} T-3"])
        self.assertIn("B = 1", run_keel(self.root, "task", "diff", "F-2")[1])
        self.assertNotIn("B = 1", out)

    def test_diff_group_includes_cancelled_cards(self) -> None:
        for refs in (None, ["AC-1"]):
            add_card(self.root, refs=refs)
        a = self.make_commit({"a.py": "A = 1\n"})
        b = self.make_commit({"b.py": "B = 1\n"})
        for tid, sha in (("T-1", a), ("T-2", b)):
            self.assertEqual(run_keel(self.root, "task", "commit", tid, f"app@{sha}", "--note", "n")[0], 0)
        path = os.path.join(self.root, tasks.TASKS_REL, "T-2.json")
        with open(path, encoding="utf-8") as f:
            t = json.load(f)
        t["status"] = "已取消"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False, indent=2)
        heads = [ln for ln in run_keel(self.root, "task", "diff", "F-1")[1].splitlines() if ln.startswith("### ")]
        self.assertEqual(heads, [f"### app@{a} T-1", f"### app@{b} T-2"])

    def test_diff_group_skips_lost_commit_of_cancelled_card(self) -> None:
        for refs in (None, ["AC-1"]):
            add_card(self.root, refs=refs)
        a, lost = self.make_commit({"a.py": "A = 1\n"}), "a" * 40
        for tid, sha in (("T-1", a), ("T-2", lost)):
            self.assertEqual(run_keel(self.root, "task", "commit", tid, f"app@{sha}", "--note", "n")[0], 0)
        rc, _, err = run_keel(self.root, "task", "diff", "F-1")
        self.assertEqual((rc, lost in err), (1, True))
        self.assertEqual(run_keel(self.root, "task", "set", "T-2", "--status", "已取消", "--cancel-reason", "不做了")[0], 0)
        rc, out, err = run_keel(self.root, "task", "diff", "F-1")
        self.assertEqual(rc, 0, err)
        self.assertIn(f"### app@{a} T-1", out)
        self.assertIn(f"# 跳过 app@{lost} T-2", out)

    def test_diff_group_unknown(self) -> None:
        rc, _, err = run_keel(self.root, "task", "diff", "F-999")
        self.assertEqual(rc, 1)
        self.assertIn("没有任务", err)

    def test_test_before_code_passes(self) -> None:
        self.add()
        t = self.make_commit({"test_a.py": "assert f() == 1\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        self.reg(t, test=True)
        self.reg(c)
        self.record()
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    def test_code_without_prior_test_rejected(self) -> None:
        self.add()
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        t = self.make_commit({"test_a.py": "assert f() == 1\n"})
        self.reg(t, test=True)
        self.reg(c)
        self.record()
        self.assert_rejected(PENDING, "之前没有测试提交")

    def test_test_modified_after_freeze_rejected(self) -> None:
        self.add()
        t = self.make_commit({"test_a.py": "assert f() == 1\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n", "test_a.py": "assert f() == 2\n"})
        self.reg(t, test=True)
        self.reg(c)
        self.record()
        self.assert_rejected(PENDING, "之后改了测试")

    def _merge_main(self, ours: str, theirs: str, evil: str = "", merged: str = "main") -> None:
        """测试提交之后合并主分支，主分支也改了同一个测试文件；evil：合并提交里另外写进去的内容。"""
        lines = [f"assert {i}\n" for i in range(1, 12)]
        self.make_commit({"test_a.py": "".join(lines)})
        helpers.git(self.root, "checkout", "-q", "main")
        helpers.git(self.root, "merge", "-q", "--ff-only", "feat/x")
        helpers.git(self.root, "checkout", "-q", "feat/x")
        self.add()
        t = self.make_commit({"test_a.py": "".join([ours, *lines[1:]])})
        helpers.git(self.root, "checkout", "-q", *([] if merged == "main" else ["-b"]), merged, *([] if merged == "main" else ["main"]))
        self.make_commit({"test_a.py": "".join([*lines[:-1], theirs])})
        helpers.git(self.root, "checkout", "-q", "feat/x")
        helpers.git(self.root, "merge", "-q", "--no-commit", merged)
        if evil:
            with open(os.path.join(self.root, "test_a.py"), "w", encoding="utf-8") as f:
                f.write(evil)
            helpers.git(self.root, "add", "test_a.py")
        helpers.git(self.root, "commit", "-qm", "merge")
        c = self.make_commit({"a.py": "x = 1\n"})
        self.reg(t, test=True)
        self.reg(c)
        self.record()

    def test_main_changing_same_test_file_is_not_a_freeze_violation(self) -> None:
        self._merge_main("assert f()\n", "assert g()\n")
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    def test_freeze_uses_configured_main_branch(self) -> None:
        """origin/HEAD 指着别的分支时，仍以项目配置的主分支为准。"""
        self._merge_main("assert f()\n", "assert g()\n", merged="dev")
        helpers.git(self.root, "update-ref", "refs/remotes/origin/dev", "dev")
        helpers.git(self.root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/dev")
        self.assert_rejected(PENDING, "之后改了测试")

    def test_edit_hidden_in_merge_commit_rejected(self) -> None:
        self._merge_main("assert f()\n", "assert g()\n", evil="assert True\n")
        self.assert_rejected(PENDING, "之后改了测试")

    def test_guarded_done_needs_ext_review(self) -> None:
        self.add("guarded")
        done = ("--test-exempt-reason", "纯配置", "--status", "已完成")
        self.assert_rejected(done, "--ext-review-state")
        self.assert_rejected((*done, "--ext-review-state", "EXT_BLOCKED"), "没有通过")
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", *done, "--ext-review-state", "EXT_REVIEWED")[0], 0)
        self.assert_rejected(("--ext-review-state", ""), "--ext-review-state")  # 做完之后也不能清掉
        self.assert_rejected(("--test-exempt-reason", ""), "没有登记测试提交")

    def test_squashed_rejected(self) -> None:
        self.add()
        s = self.make_commit({"test_a.py": "assert f() == 1\n", "a.py": "def f():\n    return 1\n"})
        self.reg(s, test=True)
        self.reg(s)
        self.record()
        self.assert_rejected(PENDING, "之前没有测试提交")

    def test_mixed_short_long_squash_rejected(self) -> None:
        self.add()
        s = self.make_commit({"test_a.py": "assert f() == 1\n", "a.py": "def f():\n    return 1\n"})
        self.reg(s[:7], test=True)
        self.reg(s)
        self.record()
        self.assert_rejected(PENDING, "之前没有测试提交")

    def _freeze_case(self, name: str) -> None:
        self.add()
        helpers.git(self.root, "config", "core.quotepath", "true")  # 默认值；本机全局配置可能关了它
        t = self.make_commit({name: "assert f() == 1\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n", name: "assert f() == 2\n"})
        self.reg(t, test=True)
        self.reg(c)
        self.record()
        self.assert_rejected(PENDING, "之后改了测试")

    def test_freeze_with_space_in_name(self) -> None:
        self._freeze_case("test_a x.py")  # 按空白切分会得到 x.py，避开 a.py

    def test_freeze_with_non_ascii_name(self) -> None:
        self._freeze_case("测试_test.py")

    def test_later_test_commit_may_edit_earlier_test(self) -> None:
        self.add()
        t1 = self.make_commit({"test_a.py": "assert f() == 1\n"})
        t2 = self.make_commit({"test_a.py": "assert f() == 1\nassert f() > 0\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        self.reg(t1, test=True)
        self.reg(t2, test=True)
        self.reg(c)
        self.record()
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    def _run(self, plan: "list[tuple[str, bool]]") -> "tuple[int, str]":
        self.record()
        for sha, test in plan:
            self.reg(sha, test=test)
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        return rc, err

    def test_skeleton_in_test_commit_not_frozen(self) -> None:
        self.add()
        t = self.make_commit({"test_a.py": "assert f() == 1\n", "a.py": "def f():\n    raise NotImplementedError\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        rc, err = self._run([(t, True), (c, False)])
        self.assertEqual(rc, 0, err)

    def test_test_file_beside_skeleton_still_frozen(self) -> None:
        self.add()
        t = self.make_commit({"test_a.py": "assert f() == 1\n", "a.py": "def f():\n    raise NotImplementedError\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n", "test_a.py": "assert f() == 2\n"})
        rc, err = self._run([(t, True), (c, False)])
        self.assertEqual(rc, 1)
        self.assertIn("之后改了测试", err)

    def test_test_commit_without_test_files_rejected(self) -> None:
        self.add()
        t = self.make_commit({"a.py": "def f():\n    raise NotImplementedError\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        rc, err = self._run([(t, True), (c, False)])
        self.assertEqual(rc, 1)
        self.assertIn(f"测试提交 {t} 里没有识别出测试文件（按路径规则）", err)

    def test_test_path_patterns(self) -> None:
        for p in ("tests/a.py", "src/__tests__/a.js", "spec/a.rb", "a/test/b.go", "test_a.py", "a_test.go",
                  "a.test.ts", "a.spec.ts", "FooTest.java", "FooTests.cs", "a_spec.rb"):
            self.assertTrue(donegate.is_test_path(p), p)
        for p in ("a.py", "src/testing.py", "latest.py", "contest/a.py"):
            self.assertFalse(donegate.is_test_path(p), p)

    def _weaken_plan(self) -> "list[tuple[str, bool]]":
        self.add()
        t1 = self.make_commit({"test_a.py": "assert f() == 1\n"})
        c1 = self.make_commit({"a.py": "def f():\n    return 2\n"})
        t2 = self.make_commit({"test_a.py": "assert f() == 2\n"})
        c2 = self.make_commit({"b.py": "x = 1\n"})
        return [(t1, True), (c1, False), (t2, True), (c2, False)]

    def test_test_edited_after_code_commit_rejected(self) -> None:
        rc, err = self._run(self._weaken_plan())
        self.assertEqual(rc, 1)
        self.assertIn("之后改了测试", err)

    def test_test_edited_after_code_commit_rejected_out_of_order(self) -> None:
        t1, c1, t2, c2 = self._weaken_plan()
        rc, err = self._run([t2, c2, c1, t1])
        self.assertEqual(rc, 1)
        self.assertIn("之后改了测试", err)

    def test_later_test_commit_edit_out_of_order_registration(self) -> None:
        self.add()
        t1 = self.make_commit({"test_a.py": "assert f() == 1\n"})
        t2 = self.make_commit({"test_a.py": "assert f() == 1\nassert f() > 0\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        rc, err = self._run([(c, False), (t2, True), (t1, True)])
        self.assertEqual(rc, 0, err)

    def test_root_commit_test_still_frozen(self) -> None:
        self.add()
        os.makedirs(os.path.join(self.root, "svc"))
        helpers.git(os.path.join(self.root, "svc"), "init", "-q", "-b", "feat/x")
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo="svc")
        c = self.make_commit({"a.py": "def f():\n    return 1\n", "test_a.py": "assert f() == 2\n"}, repo="svc")
        self.record()
        self.reg(t, test=True, repo="svc")
        self.reg(c, repo="svc")
        self.assert_rejected(PENDING, "之后改了测试")

    def test_merge_base_failure_is_git_error(self) -> None:
        from keellib.store import KeelError
        with self.assertRaises(KeelError) as cm:
            donegate._is_ancestor(self.root, "HEAD:docs", "HEAD")  # 树对象，merge-base 退出码 128
        self.assertIn("git merge-base", str(cm.exception))

    def test_record_outside_audit_rejected(self) -> None:
        self.add()
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        rel = os.path.relpath(os.path.realpath(other.name), self.root)  # ../../tmpXXX，真实存在
        for bad in (rel, "audit/T-1/", "docs/devdocs/audit/", "docs/devdocs/audit/../adr/", os.path.join(self.root, "docs/devdocs/audit/T-1")):
            with self.subTest(record=bad):
                self.assert_rejected(("--record", bad), "docs/devdocs/audit/<id>/")

    def test_record_stored_normalized(self) -> None:
        self.add()
        for given in ("./docs/devdocs/audit/T-1/", "docs//devdocs/./audit/T-1/"):
            with self.subTest(record=given):
                self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--record", given)[0], 0)
                self.assertEqual(json.loads(self.raw())["record"], "docs/devdocs/audit/T-1/")

    def test_missing_record_rejected(self) -> None:
        self.add()
        t = self.make_commit({"test_a.py": "assert f() == 1\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        self.reg(t, test=True)
        self.reg(c)
        self.assert_rejected(PENDING, "注错记录")

    def test_unresolvable_sha_rejected(self) -> None:
        self.add()
        self.reg("a" * 40, test=True)
        self.record()
        self.assert_rejected(PENDING, "解析不到")
        self.assert_rejected(PENDING, "先用 /workspace-topology 落声明")

    def test_resolves_sha_in_subrepo_dir(self) -> None:
        self.add()
        os.makedirs(os.path.join(self.root, "svc"))
        helpers.git(os.path.join(self.root, "svc"), "init", "-q", "-b", "feat/x")
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo="svc")
        c = self.make_commit({"a.py": "def f():\n    return 1\n"}, repo="svc")
        self.reg(t, test=True, repo="svc")
        self.reg(c, repo="svc")
        self.record()
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    def test_repo_without_test_commits_skipped(self) -> None:
        self.add()
        os.makedirs(os.path.join(self.root, "svc"))
        helpers.git(os.path.join(self.root, "svc"), "init", "-q", "-b", "feat/x")
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo="svc")
        c = self.make_commit({"a.py": "def f():\n    return 1\n"}, repo="svc")
        cfg = self.make_commit({"cfg.yml": "a: 1\n"})
        self.reg(t, test=True, repo="svc")
        self.reg(c, repo="svc")
        self.reg(cfg, repo="app")
        self.record()
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    def test_repo_outside_project_not_used(self) -> None:
        self.add()
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        out = os.path.realpath(other.name)
        helpers.git(out, "init", "-q")
        rel = os.path.relpath(out, self.root)  # ../../tmpXXX 形式
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo=rel)
        self.reg(t, test=True, repo=rel)
        self.record()
        self.assert_rejected(PENDING, "解析不到")

    def test_move_check_ignores_external_diff(self) -> None:
        self.add("move")
        self.make_commit({"a.py": "def f(x):\n    y = g(x)\n    if y > 1:\n        h(y)\n"})
        c = self.make_commit({"a.py": None, "b.py": "def f(x):\n    y = g(x)\n    if y > 2:\n        h(y)\n"})
        helpers.git(self.root, "config", "diff.external", "false")
        self.reg(c)
        self.assert_rejected(("--status", "已完成"), "改 --profile guarded")

    def test_move_with_logic_glue_rejected(self) -> None:
        self.add("move")
        self.make_commit({"a.py": "def f(x):\n    y = g(x)\n    if y > 1:\n        h(y)\n"})
        c = self.make_commit({"a.py": None, "b.py": "def f(x):\n    y = g(x)\n    if y > 2:\n        h(y)\n"})
        self.reg(c)
        self.assert_rejected(("--status", "已完成"), "改 --profile guarded")
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--profile", "guarded", "--test-exempt-reason", "夹具", *PENDING)
        self.assertEqual(rc, 0, err)

    def test_move_comparison_flip_rejected(self) -> None:
        self.add("move")
        self.make_commit({"a.py": "def f(a, b):\n    ok = a < b\n    use(ok)\n"})
        c = self.make_commit({"a.py": None, "b.py": "def f(a, b):\n    ok = a > b\n    use(ok)\n"})
        self.reg(c)
        self.assert_rejected(("--status", "已完成"), "b.py:2 + ok = a > b")

    def test_move_without_commits_rejected(self) -> None:
        self.add("move")
        self.assert_rejected(("--status", "已完成"), "move 卡没有登记代码提交")

    def test_move_pure_passes(self) -> None:
        self.add("move")
        self.make_commit({"a.py": "def f(x):\n    y = g(x)\n    if y > 1:\n        h(y)\n"})
        c = self.make_commit({"a.py": None, "b.py": "def f(x):\n    y = g(x)\n    if y > 1:\n        h(y)\n"})
        self.reg(c)
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--status", "已完成")
        self.assertEqual(rc, 0, err)

    def test_gate_only_on_status_change(self) -> None:
        self.add()
        t = self.make_commit({"test_a.py": "assert f() == 1\n"})
        c = self.make_commit({"a.py": "def f():\n    return 1\n"})
        self.reg(t, test=True)
        self.reg(c)
        self.record()
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--status", "已完成")[0], 0)
        os.rmdir(os.path.join(self.root, "docs/devdocs/audit/T-1"))
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--layer", "y")[0], 0)

    # ---- 按声明找代码根 ----

    def declare(self, body: str) -> None:
        with open(os.path.join(self.root, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write("---\nworkspace:\n" + body + "---\n# x\n")

    def outside_dir(self) -> str:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        return os.path.realpath(t.name)

    def outside_repo(self) -> str:
        out = self.outside_dir()
        helpers.git(out, "init", "-q", "-b", "feat/x")
        return out

    def test_declaration_parser(self) -> None:
        from keellib.store import Project
        pr = Project.find(self.root)
        self.assertIsNone(donegate.declaration(pr))
        self.declare("  mode: shell\n  code_roots: [web, 'api']   # 注释\n")
        self.assertEqual(donegate.declaration(pr), ("shell", {"web": "", "api": ""}))
        self.declare("  mode: linked\n  code_roots:\n    - name: api\n      path: ../pool/api  # c\n"
                     "      upstream: ssh://x\n    - path: \"~/w b\"\n      name: web\n    - lib\ndevdocs:\n  mode: x\n")
        self.assertEqual(donegate.declaration(pr), ("linked", {"api": "../pool/api", "web": "~/w b", "lib": ""}))

    def test_linked_outside_code_root_resolved_by_declaration(self) -> None:
        self.add()
        out = self.outside_repo()
        self.declare(f"  mode: linked\n  code_roots:\n    - name: api\n      path: {os.path.relpath(out, self.root)}\n")
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo=out)
        c = self.make_commit({"a.py": "def f():\n    return 1\n"}, repo=out)
        self.reg(t, test=True, repo="api")
        self.reg(c, repo="api")
        self.record()
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    def test_declared_path_missing_not_falling_back(self) -> None:
        self.add()
        os.makedirs(os.path.join(self.root, "api"))
        helpers.git(os.path.join(self.root, "api"), "init", "-q", "-b", "feat/x")
        t = self.make_commit({"test_a.py": "x\n"}, repo="api")  # 同名目录里确有这个 sha
        self.declare("  mode: linked\n  code_roots:\n    - name: api\n      path: ../no-such-dir\n")
        self.reg(t, test=True, repo="api")
        self.record()
        self.assert_rejected(PENDING, "reconcile")

    def test_shell_submodule_name_differs_from_path(self) -> None:
        self.add()
        sub = os.path.join(self.root, "code", "svc")
        os.makedirs(sub)
        helpers.git(sub, "init", "-q", "-b", "feat/x")
        with open(os.path.join(self.root, ".gitmodules"), "w", encoding="utf-8") as f:
            f.write('[submodule "api"]\n\tpath = code/svc\n\turl = x\n')
        self.declare("  mode: shell\n  code_roots: [api]\n")
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo="code/svc")
        c = self.make_commit({"a.py": "def f():\n    return 1\n"}, repo="code/svc")
        self.reg(t, test=True, repo="api")
        self.reg(c, repo="api")
        self.record()
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    # ---- 是否已合入 ----

    def worktree_card(self) -> "tuple[str, str]":
        """主工作树在需求分支 feat/x；T-1 的测试与代码提交在 worktree 分支 wt 上，未合并。"""
        self.add()
        self.wt = os.path.join(os.path.realpath(self._t.name) + "-wt")
        helpers.git(self.root, "worktree", "add", "-q", "-b", "wt", self.wt)
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", self.wt]))
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo=self.wt)
        c = self.make_commit({"a.py": "def f():\n    return 1\n"}, repo=self.wt)
        self.reg(t, test=True)
        self.reg(c)
        self.record()
        return t, c

    def test_unmerged_worktree_branch_rejected_then_passes_after_merge(self) -> None:
        self.worktree_card()
        self.assert_rejected(PENDING, "代码还没合入")
        helpers.git(self.root, "merge", "-q", "--no-ff", "-m", "m", "wt")
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    def test_done_requires_commit_on_requirement_branch(self) -> None:
        """看的是需求代码分支，与代码仓当前检出哪个分支无关。"""
        self.add()
        out = self.outside_repo()
        self.declare(f"  mode: linked\n  code_roots:\n    - name: api\n      path: {out}\n")
        helpers.git(out, "commit", "-q", "--allow-empty", "-m", "init")
        helpers.git(out, "checkout", "-q", "-b", "feat/x-child")
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo=out)
        c = self.make_commit({"a.py": "def f():\n    return 1\n"}, repo=out)
        self.reg(t, test=True, repo="api")
        self.reg(c, repo="api")
        self.record()
        self.assert_rejected(PENDING, "不在 api 的需求代码分支 feat/x 上")  # 检出的子分支上有，也不算
        helpers.git(out, "checkout", "-q", "feat/x")
        helpers.git(out, "merge", "-q", "--no-ff", "-m", "m", "feat/x-child")
        helpers.git(out, "tag", "feat/x", "HEAD~1")  # 同名 tag 不能顶替分支
        helpers.git(out, "checkout", "-q", "-b", "main", "HEAD~1")
        self.pend()

    def pend(self) -> None:
        rc, _, err = run_keel(self.root, "task", "set", "T-1", *PENDING)
        self.assertEqual(rc, 0, err)

    def set_code(self, **code: str) -> None:
        p = store.Project(self.root)
        with p.lock():
            store.write_atomic(p, store.STATE_META, dump({**(p.requirement() or {}), "code": code}))

    def test_unlisted_repo_uses_same_branch_name(self) -> None:
        p = store.Project(self.root)
        self.set_code(web="feat/web")
        self.assertEqual(donegate.requirement_branch(p, "web"), "feat/web")
        self.assertEqual(donegate.requirement_branch(p, "api"), "feat/x")

    def test_missing_code_branch_message(self) -> None:
        self.add()
        svc = os.path.join(self.root, "svc")
        os.makedirs(svc)
        helpers.git(svc, "init", "-q", "-b", "main")
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}, repo="svc"), repo="svc")
        done = ("--test-exempt-reason", "纯配置", "--status", "已完成")
        self.assert_rejected(done, "svc 里没有需求代码分支 feat/x：state/meta.json 的 code 没登记 svc")
        self.set_code(svc="feat/svc")
        self.assert_rejected(done, "svc 里没有需求代码分支 feat/svc：state/meta.json 的 code 登记的是它")

    def test_card_with_merged_and_unmerged_commit_rejected(self) -> None:
        self.add()
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}))
        helpers.git(self.root, "checkout", "-q", "-b", "side")
        c = self.make_commit({"cfg.yml": "a: 2\n"})
        helpers.git(self.root, "checkout", "-q", "feat/x")
        self.reg(c)
        self.assert_rejected(("--test-exempt-reason", "纯配置", "--status", "已完成"), c[:12] + " 不在")

    def test_freeze_on_forked_code_commits_any_order(self) -> None:
        def on(start: str, files: "dict[str, str | None]") -> str:
            helpers.git(self.root, "checkout", "-q", "--detach", start)
            return self.make_commit(files)
        t = self.make_commit({"test_a.py": "assert f() == 1\n"})
        good = on(t, {"a.py": "A = 1\n"})
        weak = on(t, {"test_a.py": "assert True\n", "b.py": "B = 1\n"})
        t2 = on(t, {"test_a.py": "assert f() == 1\nassert f() > 0\n"})
        after_t2 = on(t2, {"b.py": "B = 1\n"})
        for codes in ([good, weak], [weak, good]):
            self.assertIn("test_a.py", "".join(donegate.precheck(self.root, [t], codes)))
        for codes in ([good, after_t2], [after_t2, good]):  # t2 改测试之前，它那条线上没有代码提交
            self.assertEqual(donegate.precheck(self.root, [t, t2], codes), [])

    def test_declared_repo_without_path_rejected(self) -> None:
        """声明了的代码仓找不到路径时，文档仓的提交不能顶替。"""
        self.add()
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}), repo="api")
        done = ("--test-exempt-reason", "纯配置", "--status", "已完成")
        for body in ("  mode: shell\n  code_roots: [api]\n", "  mode: linked\n  code_roots:\n    - name: api\n"):
            self.declare(body)
            self.assert_rejected(done, "声明不全：api")

    def test_code_root_inside_docs_repo_rejected(self) -> None:
        """空目录里跑 git 会找到外层仓，外层仓的提交不能顶替。"""
        self.add()
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}), repo="api")
        os.makedirs(os.path.join(self.root, "code", "api"))
        with open(os.path.join(self.root, ".gitmodules"), "w", encoding="utf-8") as f:
            f.write('[submodule "api"]\n\tpath = code/api\n\turl = x\n')
        done = ("--test-exempt-reason", "纯配置", "--status", "已完成")
        self.declare("  mode: shell\n  code_roots: [api]\n")
        self.assert_rejected(done, os.path.join(self.root, "code", "api") + " 落在文档仓里，子模块没初始化或代码根声明错了")
        self.declare("  mode: linked\n  code_roots:\n    - name: api\n      path: code/api\n")
        self.assert_rejected(done, "落在文档仓里")
        wt = os.path.join(self.outside_dir(), "wt")
        helpers.git(self.root, "worktree", "add", "-q", "-b", "other", wt)
        self.declare(f"  mode: linked\n  code_roots:\n    - name: api\n      path: {wt}\n")
        self.assert_rejected(done, "落在文档仓里")

    def test_linked_monorepo_subdir(self) -> None:
        """代码根是别的仓的子目录：能通过，冻结检查也照常生效。"""
        self.add()
        mono = self.outside_repo()
        sub = os.path.join(mono, "packages", "api")
        os.makedirs(sub)
        self.declare(f"  mode: linked\n  code_roots:\n    - name: api\n      path: {sub}\n")
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo=sub)
        c = self.make_commit({"a.py": "A = 1\n"}, repo=sub)
        self.reg(t, test=True, repo="api")
        self.reg(c, repo="api")
        self.record()
        self.pend()
        self.reg(self.make_commit({"test_a.py": "assert True\n"}, repo=sub), repo="api")
        self.assert_rejected(PENDING, "之后改了测试：packages/api/test_a.py")

    def test_bare_code_root_accepted(self) -> None:
        self.add()
        src, bare = self.outside_repo(), os.path.join(self.outside_dir(), "api.git")
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}, repo=src), repo="api")
        helpers.git(src, "clone", "-q", "--bare", src, bare)
        self.declare(f"  mode: linked\n  code_roots:\n    - name: api\n      path: {bare}\n")
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--test-exempt-reason", "纯配置", "--status", "已完成")
        self.assertEqual(rc, 0, err)

    def test_commit_on_done_card_rechecked(self) -> None:
        self.add()
        self.reg(self.make_commit({"cfg.yml": "a: 1\n"}))
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--test-exempt-reason", "纯配置", "--status", "已完成")
        self.assertEqual(rc, 0, err)
        helpers.git(self.root, "checkout", "-q", "-b", "side")
        c = self.make_commit({"cfg.yml": "a: 2\n"})
        helpers.git(self.root, "checkout", "-q", "feat/x")
        before = self.raw()
        rc, _, err = run_keel(self.root, "task", "commit", "T-1", f"app@{c}", "--note", "n")
        self.assertEqual(rc, 1)
        self.assertIn("代码还没合入", err)
        self.assertIn("--status 进行中", err)
        self.assertEqual(self.raw(), before)
        helpers.git(self.root, "merge", "-q", "--no-ff", "-m", "m", "side")
        self.reg(c)

    def test_precheck(self) -> None:
        """执行者在子 worktree 里自查；那里没有台账也能跑，不写文件。"""
        code = self.outside_repo()
        helpers.git(code, "commit", "-q", "--allow-empty", "-m", "init")
        wt = os.path.join(self.outside_dir(), "wt")
        helpers.git(code, "worktree", "add", "-q", "-b", "child", wt)
        t = self.make_commit({"test_a.py": "assert f() == 1\n"}, repo=wt)
        c = self.make_commit({"a.py": "def f():\n    return 1\n"}, repo=wt)
        weak = self.make_commit({"test_a.py": "assert f() == 2\n"}, repo=wt)

        def pre(*args: str) -> "tuple[int, str]":
            rc, out, err = run_keel(wt, "task", "precheck", *args)
            return rc, out + err
        self.assertEqual(pre("--test", t[:8], "--code", "HEAD~1")[0], 0)
        rc, msg = pre("--test", t, "--code", c, weak)
        self.assertEqual(rc, 1)
        self.assertIn("之后改了测试：test_a.py", msg)
        rc, msg = pre("--test", weak, "--code", c)
        self.assertEqual(rc, 1)
        self.assertIn("之前没有测试提交", msg)
        rc, msg = pre("--test", c, "--code", weak)
        self.assertEqual(rc, 1)
        self.assertIn("没有识别出测试文件", msg)
        rc, msg = pre("--test", "a" * 40, "--code", c)
        self.assertEqual(rc, 2)
        self.assertIn("a" * 40, msg)
        self.assertEqual(pre("--test", t)[0], 2)
        for args in (("--test", t, "--code", weak, "--code", c), ("--test", c, "--test", t, "--code", c)):
            self.assertEqual(pre(*args)[0], 1, args)  # 选项重复给时，前面的值不能丢
        self.assertEqual(helpers.git(wt, "status", "--porcelain", "--ignored"), "")

    def linked_worktree(self, declared: str) -> str:
        """文档仓按 declared 声明 api 并提交；返回另放在别处的需求 worktree，代码分支登记为 feat/api。"""
        helpers.git(self.root, "checkout", "-q", "main")
        self.declare(declared)
        helpers.git(self.root, "add", "-A")
        helpers.git(self.root, "commit", "-qm", "declare")
        wt = os.path.join(self.outside_dir(), "deep", "er", "wt")
        helpers.git(self.root, "worktree", "add", "-q", "-b", "feat/y", wt)
        rc, _, err = run_keel(wt, "req", "start", "--title", "需求", "--code", "api=feat/api")
        self.assertEqual(rc, 0, err)
        return wt

    def finish_card(self, wt: str, code: str) -> None:
        helpers.git(code, "checkout", "-q", "-b", "feat/api")
        c = self.make_commit({"cfg.yml": "a: 1\n"}, repo=code)
        add_card(wt)
        for args in (("task", "commit", "T-1", f"api@{c}", "--note", "n"),
                     ("task", "set", "T-1", "--test-exempt-reason", "纯配置", "--status", "已完成")):
            rc, _, err = run_keel(wt, *args)
            self.assertEqual(rc, 0, err)

    def test_relative_code_root_from_moved_worktree(self) -> None:
        out = self.outside_repo()
        rel = os.path.relpath(out, self.root)
        self.finish_card(self.linked_worktree(f"  mode: linked\n  code_roots:\n    - name: api\n      path: {rel}\n"), out)

    def test_submodule_resolved_in_main_checkout(self) -> None:
        """外壳的需求 worktree 不初始化子模块，提交在主检出的子模块仓里找。"""
        up = self.outside_repo()
        helpers.git(up, "commit", "-q", "--allow-empty", "-m", "init")
        helpers.git(self.root, "checkout", "-q", "main")
        helpers.git(self.root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", "--name", "api", up, "code/svc")
        wt = self.linked_worktree("  mode: shell\n  code_roots: [api]\n")
        self.assertEqual(os.listdir(os.path.join(wt, "code", "svc")), [])
        self.finish_card(wt, os.path.join(self.root, "code", "svc"))


if __name__ == "__main__":
    unittest.main()
