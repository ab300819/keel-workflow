import os
import tempfile
import unittest

from helpers import git, make_project, run_keel
from keellib import idscan, store


class IdscanTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(self._t.name)

    def stage(self, rel: str, text: str) -> None:
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        git(self.root, "add", rel)

    def test_scan_added_lines(self) -> None:
        self.stage("src/a.py", "x = 1\n# T-12 fix\nUTF-8 HTTP-2 REQ-3a\n")
        self.stage("docs/x.md", "T-12\n")
        self.stage("README.md", "T-12\n")
        self.assertEqual(idscan.scan_added_lines(store.Project(self.root)),
                         ["src/a.py:2: T-12", "src/a.py:3: REQ-3a"])

    def test_idscan_uses_registry(self) -> None:
        self.stage("src/a.py", "# TC-1 UT-1 BUG-2026-12-23-login\n")
        self.assertEqual(idscan.scan_added_lines(store.Project(self.root)),
                         ["src/a.py:1: TC-1", "src/a.py:1: BUG-2026-12-23-login"])

    def test_scan_message(self) -> None:
        self.assertEqual(idscan.scan_message("fix T-3\n# T-9 comment\nbody AC-1\n"),
                         ["提交信息第 1 行: T-3", "提交信息第 3 行: AC-1"])
        self.assertEqual(idscan.scan_message("UTF-8 and T-1x-y"), [])

    def test_scan_message_stops_at_scissors(self) -> None:
        cut = "# ------------------------ >8 ------------------------"
        self.assertEqual(idscan.scan_message(f"fix T-1\n{cut}\n+# T-5\n"), ["提交信息第 1 行: T-1"])

    def test_scan_added_lines_noprefix_config(self) -> None:
        git(self.root, "config", "diff.noprefix", "true")
        self.stage("src/a.py", "# T-12\n")
        self.assertEqual(idscan.scan_added_lines(store.Project(self.root)), ["src/a.py:1: T-12"])

    def test_scan_added_lines_plusplus_content(self) -> None:
        self.stage("src/a.py", "++ T-7\nx = 1  # T-8\n")
        self.assertEqual(idscan.scan_added_lines(store.Project(self.root)),
                         ["src/a.py:1: T-7", "src/a.py:2: T-8"])

    def test_scissors_exact_only(self) -> None:
        self.assertEqual(idscan.scan_message("# - note >8\nfix T-2\n"), ["提交信息第 2 行: T-2"])
        cut = "; ------------------------ >8 ------------------------"
        self.assertEqual(idscan.scan_message(f"fix T-1\n{cut}\n+# T-5\n", comment_char=";"),
                         ["提交信息第 1 行: T-1"])

    def test_scan_added_lines_skips_md_with_spaces(self) -> None:
        self.stage("docs dir/a b.md", "T-5\n")
        self.stage("a b.md", "T-5\n")
        self.stage("src dir/a b.py", "# T-6\n")
        self.assertEqual(idscan.scan_added_lines(store.Project(self.root)), ["src dir/a b.py:1: T-6"])

    def test_check_msg_warns_rc0(self) -> None:
        f = os.path.join(self.root, "msg.txt")
        with open(f, "w", encoding="utf-8") as fh:
            fh.write("feat: T-7\n")
        rc, _, err = run_keel(self.root, "check", "--msg", f)
        self.assertEqual(rc, 0)
        self.assertIn("T-7", err)
        self.assertIn(idscan.WARN_TAIL, err)

    def test_check_staged_warns_not_blocks(self) -> None:
        self.stage("src/a.py", "# T-12 fix\n")
        rc, _, err = run_keel(self.root, "check", "--staged")
        self.assertEqual(rc, 0)
        self.assertIn("src/a.py:1: T-12", err)
        self.assertIn(idscan.WARN_TAIL, err)


if __name__ == "__main__":
    unittest.main()
