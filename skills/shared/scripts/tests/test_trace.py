"""keel trace：追溯缺口。"""
import json
import tempfile
import unittest

from helpers import CHAIN, add_card, git, make_project, run_keel, start_requirement

from keellib import trace
from keellib.store import Project


class TraceTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_project(self._tmp.name)
        start_requirement(self.root)

    def ok(self, *args: str, stdin: "str | None" = None) -> str:
        code, out, err = run_keel(self.root, *args, stdin=stdin)
        self.assertEqual(code, 0, err)
        return out.strip()

    def add(self, *items: "dict[str, str | list[str]]") -> None:
        self.ok("add", stdin=json.dumps(items))

    def case(self, ac: str, **fields: str) -> None:
        self.add({"kind": "case", "level": "unit", "acs": [ac], "scenario": "s", "input": "i", "expected": "e",
                  "priority": "P1", **fields})

    def done(self, tid: str) -> None:
        self.ok("task", "set", tid, "--test-exempt-reason", "纯配置", "--status", "已完成")

    def gaps(self) -> "dict[str, list[str]]":
        return trace.gaps(Project.find(self.root))

    def test_gaps(self) -> None:
        self.done(add_card(self.root))  # F-1 → REQ-1 → AC-1，卡已完成
        self.case("AC-1")               # TC-1 没填实现位置
        self.add({"kind": "goal", "title": "空目标", "priority": "P2"},
                 {"kind": "req", "goal": "F-1", "type": "非功能", "title": "空需求"},
                 {"kind": "ac", "req": "REQ-1", "subject": "系统", "response": "记日志", "verify": "看日志"})
        self.assertEqual(list(self.gaps().items()), [
            ("没有 REQ", ["F-2"]), ("没有 AC", ["REQ-2"]), ("确认步骤没有失败 AC", []), ("没有用例", ["AC-2"]), ("没有任务卡", ["AC-2"]),
            ("没有填实现位置", ["TC-1"])])
        code, out, err = run_keel(self.root, "trace")
        self.assertEqual((code, out), (1, "没有 REQ：F-2\n没有 AC：REQ-2\n没有用例：AC-2\n没有任务卡：AC-2\n没有填实现位置：TC-1\n"), err)

    def test_tiered_ac_needs_no_case(self) -> None:
        add_card(self.root)
        self.ok("set", "AC-1", stdin='{"tier": "可执行"}')
        self.assertEqual(self.gaps()["没有用例"], [])

    def test_cancelled_card_is_not_coverage(self) -> None:
        add_card(self.root)
        self.ok("task", "set", "T-1", "--status", "已取消", "--cancel-reason", "不做了")
        self.assertEqual(self.gaps()["没有任务卡"], ["AC-1"])

    def test_clean(self) -> None:
        self.add(*CHAIN)
        self.case("AC-1", impl="tests/test_a.py::test_x")
        self.done(add_card(self.root, refs=["AC-1"]))
        self.assertEqual(self.ok("trace"), "无缺口")

    def test_check_step_needs_failure_ac(self) -> None:
        """步骤以「系统确认」开头，要有 AC 挂在这一步上；别的说法不判断。"""
        self.add({"kind": "goal", "ref": "@f", "title": "目标", "priority": "P0"},
                 {"kind": "req", "ref": "@r", "goal": "@f", "type": "功能", "title": "登录", "actor": "用户", "steps": [
                     {"text": "用户提交密码"}, {"ref": "@a", "text": "系统确认密码正确"}, {"text": "系统确认账号没有锁定"},
                     {"text": "用户点击后，系统确认收到"}]},
                 {"kind": "ac", "req": "@r", "at": "@a", "subject": "系统", "response": "拒绝登录", "verify": "测试"})
        self.assertIn("确认步骤没有失败 AC：REQ-1 s3\n", run_keel(self.root, "trace")[1])

    def test_gap_covering_all_acs_is_summed_up(self) -> None:
        """需求刚写完时每条 AC 都没有用例和卡，逐条列会淹没别的缺口。"""
        ac = {"kind": "ac", "req": "REQ-1", "subject": "系统", "response": "记日志", "verify": "看日志"}
        self.add(*CHAIN, ac, {**ac, "tier": "可执行"}, {"kind": "goal", "title": "空目标", "priority": "P2"})
        self.assertEqual(run_keel(self.root, "trace")[1], "没有 REQ：F-2\n没有用例：全部 2 条行为型 AC\n没有任务卡：全部 3 条 AC\n")
        self.ok("doc", "new", "requirements")
        with open(self.root + "/docs/devdocs/01-requirements.md", encoding="utf-8") as f:
            self.assertIn("\n未覆盖：全部 2 条行为型 AC 没有用例；全部 3 条 AC 没有任务卡；F-2 没有 REQ\n", f.read())
        self.case("AC-1")
        self.assertIn("没有用例：AC-2\n", run_keel(self.root, "trace")[1])

    def test_unreadable_record_refused(self) -> None:
        add_card(self.root)
        with open(self.root + "/docs/devdocs/state/acs/AC-9.json", "w") as f:
            f.write("{")
        code, out, err = run_keel(self.root, "trace")
        self.assertEqual((code, out), (3, ""), err)
        self.assertIn("AC-9.json", err)

    def test_no_requirement_refused(self) -> None:
        git(self.root, "checkout", "-q", "main")
        code, out, err = run_keel(self.root, "trace")
        self.assertEqual((code, out), (3, ""), err)
        self.assertIn("当前没有进行中的需求", err)

    def test_child_worktree_reads_ledger(self) -> None:
        add_card(self.root)
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "card")
        with tempfile.TemporaryDirectory() as tmp:
            git(self.root, "worktree", "add", "-q", "-b", "feat/child", tmp + "/child")
            code, out, err = run_keel(tmp + "/child", "trace")
            self.assertEqual((code, out), (1, "没有用例：AC-1\n"), err)

    def test_uninitialized_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run_keel(make_project(tmp), "trace")
        self.assertEqual((code, out), (3, ""), err)
        self.assertIn("keel init", err)


if __name__ == "__main__":
    unittest.main()
