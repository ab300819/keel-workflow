import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from helpers import SCRIPTS, git, make_project, run_keel
import keel  # noqa: E402  须在 helpers 把 scripts 加进 sys.path 之后
from keellib import events, install

STATE_T1 = "docs/devdocs/state/tasks/T-1.json"
TASKS = "docs/devdocs/04-dev-tasks.md"
CLIENT_SHAPE = ("hookSpecificOutput", "permissionDecision")


class EventsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(self._t.name)

    def event(self, *args: str, root: "str | None" = None) -> str:
        rc, out, err = run_keel(root or self.root, "event", *args)
        self.assertEqual((rc, err), (0, ""))
        for s in CLIENT_SHAPE:  # test_output_has_no_client_shape：所有输出都过这里
            self.assertNotIn(s, out)
        return out

    def result(self, *args: str, root: "str | None" = None) -> "dict[str, str]":
        out = self.event(*args, root=root)
        self.assertEqual(len(out.strip().splitlines()), 1, out)
        d: dict[str, str] = json.loads(out)
        return d

    def migrated(self) -> None:
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks")[0], 0)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "state")

    def write(self, rel: str, text: str, root: "str | None" = None) -> None:
        path = os.path.join(root or self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def skill_repo(self) -> str:
        """无 docs/devdocs/ 的 skill 库（同 checks/test-checks.sh 的 flag-lint 夹具）。"""
        r = os.path.join(self._t.name, "lib")
        os.makedirs(os.path.join(r, "skills", "pipeline", "scripts"))
        git(r, "init", "-q")
        shutil.copy(os.path.join(SCRIPTS, "..", "..", "pipeline", "scripts", "health-lint.py"),
                    os.path.join(r, "skills", "pipeline", "scripts", "health-lint.py"))
        shutil.copytree(SCRIPTS, os.path.join(r, "skills", "shared", "scripts"))
        self.write("skills/x/SKILL.md", "---\nname: y\ndescription: d\n---\n", root=r)
        return os.path.realpath(r)

    # Pre
    def test_pre_edit_denies_state(self) -> None:
        self.migrated()
        d = self.result("pre", "--kind", "edit", "--path", self.root + "/" + STATE_T1, "--client", "t")
        self.assertEqual(d["action"], "block")
        self.assertIn("状态文件只能由 keel 写", d["message"])
        with open(os.path.join(self.root, ".keel", "gate-log.jsonl"), encoding="utf-8") as f:
            self.assertEqual([json.loads(x)["client"] for x in f], ["t"])

    def test_pre_edit_any_path_blocks(self) -> None:
        self.migrated()
        d = self.result("pre", "--kind", "edit", "--path", "src/a.py", "--path", STATE_T1)
        self.assertEqual(d["action"], "block")
        self.assertEqual(self.event("pre", "--kind", "edit", "--path", "src/a.py"), "")

    def test_pre_shell_human_only(self) -> None:
        d = self.result("pre", "--kind", "shell", "--command", ".keel/bin/keel state accept")
        self.assertEqual(d["action"], "block")
        self.assertIn("另开一个终端", d["message"])

    def test_pre_shell_mention_not_denied(self) -> None:
        self.assertEqual(self.event("pre", "--kind", "shell", "--command", "git commit -m 'keel state accept'"), "")

    def test_normalize_aliases(self) -> None:
        r = self.root
        self.assertEqual(events.normalize(["x/../src/a.py", "src/a.py", r + "/src/a.py"], r), ["src/a.py"])
        self.assertEqual(events.normalize(["src/my file.py"], r), ["src/my file.py"])
        alias = "/tmp/" + os.path.relpath(r, "/private/tmp") if r.startswith("/private/tmp/") else None
        if alias:  # macOS：/tmp → /private/tmp
            self.assertEqual(events.normalize([alias + "/src/a.py"], r), ["src/a.py"])

    # Post
    def test_post_blocks_hand_edited_state(self) -> None:
        self.migrated()
        self.write(STATE_T1, '{"id": "T-1", "hand": true}\n')
        d = self.result("post", "--kind", "shell")
        self.assertEqual(d["action"], "block")
        self.assertIn(STATE_T1, d["message"])

    def test_post_k3_warn_gives_message(self) -> None:
        self.migrated()
        with mock.patch("keellib.gates.read_tty", return_value="accept"):
            self.assertEqual(keel.main(["--root", self.root, "gate", "set", "K3", "warn", "--reason", "x"]), 0)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "gate")
        with open(os.path.join(self.root, TASKS), "a", encoding="utf-8") as f:
            f.write("新" * 501 + "\n")
        d = self.result("post", "--kind", "edit", "--path", TASKS)
        self.assertEqual(d["action"], "allow")
        self.assertIn("K3", d["message"])

    def test_post_clean_is_silent(self) -> None:
        self.migrated()
        self.assertEqual(self.event("post", "--kind", "edit", "--path", "src/a.py"), "")

    def test_post_runs_flag_lint_without_devdocs(self) -> None:
        r = self.skill_repo()
        d = self.result("post", "--kind", "edit", "--path", "skills/x/SKILL.md", root=r)
        self.assertEqual(d["action"], "allow")
        self.assertIn("skill-lint:", d["message"])

    def test_post_shell_skips_flag_lint(self) -> None:
        r = self.skill_repo()
        self.assertNotIn("skill-lint:", self.event("post", "--kind", "shell", "--path", "skills/x/SKILL.md", root=r))

    # SessionStart
    def test_session_start_writes_shim_and_layout(self) -> None:
        self.migrated()
        self.event("session-start")
        with open(os.path.join(self.root, ".keel", "bin", "keel"), encoding="utf-8") as f:
            plugin = os.path.abspath(os.path.join(SCRIPTS, "..", "..", ".."))
            self.assertIn(os.path.join(plugin, "skills", "shared", "scripts", "keel.py"), f.read())
        self.write(TASKS, "---\nspec_version: tasks.v2\n---\n", root=self.make_unmigrated())
        d = self.result("session-start", root=self.unmigrated)
        self.assertIn(install.UNMIGRATED, d["message"])
        self.assertTrue(os.path.isfile(os.path.join(self.unmigrated, ".keel", "bin", "keel")))

    def make_unmigrated(self) -> str:
        self.unmigrated = make_project(os.path.join(self._t.name, "old"))
        return self.unmigrated

    def test_event_fails_open(self) -> None:
        rc, out, err = run_keel(self.root, "event", "pre", "--kind", "edit")
        self.assertEqual((rc, err), (0, ""))
        with mock.patch("keellib.events.pre", side_effect=RuntimeError("boom")), \
                mock.patch("builtins.print") as p:
            self.assertEqual(keel.main(["--root", self.root, "event", "pre", "--kind", "shell", "--command", "x"]), 0)
            p.assert_not_called()
        with open(os.path.join(self.root, ".keel", "gate-log.jsonl"), encoding="utf-8") as f:
            self.assertIn("hook-error", f.read())


if __name__ == "__main__":
    unittest.main()
