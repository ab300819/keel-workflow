import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from helpers import CLEAN_ENV, add_card, git, make_project, new_requirements, run_keel, start_requirement
from keellib import store
from keellib.store import KeelError, Project

META = "docs/devdocs/records/meta.json"
ADR = json.dumps({"slug": "abc", "title": "会话放服务端", "why": "要能随时吊销", "status": "已采纳"})


class StoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name

    def init_project(self, **kw: bool) -> str:
        root = make_project(self.tmp, **kw)
        self.assertEqual(run_keel(root, "init", "--main", "main")[0], 0)
        return root

    def requirement(self) -> str:
        root = make_project(self.tmp)
        start_requirement(root)
        return root

    def write(self, root: str, rel: str, text: str) -> None:
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def commit(self, root: str, *paths: str) -> None:
        git(root, "add", *(paths or ("docs",)))
        git(root, "commit", "-qm", "c")

    def add_adr(self, root: str) -> str:
        code, out, err = run_keel(root, "add", "adr", stdin=ADR)
        self.assertEqual(code, 0, err)
        return "docs/devdocs/records/adr/" + out.strip() + ".json"

    def violations(self, root: str) -> "list[str]":
        return store.integrity_violations(Project.find(root))

    def test_init_writes_project_config(self) -> None:
        root = self.init_project()
        p = Project.find(root)
        self.assertEqual(p.config(), {"schema": "keel.project.v1", "main_branch": "main", "code_main": {},
                                      "adoption": {}, "migrated_from": None})
        self.assertFalse(os.path.exists(p.state_dir))
        self.assertIsNone(p.requirement())
        self.assertEqual(store.current_branch(p), "main")
        self.assertEqual(run_keel(root, "init")[0], 0)  # 重跑不改动
        self.assertEqual(run_keel(root, "init", "--main", "dev")[0], 2)
        self.assertEqual(p.config()["main_branch"], "main")
        with open(os.path.join(root, ".keel/manifest.json"), encoding="utf-8") as f:
            self.assertIn(META, json.load(f))

    def test_write_atomic_outside_state_refused(self) -> None:
        p = Project.find(self.init_project())
        with p.lock():
            for rel in ("../escape.json", "docs/other.md", "docs/devdocs/x.json"):
                with self.assertRaises(store.KeelError) as cm:
                    store.write_atomic(p, rel, b"x")
                self.assertEqual(cm.exception.code, 3)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(p.root), "escape.json")))

    def test_crlf_checkout_is_intact(self) -> None:
        """工作区 CRLF、blob LF 的新 clone：首次写入和提交都通过，真改内容仍被拦。"""
        up = self.init_project()
        self.write(up, ".gitattributes", "*.json text eol=crlf\n*.md text eol=crlf\n")
        old = self.add_adr(up)
        self.commit(up, "docs", ".gitattributes")
        root = os.path.join(os.path.realpath(self.tmp), "clone")
        git(self.tmp, "clone", "-q", up, root)
        with open(os.path.join(root, old), "rb") as f:
            data = f.read()
        self.assertIn(b"\r\n", data)
        self.assertEqual(run_keel(root, "git-hook", "install")[0], 0)
        self.add_adr(root)
        self.commit(root)
        rid = old.rpartition("/")[2][:-5]
        code, _, err = run_keel(root, "set", rid, stdin='{"title": "改过"}')
        self.assertEqual(code, 0, err)
        git(root, "add", "docs")
        with open(os.path.join(root, old), "rb") as f:
            data = f.read()
        with open(os.path.join(root, old), "wb") as f:  # 暂存 LF、工作区 CRLF
            f.write(data.replace(b"\n", b"\r\n"))
        self.commit(root)
        self.assertEqual(self.violations(root), [])
        with open(os.path.join(root, old), "wb") as f:
            f.write(data.replace("改过".encode(), "手改".encode()).replace(b"\n", b"\r\n"))
        self.assertEqual(self.violations(root), [old])
        git(root, "add", "docs")
        self.assertEqual(run_keel(root, "check", "--staged")[0], 1)

    def test_crlf_committed_as_is_is_intact(self) -> None:
        root = self.init_project()
        rel = self.add_adr(root)
        with open(os.path.join(root, rel), "rb") as f:
            data = f.read()
        with open(os.path.join(root, rel), "wb") as f:
            f.write(data.replace(b"\n", b"\r\n"))
        self.commit(root)
        os.remove(os.path.join(root, ".keel/manifest.json"))
        self.assertEqual(self.violations(root), [])
        self.assertEqual(run_keel(root, "check", "--staged")[0], 0)

    def test_leftover_rebase_head_not_trusted(self) -> None:
        root = self.init_project()
        rel = self.add_adr(root)
        self.commit(root)
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            old = f.read()
        git(root, "update-ref", "--no-deref", "REBASE_HEAD", "HEAD")  # rebase 成功后会残留
        self.assertEqual(run_keel(root, "set", rel.rpartition("/")[2][:-5], stdin='{"title": "新"}')[0], 0)
        self.commit(root)
        self.write(root, rel, old)
        self.assertEqual(self.violations(root), [rel])
        for d in ("rebase-merge", "rebase-apply"):
            with self.subTest(d=d):
                os.mkdir(os.path.join(root, ".git", d))
                self.assertEqual(self.violations(root), [])
                os.rmdir(os.path.join(root, ".git", d))

    def test_tool_write_is_intact(self) -> None:
        self.assertEqual(self.violations(self.init_project()), [])

    def test_head_content_is_intact(self) -> None:
        root = self.init_project()
        git(root, "add", "-A", "-f")
        git(root, "commit", "-qm", "state")
        os.remove(os.path.join(root, ".keel/manifest.json"))
        self.assertEqual(self.violations(root), [])

    def test_hand_edit_detected(self) -> None:
        root = self.init_project()
        with open(os.path.join(root, META), "a", encoding="utf-8") as f:
            f.write("\n")
        self.assertEqual(self.violations(root), [META])
        code, _, err = run_keel(root, "init")
        self.assertEqual(code, 3)
        self.assertIn("state accept", err)

    def test_hand_added_file_detected(self) -> None:
        root = self.init_project()
        rels = ["docs/devdocs/records/adr/ADR-1.json", "docs/devdocs/state/tasks/T-1.json"]
        for rel in rels:
            self.write(root, rel, "{}\n")
        self.assertEqual(self.violations(root), rels)

    def test_deleted_file_detected(self) -> None:
        root = self.init_project()
        git(root, "add", "-A")
        git(root, "commit", "-qm", "state")
        os.remove(os.path.join(root, META))
        self.assertEqual(self.violations(root), [META])

    def test_branch_switch_not_violation(self) -> None:
        """F-003：manifest 登记了、HEAD 和工作区都没有的文件（切到没有它的分支）不算违规，下次写入时清出 manifest。"""
        root = self.requirement()
        add_card(root, title="x")
        git(root, "add", "docs")
        git(root, "commit", "-qm", "T-1")
        git(root, "branch", "-m", "a")
        git(root, "checkout", "-qb", "feat/x", "a~1")
        t1 = "docs/devdocs/state/tasks/T-1.json"
        self.assertIn(t1, Project.find(root).manifest())
        self.assertEqual(self.violations(root), [])
        add_card(root, title="y")
        self.assertIn(t1, Project.find(root).manifest())  # 新的 T-1 是本分支自己的
        os.remove(os.path.join(root, t1))
        self.assertEqual(self.violations(root), [])  # shortcut 的代价：未提交的工具文件被删也看不出

    def test_merge_conflict_elsewhere_keeps_other_side_legal(self) -> None:
        """I1：两个 clone 各自提交，合并时只有代码文件冲突；对方经工具写的状态与生成区合法，可提交、可继续写。"""
        a = self.requirement()
        add_card(a, title="甲")
        with open(os.path.join(a, "code.txt"), "w") as f:
            f.write("base\n")
        git(a, "add", "docs", "code.txt")
        git(a, "commit", "-qm", "base")
        b = os.path.join(self.tmp + "-b")
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", b]))
        subprocess.run(["git", "clone", "-q", a, b], check=True, env=CLEAN_ENV, capture_output=True)
        self.assertEqual(run_keel(b, "render")[0], 0)  # 新 clone 没有 manifest：HEAD 内容即合法
        add_card(b, title="乙")
        for root, text in ((b, "b\n"), (a, "a\n")):
            with open(os.path.join(root, "code.txt"), "w") as f:
                f.write(text)
            git(root, "add", "docs", "code.txt")
            git(root, "commit", "-qm", "side")
        git(a, "fetch", "-q", b)
        p = subprocess.run(["git", "-C", a, "-c", "user.email=t@t", "-c", "user.name=t", "merge", "FETCH_HEAD"],
                           capture_output=True, text=True, env=CLEAN_ENV)
        self.assertNotEqual(p.returncode, 0)  # code.txt 冲突
        with open(os.path.join(a, "code.txt"), "w") as f:
            f.write("ab\n")
        git(a, "add", "code.txt")
        self.assertTrue(os.path.isfile(os.path.join(a, "docs/devdocs/state/tasks/T-2.json")))
        self.assertEqual(self.violations(a), [])
        code, _, err = run_keel(a, "check", "--staged")
        self.assertEqual(code, 0, err)
        self.assertEqual(run_keel(a, "task", "set", "T-1", "--status", "进行中")[0], 0)
        with open(os.path.join(a, "docs/devdocs/state/tasks/T-2.json"), "a") as f:
            f.write(" ")  # 不是任何一方的内容：仍是违规
        self.assertEqual(self.violations(a), ["docs/devdocs/state/tasks/T-2.json"])

    def test_meta_deleted_still_checked(self) -> None:
        """F-001：删掉 records/meta.json 不能关掉 K1/K2。"""
        root = self.requirement()
        add_card(root, title="x")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "state")
        t1 = "docs/devdocs/state/tasks/T-1.json"
        os.remove(os.path.join(root, META))
        with open(os.path.join(root, t1), "a", encoding="utf-8") as f:
            f.write(" ")
        code, _, err = run_keel(root, "check")
        self.assertEqual(code, 1)
        self.assertIn("K1", err)
        self.assertIn(t1, err)
        git(root, "add", t1)
        code, _, err = run_keel(root, "check", "--staged")
        self.assertEqual(code, 1)
        self.assertIn(t1, err)
        _, out, _ = run_keel(root, "event", "post", "--kind", "shell")
        self.assertIn("K1", json.loads(out)["message"])

    def test_unreadable_state_file_is_violation(self) -> None:
        """F-002：悬空符号链接等读不出的受保护文件是 K1，不是异常。"""
        root = self.init_project()
        bad = "docs/devdocs/state/tasks/T-9.json"
        os.makedirs(os.path.join(root, os.path.dirname(bad)))
        os.symlink(os.path.join(root, "nowhere"), os.path.join(root, bad))
        self.assertEqual(self.violations(root), [bad])
        code, _, err = run_keel(root, "check")
        self.assertEqual(code, 1)
        self.assertIn(bad, err)

    def test_merge_conflict_message(self) -> None:
        root = self.init_project()
        with open(os.path.join(root, META), "w", encoding="utf-8") as f:
            f.write("<<<<<<< HEAD\n{}\n=======\n{}\n>>>>>>> b\n")
        code, _, err = run_keel(root, "init")
        self.assertEqual(code, 3)
        self.assertIn("合并冲突", err)
        self.assertNotIn("Traceback", err)

    def test_no_git_uses_manifest_only(self) -> None:
        root = self.init_project(git_repo=False)
        self.assertEqual(self.violations(root), [])
        with open(os.path.join(root, META), "w", encoding="utf-8") as f:
            f.write("{}\n")
        self.assertEqual(self.violations(root), [META])

    def test_lock_timeout(self) -> None:
        root = self.init_project()
        code = ("import sys, time; sys.path.insert(0, sys.argv[1])\n"
                "from keellib.store import Project\n"
                "with Project.find(sys.argv[2]).lock():\n"
                "    print('held', flush=True); time.sleep(5)\n")
        scripts = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        p = subprocess.Popen([sys.executable, "-c", code, scripts, root],
                             stdout=subprocess.PIPE, text=True, env=CLEAN_ENV)
        assert p.stdout is not None
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        self.assertEqual(p.stdout.readline().strip(), "held")
        t0 = time.time()
        with self.assertRaises(KeelError) as cm:
            with Project.find(root).lock(timeout=0.2):
                pass
        self.assertEqual(cm.exception.code, 3)
        self.assertLess(time.time() - t0, 2)

    def test_unmigrated_refuses_write(self) -> None:
        root = make_project(self.tmp)
        for rel in ("04-dev-tasks.md", "01-requirements.md", "state/meta.json", "backlog.md"):
            self.write(root, "docs/devdocs/" + rel, "{}\n")
            for args in (("init", "--main", "main"), ("task", "set", "T-1", "--layer", "x")):
                code, _, err = run_keel(root, *args)
                self.assertEqual(code, 3, rel)
                self.assertIn("keel migrate", err)
            self.assertEqual(run_keel(root, "task", "list")[0], 0)
            self.assertEqual(run_keel(root, "check", "--staged")[0], 0)
            os.remove(os.path.join(root, "docs/devdocs", rel))
        self.assertFalse(os.path.exists(os.path.join(root, META)))

    def test_init_main_branch(self) -> None:
        def init(name: str, *branches: str, remote: str = "", args: "tuple[str, ...]" = ()) -> "tuple[int, str]":
            root = make_project(os.path.join(self.tmp, name))
            git(root, "checkout", "-qb", "work")
            git(root, "branch", "-D", "main")
            for b in branches:
                git(root, "branch", b)
            if remote:
                git(root, "update-ref", "refs/remotes/origin/" + remote, "HEAD")
                git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/" + remote)
            code, _, err = run_keel(root, "init", *args)
            return code, Project(root).config()["main_branch"] if code == 0 else err

        self.assertEqual(init("a", "main", remote="release/x"), (0, "release/x"))
        self.assertEqual(init("b", "master"), (0, "master"))
        for name, branches in (("c", ("main", "master")), ("d", ())):
            code, err = init(name, *branches)
            self.assertEqual(code, 2)
            self.assertIn("--main", err)
        self.assertEqual(init("e", "main", "master", args=("--main", "dev")), (0, "dev"))
        for name, bad in (("f", "-x"), ("g", "@{-1}"), ("h", "a b")):
            self.assertEqual(init(name, "main", args=("--main=" + bad,))[0], 2, bad)

    def test_staged_tamper_blocked(self) -> None:
        """暂存手改内容，再把工作区改回来：提交的仍是手改内容，须拦。记录与视图各一例。"""
        root = self.requirement()
        add_card(root, title="甲")
        adr = self.add_adr(root)
        self.commit(root)
        for rel, old, gate in ((adr, "会话", "K1"), ("docs/devdocs/state/tasks/T-1.json", "甲", "K1"),
                               (store.TASKS_MD, "甲", "K2")):
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                good = f.read()
            self.write(root, rel, good.replace(old, "手改"))
            git(root, "add", rel)
            self.write(root, rel, good)
            code, _, err = run_keel(root, "check", "--staged")
            self.assertEqual(code, 1, rel)
            self.assertIn(gate + " `" + rel, err)
            self.assertIn("暂存内容与工作区不一致，重新 git add", err)
            git(root, "add", rel)
            self.assertEqual(run_keel(root, "check", "--staged")[0], 0, rel)

    def test_partial_staging_of_handwritten_part_ok(self) -> None:
        root = self.requirement()
        new_requirements(root)
        git(root, "add", "docs")
        with open(os.path.join(root, store.REQS_MD), "a", encoding="utf-8") as f:
            f.write("还没暂存的备注\n")
        self.assertEqual(run_keel(root, "check", "--staged")[0], 0)

    def test_tool_delete_ok_manual_delete_blocked(self) -> None:
        root = self.init_project()
        adr = self.add_adr(root)
        self.commit(root)
        rid = os.path.basename(adr)[:-5]
        self.assertEqual(run_keel(root, "rm", rid)[0], 0)
        self.assertEqual(Project.find(root).manifest()[adr], store.DELETED)
        git(root, "add", "docs")
        code, _, err = run_keel(root, "check", "--staged")
        self.assertEqual(code, 0, err)
        self.assertEqual(run_keel(root, "render")[0], 0)  # 删了还没提交：登记保留，写命令照常
        self.assertEqual(Project.find(root).manifest()[adr], store.DELETED)
        git(root, "checkout", "-q", "HEAD", "--", adr)  # 又取回来：上次的登记不能放过这次手工删除
        self.assertEqual(run_keel(root, "render")[0], 0)
        self.assertNotIn(adr, Project.find(root).manifest())
        git(root, "rm", "-q", adr)
        code, _, err = run_keel(root, "check", "--staged")
        self.assertEqual(code, 1)
        self.assertIn(adr, err)

    def test_tool_delete_pruned_after_commit(self) -> None:
        root = self.init_project()
        adr = self.add_adr(root)
        self.commit(root)
        self.assertEqual(run_keel(root, "rm", os.path.basename(adr)[:-5])[0], 0)
        self.commit(root)
        self.assertEqual(run_keel(root, "render")[0], 0)
        self.assertNotIn(adr, Project.find(root).manifest())

    def test_renamed_away_is_manual_delete(self) -> None:
        root = self.init_project()
        adr = self.add_adr(root)
        self.commit(root)
        os.makedirs(os.path.join(root, "docs/old"))
        git(root, "mv", adr, "docs/old/a.json")
        code, _, err = run_keel(root, "check", "--staged")
        self.assertEqual(code, 1)
        self.assertIn(adr, err)

    def test_remove_outside_devdocs_refused(self) -> None:
        root = self.init_project()
        self.write(root, "keep.txt", "x")
        p = Project.find(root)
        with p.lock(), self.assertRaises(KeelError):
            store.remove(p, "docs/devdocs/../../keep.txt")
        self.assertTrue(os.path.exists(os.path.join(root, "keep.txt")))

    def test_deleting_meta_does_not_disable(self) -> None:
        root = self.init_project()
        adr = self.add_adr(root)
        self.commit(root)
        git(root, "rm", "-q", META)
        self.write(root, adr, "{}\n")
        git(root, "add", adr)
        code, _, err = run_keel(root, "check", "--staged")
        self.assertEqual(code, 1)
        self.assertIn(META, err)
        self.assertIn(adr, err)

    def test_fresh_clone_reads_and_writes(self) -> None:
        root = self.init_project()
        self.add_adr(root)
        self.commit(root)
        clone = os.path.join(self.tmp, "clone")
        git(root, "clone", "-q", root, clone)
        self.assertFalse(os.path.exists(os.path.join(clone, ".keel")))
        code, out, _ = run_keel(clone, "list", "adr")
        self.assertEqual(code, 0)
        self.assertIn("ADR-", out)
        self.assertTrue(self.add_adr(clone).endswith("-abc-2.json"))
        code, _, err = run_keel(clone, "check")
        self.assertEqual((code, err), (0, ""))

    def test_project_record_without_requirement(self) -> None:
        """主分支上写项目级记录不创建 state/；需求级记录没有计数器可用，拒绝。"""
        root = self.init_project()
        self.add_adr(root)
        code, _, err = run_keel(root, "add", "goal", stdin='{"title": "目标", "priority": "P0"}')
        self.assertEqual(code, 3)
        self.assertIn("keel req start", err)
        self.assertFalse(os.path.exists(os.path.join(root, "docs/devdocs/state")))

    def test_internal_error_exits_3(self) -> None:
        import contextlib
        import io

        import keel
        err = io.StringIO()
        with mock.patch.object(Project, "find", side_effect=RuntimeError("boom")), \
                contextlib.redirect_stderr(err):
            code = keel.main(["init"])
        self.assertEqual(code, 3)
        self.assertEqual(err.getvalue().strip(), "keel 内部错误：boom")

    def test_symlinked_lock_not_truncated(self) -> None:
        root = self.init_project()
        victim = os.path.join(self.tmp + "-victim")
        with open(victim, "w") as f:
            f.write("keep")
        self.addCleanup(os.remove, victim)
        lock = os.path.join(root, ".keel/lock")
        os.remove(lock)
        os.symlink(victim, lock)
        self.assertEqual(run_keel(root, "init")[0], 3)
        with open(victim) as f:
            self.assertEqual(f.read(), "keep")

    def test_symlinked_state_dir_refused(self) -> None:
        root = self.requirement()
        state = os.path.join(root, "docs/devdocs/state")
        os.rename(state, state + "-real")
        os.symlink(state + "-real", state)
        code, _, err = run_keel(root, "init")
        self.assertEqual(code, 3)
        self.assertIn("符号链接", err)

    def test_failed_write_leaves_no_tmp(self) -> None:
        root = self.init_project()
        rel = "docs/devdocs/adr/ADR-x.md"
        os.makedirs(os.path.join(root, rel))  # 目标是目录，替换必失败
        with self.assertRaises(OSError):
            store.write_atomic(Project.find(root), rel, b"x", record=False)
        self.assertEqual(os.listdir(os.path.join(root, "docs/devdocs/adr")), ["ADR-x.md"])
        with mock.patch.object(store.os, "remove", side_effect=PermissionError("清不掉")), \
                self.assertRaises(IsADirectoryError):  # 报原来的错，不是清临时文件的错
            store.write_atomic(Project.find(root), rel, b"x", record=False)

    def test_failed_restore_keeps_backup(self) -> None:
        """清单没写成、旧内容也换不回来：备份留着并报出路径，下次写入前的清理不碰它。"""
        root = self.init_project()
        rel = self.add_adr(root)
        p, replace = Project.find(root), os.replace
        with open(os.path.join(root, rel), "rb") as f:
            old = f.read()

        def failing(src: str, dst: str) -> None:
            if dst == p.manifest_path or ".bak" in os.path.basename(src) and dst.endswith(rel):
                raise OSError("磁盘坏了")
            replace(src, dst)

        with p.lock():
            with mock.patch("os.replace", failing), self.assertRaises(KeelError) as cm:
                store.write_atomic(p, rel, b"{}\n")
            store.cleanup_tmp(p)
        self.assertIn("磁盘坏了", str(cm.exception))
        kept = next(x for x in str(cm.exception).split() if ".bak" in x)
        with open(os.path.join(root, kept), "rb") as f:
            self.assertEqual(f.read(), old)

    def test_cleanup_tmp(self) -> None:
        root = self.requirement()
        tmps = [os.path.join(root, "docs/devdocs", d, ".meta.json.keel-tmp") for d in ("state", "records")]
        for tmpf in tmps:
            open(tmpf, "w").close()
        store.cleanup_tmp(Project.find(root))
        self.assertEqual([t for t in tmps if os.path.exists(t)], [])


if __name__ == "__main__":
    unittest.main()
