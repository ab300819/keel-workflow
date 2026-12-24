import json
import os
import tempfile
import unittest
from datetime import date
from typing import Any

from helpers import add_record, git, make_guarded, make_project, run_keel, start_requirement, try_git

TODAY = date.today().isoformat()
RECORDS = "docs/devdocs/records/backlog"


def bl(slug: str) -> str:
    return f"BL-{TODAY}-{slug}"


class BacklogTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(os.path.join(self._t.name, "p"))
        start_requirement(self.root)

    def keel(self, *args: str, rc: int = 0, root: str = "") -> str:
        """rc=0 返回 stdout，否则返回 stderr。"""
        code, out, err = run_keel(root or self.root, "backlog", *args)
        self.assertEqual(code, rc, out + err)
        return err if rc else out.strip()

    def park(self, slug: str, *extra: str, rc: int = 0, root: str = "") -> str:
        return self.keel("park", "--slug", slug, "--note", "n", "--by", "verify", *extra, rc=rc, root=root)

    def rec(self, rid: str, root: str = "") -> "dict[str, Any]":
        rec: dict[str, Any] = json.loads(self.keel("get", rid, root=root))
        return rec

    def test_park_on_main_and_requirement(self) -> None:
        adr = add_record(self.root, "adr", "session")
        rid = self.park("export-csv", "--origin", "某篇文章", "--related", f"{adr}, ")
        self.assertEqual(rid, bl("export-csv"))
        e = self.rec(rid)
        self.assertEqual((e["requirement"], e["origin"], e["related_ids"], e["status"], e["created_by_skill"]),
                         ("feat/x", "某篇文章", [adr], "parked", "verify"))
        self.assertTrue(os.path.isfile(os.path.join(self.root, RECORDS, rid + ".json")))
        # 主分支：来源为空，提交过得了钩子（K8）
        root = make_guarded(os.path.join(self._t.name, "g"))
        rid = self.park("export-csv", root=root)
        self.assertIsNone(self.rec(rid, root)["requirement"])
        self.assertIsNone(self.rec(rid, root)["origin"])
        git(root, "add", "-A")
        p = try_git(root, "commit", "-qm", "park")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(f"{RECORDS}/{rid}.json", git(root, "ls-files"))

    def test_requirement_empty_on_main_with_leftover_state(self) -> None:
        """req start 后没提交就切回主分支，未跟踪的 state/ 会跟着过来。"""
        root = make_guarded(os.path.join(self._t.name, "g"))
        git(root, "checkout", "-q", "-b", "feat/y")
        self.assertEqual(run_keel(root, "req", "start", "--title", "x")[0], 0)

        def sources(slug: str) -> "list[Any]":
            ids = (self.park(slug, root=root), add_record(root, "bug", slug))
            return [json.loads(run_keel(root, "get", rid)[1])["requirement"] for rid in ids]

        self.assertEqual(sources("on-branch"), ["feat/y", "feat/y"])
        git(root, "checkout", "-q", "main")
        self.assertTrue(os.path.isfile(os.path.join(root, "docs/devdocs/state/meta.json")))
        self.assertEqual(sources("on-main"), [None, None])
        git(root, "checkout", "-q", "-b", "feat/y-child")
        self.assertEqual(sources("on-child"), ["feat/y", "feat/y"])

    def test_same_requirement_twice_ok(self) -> None:
        self.assertEqual([self.park("abc"), self.park("abc"), self.park("other")], [bl("abc"), bl("abc-2"), bl("other")])

    def test_target_id_forms(self) -> None:
        adr, bug = add_record(self.root, "adr", "session"), add_record(self.root, "bug", "crash")
        os.makedirs(os.path.join(self.root, "docs/devdocs/patterns"))
        pattern = os.path.join(self.root, "docs/devdocs/patterns/retry.md")
        with open(pattern, "w", encoding="utf-8") as f:
            f.write("# 重试\n")
        rid = self.park("abc")
        for target, why in (("F-1", "需求级"), ("T-12", "需求级"), (f"ADR-{TODAY}-nope", "不存在"),
                            (rid, "不能填在这里"), ("patterns/nope.md", "不存在"), ("patterns/../00-baseline.md", "不存在"),
                            ("docs/devdocs/patterns/nope.md", "不存在"),
                            ("", "必填")):
            with self.subTest(target=target):
                err = self.keel("reactivate", rid, "--target-flow", "f", "--target-id", target, rc=1)
                self.assertIn("`target_id`", err)
                self.assertIn(why, err)
        self.assertEqual(self.rec(rid)["status"], "parked")
        for n, target in enumerate((adr, bug, "patterns/retry.md", "feat/export-F-1")):
            rid = self.park(f"ok-{n}")
            self.keel("reactivate", rid, "--target-flow", "f", "--target-id", target)
            self.assertEqual((self.rec(rid)["status"], self.rec(rid)["target_id"]), ("reactivated", target))
        rid = self.park("full-path")
        self.keel("reactivate", rid, "--target-flow", "f", "--target-id", "docs/devdocs/patterns/retry.md")
        self.assertEqual(self.rec(rid)["target_id"], "patterns/retry.md")
        # 通用命令走同一套校验；经验文件以后删掉，不影响改别的字段
        item = {"slug": "abc", "note": "n", "created_by_skill": "x", "target_id": "patterns/nope.md"}
        code, _, err = run_keel(self.root, "add", "backlog", stdin=json.dumps(item))
        self.assertEqual(code, 1)
        self.assertIn("patterns/nope.md 不存在", err)
        os.remove(pattern)
        self.assertEqual(run_keel(self.root, "set", bl("ok-2"), stdin='{"note": "改"}')[0], 0)

    def test_requirement_level_ids_rejected(self) -> None:
        self.assertIn("需求级", self.park("abc", "--related", "F-1", rc=1))
        self.assertIn("需求级", self.keel("park", "--slug", "abc", "--note", "见 T-3", "--by", "verify", rc=1))

    def test_transitions_only_from_parked(self) -> None:
        rid = self.park("abc")
        self.keel("close", rid, "--reason", "r")
        for args in (("reactivate", rid, "--target-flow", "f", "--target-id", "feat/y"), ("note", rid, "--note", "x"),
                     ("close", rid, "--reason", "r2")):
            self.assertIn("只能从 parked 迁出", self.keel(*args, rc=1))
        code, _, err = run_keel(self.root, "set", rid, stdin='{"status": "parked"}')
        self.assertEqual(code, 1)
        self.assertIn("只能从 parked 迁出", err)

    def test_supersede_and_missing(self) -> None:
        a, b = self.park("abc"), self.park("other")
        self.keel("supersede", a, "--by-id", a, rc=1)
        self.keel("supersede", a, "--by-id", b)
        self.assertEqual((self.rec(a)["status"], self.rec(a)["superseded_by"]), ("superseded", b))
        self.assertIn("不存在", self.keel("get", bl("nope"), rc=1))

    def test_only_backlog_ids_accepted(self) -> None:
        adr = add_record(self.root, "adr", "session")
        for rid in (adr, "F-01#1", "../" + bl("abc"), bl("abc") + "\n"):
            self.keel("get", rid, rc=2)
            self.keel("close", rid, "--reason", "r", rc=2)

    def test_list(self) -> None:
        self.park("abc")
        self.keel("close", self.park("other"), "--reason", "r")
        out = self.keel("list", "--status", "parked").splitlines()
        self.assertEqual(out[0], f"{bl('abc')} · parked · n")
        self.assertEqual(len(out), 2)
        self.assertTrue(out[1].startswith("# 扫描 2 个文件，无法识别 0 个"))
        self.assertEqual(len(self.keel("list", "--status", "parked,closed").splitlines()), 3)
        self.assertIn("r · verify", self.keel("list", "--fields", "reason,created_by_skill"))
        d = os.path.join(self.root, RECORDS)
        os.rename(os.path.join(d, bl("abc") + ".json"), os.path.join(d, bl("moved") + ".json"))
        self.assertIn("无法识别 1 个", self.keel("list"))

    def test_note_cap(self) -> None:
        rid = self.park("abc")
        self.keel("note", rid, "--note", "字" * 201, rc=1)
        self.keel("note", rid, "--note", "字" * 200)


if __name__ == "__main__":
    unittest.main()
