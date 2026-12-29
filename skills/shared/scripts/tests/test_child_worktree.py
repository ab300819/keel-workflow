"""子 worktree 里手改状态文件：提交时拦，合回需求分支时也拦；正常的提交与合并不受影响。真实 git、真实钩子。"""
import json
import os
import re
import tempfile
import unittest

from helpers import add_card, add_record, git, make_guarded, run_keel, try_git

STATE = "docs/devdocs/state"
CARD = STATE + "/tasks/T-1.json"


class ChildWorktreeTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = os.path.realpath(self._t.name)
        self.root = make_guarded(os.path.join(self.tmp, "p"))
        git(self.root, "checkout", "-q", "-b", "feat/x")
        self.ok(self.root, "req", "start", "--title", "需求")
        add_card(self.root)
        self.commit(self.root)

    def ok(self, root: str, *args: str) -> str:
        rc, out, err = run_keel(root, *args)
        self.assertEqual(rc, 0, err)
        return out

    def write(self, root: str, rel: str, text: str) -> None:
        with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def commit(self, root: str, *opts: str) -> str:
        git(root, "add", "-A")
        p = try_git(root, "commit", "-qm", "c", *opts)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stderr

    def child(self, name: str = "sub") -> str:
        wt = os.path.join(self.tmp, name)
        git(self.root, "worktree", "add", "-q", "-b", name, wt, "feat/x")
        return wt

    def hand_edit(self, root: str, status: str = "已完成") -> None:
        path = os.path.join(root, CARD)
        with open(path, encoding="utf-8") as f:
            card = json.load(f)
        self.write(root, CARD, json.dumps({**card, "status": status}, ensure_ascii=False, indent=2) + "\n")

    def edited_child(self) -> None:
        """子分支带着没经过检查的手改。"""
        wt = self.child()
        self.write(wt, "app.txt", "代码\n")
        self.hand_edit(wt)
        self.commit(wt, "--no-verify")

    def refused_merge(self, *opts: str) -> str:
        head = git(self.root, "rev-parse", "HEAD")
        p = try_git(self.root, "merge", "--no-edit", *opts, "sub")
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn(f"K1 `{CARD}`", p.stderr)
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), head)
        return p.stderr

    def test_hand_edit_refused_like_main_checkout(self) -> None:
        wt = self.child()
        for root in (self.root, wt):
            for status in ("已完成", "已取消"):
                with self.subTest(root=root, status=status):
                    self.hand_edit(root, status)
                    git(root, "add", "-A")
                    p = try_git(root, "commit", "-qm", "手改")
                    self.assertNotEqual(p.returncode, 0)
                    self.assertIn(f"K1 `{CARD}`", p.stderr)
                    git(root, "reset", "-q", "--hard")

    def test_stale_shim_falls_through_to_working_one(self) -> None:
        """自己的和第一个检出的垫片都指向已清掉的插件目录，另一个检出的还能用。"""
        good, wt = self.child("good"), self.child()
        self.ok(good, "git-hook", "install")
        os.makedirs(os.path.join(good, ".keel/bin"), exist_ok=True)
        with open(os.path.join(self.root, ".keel/bin/keel"), encoding="utf-8") as f:
            text = f.read()
        stale = re.sub(r"^T=.*$", "T=/没有/keel.py", text, flags=re.M)
        for root, body in ((self.root, stale), (wt, stale), (good, text)):
            os.makedirs(os.path.join(root, ".keel/bin"), exist_ok=True)
            self.write(root, ".keel/bin/keel", body)
            os.chmod(os.path.join(root, ".keel/bin/keel"), 0o755)
        self.hand_edit(wt)
        git(wt, "add", "-A")
        self.assertIn("K1", try_git(wt, "commit", "-qm", "手改").stderr)

    def test_code_only_commit_and_merge_pass(self) -> None:
        wt = self.child()
        self.write(wt, "app.txt", "代码\n")
        self.assertNotIn("跳过", self.commit(wt))
        self.assertEqual(git(wt, "status", "--porcelain"), "")
        sha = git(wt, "rev-parse", "HEAD")
        p = try_git(self.root, "merge", "--no-edit", "sub")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(try_git(self.root, "merge-base", "--is-ancestor", sha, "HEAD").returncode, 0)
        self.ok(self.root, "check")

    def test_records_added_by_tool_in_child_merge(self) -> None:
        wt = self.child()
        add_record(wt, "bug", "found-in-child")
        self.commit(wt)
        p = try_git(self.root, "merge", "--no-edit", "sub")
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_merge_of_hand_edit_refused(self) -> None:
        self.edited_child()
        for opts in ((), ("--no-ff",)):  # 不带选项时本来能快进，快进不触发钩子
            with self.subTest(opts=opts):
                self.refused_merge(*opts)
                git(self.root, "merge", "--abort")
        self.refused_merge()
        p = try_git(self.root, "commit", "-qm", "照样提交")  # 此时有 MERGE_HEAD
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(f"K1 `{CARD}`", p.stderr)

    def test_merge_advice_works(self) -> None:
        self.edited_child()
        before = git(self.root, "rev-parse", f"HEAD:{STATE}")
        advice = re.search(r"`git (restore [^`]+)`", self.refused_merge())
        assert advice is not None
        git(self.root, *advice[1].split())
        p = try_git(self.root, "commit", "-q", "--no-edit")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(git(self.root, "rev-parse", f"HEAD:{STATE}"), before)
        self.assertTrue(os.path.isfile(os.path.join(self.root, "app.txt")))
        self.ok(self.root, "check")

    def test_merge_of_added_or_deleted_state_refused(self) -> None:
        wt = self.child()
        with open(os.path.join(wt, CARD), encoding="utf-8") as f:
            text = f.read()
        self.write(wt, STATE + "/tasks/T-9.json", text.replace("T-1", "T-9"))
        os.remove(os.path.join(wt, CARD))
        self.commit(wt, "--no-verify")
        self.assertIn("T-9.json", self.refused_merge())

    def test_state_meta_edit_cannot_hide_it(self) -> None:
        """改掉登记的需求分支名，也不能让这次合并不算合进需求分支。"""
        wt = self.child()
        self.hand_edit(wt)
        with open(os.path.join(wt, STATE, "meta.json"), encoding="utf-8") as f:
            text = f.read()
        self.write(wt, STATE + "/meta.json", text.replace('"feat/x"', '"feat/y"'))
        self.commit(wt, "--no-verify")
        self.refused_merge()

    def test_child_catches_up_with_requirement(self) -> None:
        wt = self.child()
        self.write(wt, "app.txt", "代码\n")
        self.commit(wt)
        add_card(self.root)
        self.commit(self.root)
        p = try_git(wt, "merge", "--no-edit", "feat/x")
        self.assertEqual(p.returncode, 0, p.stderr)
        p = try_git(self.root, "merge", "--no-edit", "sub")
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_pull_same_requirement_from_other_clone(self) -> None:
        """另一台机器在同一需求分支上用工具改了状态，两边都有新提交。"""
        bare, other = os.path.join(self.tmp, "up.git"), os.path.join(self.tmp, "other")
        git(self.tmp, "clone", "-q", "--bare", self.root, bare)
        git(self.root, "remote", "add", "origin", bare)
        git(self.root, "fetch", "-q")
        git(self.root, "branch", "-q", "-u", "origin/feat/x")
        git(self.tmp, "clone", "-q", "-b", "feat/x", bare, other)
        self.ok(other, "git-hook", "install")
        self.ok(other, "task", "set", "T-1", "--status", "进行中")
        self.commit(other)
        git(other, "push", "-q")
        self.write(self.root, "app.txt", "代码\n")
        self.commit(self.root)
        p = try_git(self.root, "pull", "-q", "--no-rebase", "--no-edit")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("进行中", self.ok(self.root, "task", "get", "T-1"))

    def test_other_branch_fetched_from_clone_refused(self) -> None:
        """子分支在另一个克隆里，取过来合并一样要拦。"""
        self.edited_child()
        clone = os.path.join(self.tmp, "clone")
        git(self.tmp, "clone", "-q", "-b", "sub", self.root, clone)
        git(self.root, "worktree", "remove", "--force", os.path.join(self.tmp, "sub"))
        git(self.root, "branch", "-q", "-D", "sub")
        git(self.root, "fetch", "-q", clone, "sub")
        p = try_git(self.root, "merge", "--no-edit", "FETCH_HEAD")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("K1", p.stderr)

    def test_outdated_hook_reported(self) -> None:
        def message() -> str:
            return str(json.loads(self.ok(self.root, "event", "session-start"))["message"])

        self.assertNotIn("git-hook install", message())
        hook = os.path.join(self.root, ".git/hooks/pre-commit")
        with open(hook, "a", encoding="utf-8") as f:
            f.write("# 旧版\n")
        self.assertRegex(message(), r"git-hook install.*pre-commit")
        self.ok(self.root, "git-hook", "install")
        self.assertNotIn("git-hook install", message())


if __name__ == "__main__":
    unittest.main()
