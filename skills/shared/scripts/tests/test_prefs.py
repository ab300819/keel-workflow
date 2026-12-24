"""keel use：普通项目用不用 keel，记在用户自己的配置目录里。"""
import json
import os
import tempfile
import unittest
from unittest import mock

import helpers
from helpers import git, run_keel, try_git


class PrefsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = os.path.realpath(self._t.name)
        patch = mock.patch.dict(helpers.CLEAN_ENV, XDG_CONFIG_HOME=os.path.join(self.tmp, "cfg"))
        patch.start()
        self.addCleanup(patch.stop)
        self.file = os.path.join(self.tmp, "cfg", "keel", "projects.json")
        self.root = self.repo("a")

    def repo(self, name: str) -> str:
        root = os.path.join(self.tmp, name)
        os.makedirs(root)
        git(root, "init", "-q", "-b", "main")
        git(root, "commit", "-q", "--allow-empty", "-m", "init")
        return root

    def use(self, *args: str, root: "str | None" = None) -> str:
        code, out, err = run_keel(root or self.root, "use", *args)
        self.assertEqual(code, 0, err)
        return out.strip()

    def test_first_use_creates_file(self) -> None:
        self.assertEqual(self.use(), "没有记录")
        self.assertFalse(os.path.exists(self.file))
        self.use("no")
        self.assertEqual(self.use(), "no")
        self.use("yes")
        self.assertEqual(self.use(), "yes")
        with open(self.file, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {self.root: "yes"})
        self.assertEqual(try_git(self.root, "status", "--porcelain", "--ignored").stdout, "")  # 不往项目里写

    def test_worktrees_share_projects_do_not(self) -> None:
        wt, other = os.path.join(self.tmp, "wt"), self.repo("b")
        git(self.root, "worktree", "add", "-q", wt)
        self.use("no", root=wt)
        self.use("yes", root=other)
        self.assertEqual((self.use(), self.use(root=wt), self.use(root=other)), ("no", "no", "yes"))

    def test_corrupt_file_is_not_overwritten(self) -> None:
        os.makedirs(os.path.dirname(self.file))
        for text in ("{", "[]"):
            with open(self.file, "w", encoding="utf-8") as f:
                f.write(text)
            code, _, err = run_keel(self.root, "use", "yes")
            self.assertEqual(code, 3)
            self.assertIn(self.file, err)
            with open(self.file, encoding="utf-8") as f:
                self.assertEqual(f.read(), text)

    def test_symlink_survives(self) -> None:
        os.makedirs(os.path.dirname(self.file))
        real = os.path.join(self.tmp, "dotfiles.json")
        with open(real, "w", encoding="utf-8") as f:
            f.write("{}")
        os.symlink(real, self.file)
        self.use("no")
        self.assertTrue(os.path.islink(self.file))
        self.assertEqual(self.use(), "no")


if __name__ == "__main__":
    unittest.main()
