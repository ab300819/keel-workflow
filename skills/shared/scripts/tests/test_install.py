import os
import tempfile
import unittest
from unittest import mock

from helpers import git, make_guarded, make_project, run_keel, try_git

OPTS = "branch.main.mergeOptions"


class InstallTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = os.path.realpath(self._t.name)

    def inited(self) -> str:
        root = make_project(os.path.join(self.tmp, "p"))
        self.assertEqual(run_keel(root, "init", "--main", "main")[0], 0)
        return root

    def install(self, root: str) -> str:
        rc, out, err = run_keel(root, "git-hook", "install")
        self.assertEqual(rc, 0, err)
        return out

    def get(self, root: str, key: str) -> str:
        return try_git(root, "config", "--local", "--get-all", key).stdout.strip()

    def test_init_ignores_keel_dir(self) -> None:
        root = self.inited()
        self.assertTrue(os.access(os.path.join(root, ".keel/bin/keel"), os.X_OK))
        git(root, "add", "-A")
        self.assertEqual(git(root, "diff", "--cached", "--name-only"), "docs/devdocs/records/meta.json")
        self.assertFalse(os.path.exists(os.path.join(root, ".git/hooks/pre-commit")))  # 钩子与配置不在 init 时装
        self.assertEqual(self.get(root, OPTS), "")

    def test_install_before_init_writes_no_config(self) -> None:
        root = make_project(os.path.join(self.tmp, "p"))
        self.assertIn("项目未初始化，合并配置未写", self.install(root))
        self.assertEqual(self.get(root, OPTS) + self.get(root, "pull.ff"), "")

    def test_pull_fast_forward_unchanged(self) -> None:
        up = make_guarded(os.path.join(self.tmp, "up"))
        for name, rebase in (("plain", None), ("rebase", "true")):
            with self.subTest(name=name):
                root = os.path.join(self.tmp, name)
                git(self.tmp, "clone", "-q", up, root)
                if rebase:
                    git(root, "config", "pull.rebase", rebase)
                self.install(root)
                self.assertEqual(self.get(root, "pull.ff"), "" if rebase else "true")
                self.assertEqual(self.get(root, OPTS), "--no-ff")
                git(up, "commit", "-q", "--allow-empty", "-m", "上游前进")
                git(root, "pull", "-q")
                self.assertEqual(git(root, "rev-parse", "HEAD"), git(up, "rev-parse", "HEAD"))

    def test_pull_ff_set_by_user_kept(self) -> None:
        root = self.inited()
        git(root, "config", "pull.ff", "only")
        self.install(root)
        self.assertEqual(self.get(root, "pull.ff"), "only")

    def test_pull_setting_from_global_level_respected(self) -> None:
        root = self.inited()
        cfg = os.path.join(self.tmp, "globalcfg")
        with open(cfg, "w", encoding="utf-8") as f:
            f.write("[pull]\n\trebase = false\n")
        with mock.patch.dict("helpers.CLEAN_ENV", {"GIT_CONFIG_GLOBAL": cfg}):
            self.install(root)
        self.assertEqual(self.get(root, "pull.ff"), "")
        with open(cfg, encoding="utf-8") as f:
            self.assertEqual(f.read(), "[pull]\n\trebase = false\n")  # 不碰用户的全局配置

    def test_merge_ff_only_keeps_refusing_diverged_pull(self) -> None:
        up = make_guarded(os.path.join(self.tmp, "up"))
        root = os.path.join(self.tmp, "clone")
        git(self.tmp, "clone", "-q", up, root)
        cfg = os.path.join(self.tmp, "globalcfg")
        with open(cfg, "w", encoding="utf-8") as f:
            f.write("[merge]\n\tff = only\n")
        with mock.patch.dict("helpers.CLEAN_ENV", {"GIT_CONFIG_GLOBAL": cfg}):
            self.install(root)
            self.assertEqual(self.get(root, "pull.ff"), "only")
            git(up, "commit", "-q", "--allow-empty", "-m", "上游前进")
            git(root, "pull", "-q")
            self.assertEqual(git(root, "rev-parse", "HEAD"), git(up, "rev-parse", "HEAD"))
            git(up, "commit", "-q", "--allow-empty", "-m", "上游再前进")
            git(root, "commit", "-q", "--allow-empty", "-m", "本地前进")
            head = git(root, "rev-parse", "HEAD")
            self.assertNotEqual(try_git(root, "pull", "-q").returncode, 0)
            self.assertEqual(git(root, "rev-parse", "HEAD"), head)

    def test_merge_ff_false_kept_for_pull(self) -> None:
        root = self.inited()
        git(root, "config", "merge.ff", "false")
        self.install(root)
        self.assertEqual(self.get(root, "pull.ff"), "false")

    def test_main_checkout_gets_shim(self) -> None:
        """新 clone 后只在 worktree 里 req start，主检出从没跑过 keel，合并仍被拦。"""
        up = make_guarded(os.path.join(self.tmp, "up"))
        root, wt = os.path.join(self.tmp, "clone"), os.path.join(self.tmp, "wt")
        git(self.tmp, "clone", "-q", up, root)
        git(root, "worktree", "add", "-q", "-b", "feat/x", wt)
        rc, _, err = run_keel(wt, "req", "start", "--title", "需求")
        self.assertEqual(rc, 0, err)
        git(wt, "add", "docs")
        git(wt, "commit", "-qm", "start")
        head = git(root, "rev-parse", "HEAD")
        p = try_git(root, "merge", "feat/x")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("K8", p.stderr)
        git(root, "merge", "--abort")
        self.assertEqual(git(root, "rev-parse", "HEAD"), head)
        self.assertEqual(git(root, "status", "--porcelain"), "")
        shim = os.path.join(root, ".keel/bin/keel")
        with open(shim, encoding="utf-8") as f:
            good = f.read()
        with open(shim, "w", encoding="utf-8") as f:
            f.write("指向已清掉的旧插件目录")
        self.install(wt)
        with open(shim, encoding="utf-8") as f:
            self.assertEqual(f.read(), good)

    def test_shim_goes_where_main_branch_is_checked_out(self) -> None:
        """主检出停在别的分支、主分支在另一个 worktree：在那里合并也要被拦。"""
        up = make_guarded(os.path.join(self.tmp, "up"))
        root, main, wt = (os.path.join(self.tmp, n) for n in ("clone", "main-wt", "wt"))
        git(self.tmp, "clone", "-q", up, root)
        git(root, "checkout", "-q", "-b", "other")
        git(root, "worktree", "add", "-q", main, "main")
        git(root, "worktree", "add", "-q", "-b", "feat/x", wt, "main")
        rc, _, err = run_keel(wt, "req", "start", "--title", "需求")
        self.assertEqual(rc, 0, err)
        git(wt, "add", "docs")
        git(wt, "commit", "-qm", "start")
        p = try_git(main, "merge", "feat/x")
        self.assertNotEqual(p.returncode, 0, p.stderr)
        self.assertIn("K8", p.stderr)

    def test_relative_hooks_path_warns_about_main_branch(self) -> None:
        root = self.inited()
        git(root, "config", "core.hooksPath", ".githooks")
        git(root, "add", "docs")
        git(root, "commit", "-qm", "init")
        wt = os.path.join(self.tmp, "wt")
        git(root, "worktree", "add", "-q", "-b", "feat/x", wt)
        rc, out, err = run_keel(wt, "req", "start", "--title", "需求")
        self.assertEqual(rc, 0, err)
        self.assertIn("主分支那边还没有合并检查", out)
        self.assertIn(f"cd {root} && .keel/bin/keel git-hook install\n", out)
        self.assertNotIn("git commit", out)  # 主分支上可能有别的已暂存改动，不能给会一起提交的命令
        self.assertEqual(git(root, "status", "--porcelain"), "")  # 不往别的检出目录写钩子
        out = self.install(root)  # 照提示做
        self.assertNotIn("还没有合并检查", out)
        git(root, "add", ".githooks")
        git(root, "commit", "-qm", "hooks")
        self.assertNotIn("还没有合并检查", self.install(wt))
        git(wt, "add", "docs")
        git(wt, "commit", "-qm", "start")
        self.assertIn("K8", try_git(root, "merge", "feat/x").stderr)

    def test_non_executable_hook_does_not_count(self) -> None:
        """git 跳过没有执行位的钩子：内容对也不算装好，重装时补上。"""
        root = self.inited()
        git(root, "config", "core.hooksPath", ".githooks")
        self.install(root)
        hook = os.path.join(root, ".githooks/pre-merge-commit")
        os.chmod(hook, 0o644)
        git(root, "add", "docs", ".githooks")
        git(root, "commit", "-qm", "init")
        self.assertTrue(git(root, "ls-files", "-s", ".githooks/pre-merge-commit").startswith("100644"))
        wt = os.path.join(self.tmp, "wt")
        git(root, "worktree", "add", "-q", "-b", "feat/x", wt)
        self.assertIn("主分支那边还没有合并检查", self.install(wt))
        self.assertTrue(os.access(os.path.join(wt, ".githooks/pre-merge-commit"), os.X_OK))
        self.assertIn("补上执行位", self.install(root))
        self.assertTrue(os.access(hook, os.X_OK))
        self.assertNotIn("主分支那边还没有合并检查", self.install(wt))

    def test_exec_bit_keeps_read_permission(self) -> None:
        root = self.inited()
        self.install(root)
        hook = os.path.join(root, ".git/hooks/pre-commit")
        with open(hook, encoding="utf-8") as f:
            current = f.read()
        for text in (current, current + "# 旧版\n"):  # 内容相同只补执行位；旧版 keel 钩子整份覆盖
            for before, after in ((0o600, 0o700), (0o644, 0o755)):
                with self.subTest(old=text == current, before=oct(before)):
                    with open(hook, "w", encoding="utf-8") as f:
                        f.write(text)
                    os.chmod(hook, before)
                    self.install(root)
                    self.assertEqual(oct(os.stat(hook).st_mode & 0o777), oct(after))

    def test_bare_main_repo_gets_no_shim(self) -> None:
        up = make_guarded(os.path.join(self.tmp, "up"))
        bare, wt = os.path.join(self.tmp, "b.git"), os.path.join(self.tmp, "wt")
        git(self.tmp, "clone", "-q", "--bare", up, bare)
        git(bare, "worktree", "add", "-q", "-b", "feat/x", wt)
        self.install(wt)
        self.assertFalse(os.path.exists(os.path.join(bare, ".keel")))

    def test_merge_options(self) -> None:
        root = self.inited()
        for old, want in (("--log", "--log --no-ff"), ("--no-ff --log", "--no-ff --log"), ("--no-ff --ff", "--no-ff --ff --no-ff"),
                          ("--squash", "--squash")):  # --squash 与 --no-ff 同用会报错，它本来就不移动分支
            with self.subTest(old=old):
                git(root, "config", "--replace-all", OPTS, old)
                self.install(root)
                self.install(root)
                self.assertEqual(self.get(root, OPTS), want)

    def test_existing_merge_hook_and_options_kept(self) -> None:
        root = self.inited()
        git(root, "add", "docs")
        git(root, "commit", "-qm", "init")
        git(root, "config", "--add", OPTS, "--stat")
        git(root, "config", "--add", OPTS, "--log")  # git 只认最后一个值
        hook = os.path.join(root, ".git/hooks/pre-merge-commit")
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\necho old-merge-hook >&2\n")
        os.chmod(hook, 0o755)
        self.assertIn("pre-merge-commit.keel-chained", self.install(root))
        self.assertEqual(self.get(root, OPTS), "--log --no-ff")
        git(root, "checkout", "-q", "-b", "feat/x")
        git(root, "commit", "-q", "--allow-empty", "-m", "对方的提交")
        git(root, "checkout", "-q", "main")
        p = try_git(root, "merge", "feat/x")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("old-merge-hook", p.stderr)
        self.assertIn("对方的提交", git(root, "log", "-1", "--format=%B"))  # --log 仍生效


if __name__ == "__main__":
    unittest.main()
