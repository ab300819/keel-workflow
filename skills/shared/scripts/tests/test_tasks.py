import json
import os
import subprocess
import sys
import tempfile
import unittest
from typing import Any
from unittest import mock

from helpers import CHAIN, CLEAN_ENV, KEEL, add_card, add_record, card_record, git, make_project, run_keel, start_requirement
import keel  # noqa: E402  须在 helpers 把 scripts 加进 sys.path 之后
from keellib import store, tasks
from keellib.common import dump


CARD = {"title": "x", "description": "做 x"}


class TaskTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(self._t.name)
        start_requirement(self.root)
        self.p = store.Project(self.root)
        self.bug = add_record(self.root, "bug", "login-500")

    def seed(self, *nums: int) -> None:
        with self.p.lock():
            for n in nums:
                t = card_record(f"T-{n}", [self.bug])
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-{n}.json", dump(t))

    def path(self, tid: str) -> str:
        return os.path.join(self.root, tasks.TASKS_REL, tid + ".json")

    def raw(self, tid: str) -> bytes:
        with open(self.path(tid), "rb") as f:
            return f.read()

    def keel(self, *args: str, data: Any = None, rc: int = 0) -> str:
        """rc=0 返回 stdout，否则返回 stderr。"""
        code, out, err = run_keel(self.root, *args, stdin=json.dumps(data, ensure_ascii=False))
        self.assertEqual(code, rc, out + err)
        return err if rc else out

    def card(self, tid: str) -> "dict[str, Any]":
        out: dict[str, Any] = json.loads(self.raw(tid))
        return out

    def state_files(self) -> "set[str]":
        return {f for _, _, fs in os.walk(os.path.join(self.root, store.STATE_REL)) for f in fs}

    def test_add_allocates_next_id(self) -> None:
        self.seed(7, 12)
        self.assertEqual(self.keel("task", "add", data={**CARD, "refs": [self.bug]}), "T-13\n")

    def test_mixed_batch_with_task(self) -> None:
        card = {**CARD, "kind": "task", "refs": ["@ac"]}
        before = self.state_files()
        err = self.keel("add", data=[*CHAIN, {**card, "description": ""}], rc=1)
        self.assertIn("第 4 条（task） `description`", err)
        self.assertEqual(self.state_files(), before)
        self.assertEqual(self.keel("add", data=[*CHAIN, card]), "F-1\nREQ-1\nAC-1\nT-1\n")
        t = self.card("T-1")
        self.assertEqual((t["refs"], t["status"], t["review_profile"], t["schema"]), (["AC-1"], "待开发", "fast", "keel.task.v1"))

    def test_add_group_with_dependencies(self) -> None:
        """与 keel add 同一个入口：组内用 @名字 互相依赖，成环时整组不写。"""
        one, two = {**CARD, "ref": "@one", "refs": [self.bug]}, {**CARD, "refs": [self.bug], "depends_on": ["@one"]}
        self.assertEqual(self.keel("task", "add", data=[one, two]), "T-1\nT-2\n")
        self.assertEqual(self.card("T-2")["depends_on"], ["T-1"])
        before = self.state_files()
        err = self.keel("add", "task", data=[{**one, "depends_on": ["@two"]}, {**two, "ref": "@two"}], rc=1)
        self.assertIn("依赖成环", err)
        self.assertIn("kind", self.keel("task", "add", data=CHAIN[0], rc=2))
        self.assertEqual(self.state_files(), before)

    def test_add_cannot_skip_flow_guards(self) -> None:
        for patch in ({"status": "已完成"}, {"status": "进行中"}, {"record": "../x"}, {"batch": "F-1"}, {"commits": []},
                      {"source": "dev-tasks"}, {"milestone": "M-1"}):
            err = self.keel("task", "add", data={**CARD, "refs": [self.bug], **patch}, rc=1)
            self.assertIn(f"`{next(iter(patch))}`", err)
        self.assertFalse(os.path.exists(self.path("T-1")))

    def test_refs_rules(self) -> None:
        self.keel("add", data=CHAIN)
        self.keel("add", data=CHAIN)
        adr = add_record(self.root, "adr", "new-way")
        for refs in ([], None, ["F-1"], ["REQ-1"], [adr], ["AC-9"], ["AC-1", "AC-2"]):
            self.assertIn("`refs`", self.keel("task", "add", data={**CARD, "refs": refs}, rc=1), refs)
        self.keel("task", "add", data={**CARD, "refs": ["AC-1", self.bug]})
        self.assertIn("`refs`", self.keel("set", "T-1", data={"refs": ["AC-1", "AC-2"]}, rc=1))
        self.assertEqual(self.card("T-1")["refs"], ["AC-1", self.bug])

    def test_batch_derived(self) -> None:
        f_card = add_card(self.root)
        bug_card = add_card(self.root, refs=[self.bug])
        self.assertEqual([self.card(t)["batch"] for t in (f_card, bug_card)], ["F-1", bug_card])
        self.assertEqual([tasks.goal_of(self.p, self.card(t)) for t in (f_card, bug_card)], ["F-1", None])
        self.keel("set", bug_card, data={"refs": ["AC-1"]})
        self.assertEqual(self.card(bug_card)["batch"], "F-1")
        self.assertIn("`batch`", self.keel("set", bug_card, data={"batch": "F-1"}, rc=1))
        self.assertEqual(run_keel(self.root, "task", "set", bug_card, "--batch", "F-1")[0], 2)

    def test_batch_follows_goal_change(self) -> None:
        """AC 或 REQ 换到别的 F，引用它们的卡跟着换审查组；会让一张卡跨两个 F 时拒绝。"""
        for _ in range(2):
            self.keel("add", data=CHAIN)
        add_card(self.root, refs=["AC-1"])
        self.keel("set", "REQ-1", data={"goal": "F-2"})
        self.assertEqual(self.card("T-1")["batch"], "F-2")
        self.keel("set", "T-1", data={"refs": ["AC-1", "AC-2"]})
        self.assertIn("会让 T-1 失效 `refs`", self.keel("set", "REQ-1", data={"goal": "F-1"}, rc=1))
        self.keel("add", "req", data={**CHAIN[1], "goal": "F-1"})
        self.assertIn("会让 T-1 失效 `refs`", self.keel("set", "AC-2", data={"req": "REQ-3"}, rc=1))
        self.keel("set", "T-1", data={"refs": ["AC-2"]})
        self.keel("set", "AC-2", data={"req": "REQ-3"})
        self.assertEqual(self.card("T-1")["batch"], "F-1")
        git(self.root, "add", "-A")
        self.assertEqual(run_keel(self.root, "check", "--staged"), (0, "", ""))

    def test_content_and_flow_fields_have_one_entry(self) -> None:
        self.seed(1)
        self.keel("set", "T-1", data={"title": "新标题", "files": ["src/a.py"], "steps": ["写测试", "实现"], "test_notes": "单测"})
        t = self.card("T-1")
        self.assertEqual((t["title"], t["files"], t["steps"]), ("新标题", ["src/a.py"], ["写测试", "实现"]))
        self.assertNotEqual(t["updated_at"], "2026-12-23")
        for field in ("status", "record", "review_profile", "superseded_by"):
            err = self.keel("set", "T-1", data={field: "已完成"}, rc=1)
            self.assertIn(f"`{field}`", err)
            self.assertIn("keel task set T-1", err)
        self.assertEqual(self.card("T-1"), t)
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--title", "y")[0], 2)
        self.assertIn("已取消", self.keel("rm", "T-1", rc=2))

    def test_group_and_progress_still_work(self) -> None:
        self.keel("add", data=[*CHAIN, {**CARD, "kind": "task", "ref": "@a", "refs": ["@ac"]},
                               {**CARD, "kind": "task", "refs": ["@ac"], "depends_on": ["@a"]}])
        self.assertEqual(self._groups(), ["F-1 · 成员 2 [T-1, T-2] · 待开发 2 · 未提交 T-1、T-2 · ready=false"])
        self.assertEqual(self._plan("T-2")[1].splitlines(), ["T-1 · 待开发 · 补入依赖", "T-2 · 待开发 · 目标", "# 共 2 张"])
        self.assertEqual(self.keel("task", "list", "--ready", "--fields", "id").splitlines()[:-1], ["T-1"])
        self.assertIn("可开工 T-1", json.loads(self.keel("event", "session-start"))["message"])
        self.assertIn("T-2", self.keel("list", "task", "--batch", "F-1"))

    def _seed_cycle(self, a: str, b: str) -> None:
        with self.p.lock():
            for x, y in ((a, b), (b, a)):
                t = card_record(x, [self.bug], depends_on=[y])
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/{x}.json", dump(t))

    def test_set_depends_rejects_cycle_through_self(self) -> None:
        self.seed(3, 5)
        self.assertEqual(run_keel(self.root, "task", "set", "T-3", "--depends", "T-5")[0], 0)
        before = self.raw("T-5")
        rc, _, err = run_keel(self.root, "task", "set", "T-5", "--depends", "T-3")
        self.assertEqual(rc, 1)
        self.assertTrue("T-5 → T-3 → T-5" in err or "T-3 → T-5 → T-3" in err, err)
        self.assertEqual(self.raw("T-5"), before)

    def test_existing_cycle_does_not_block_unrelated_write(self) -> None:
        self._seed_cycle("T-1", "T-2")
        self.seed(9)
        self.assertEqual(run_keel(self.root, "task", "set", "T-9", "--status", "进行中")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "commit", "T-1", "repo@abcdef1", "--note", "x")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "set", "T-9", "--depends", "T-1")[0], 0)

    def test_set_depends_rejects_self_cycle(self) -> None:
        self.seed(3)
        before = self.raw("T-3")
        self.assertNotEqual(run_keel(self.root, "task", "set", "T-3", "--depends", "T-3")[0], 0)
        self.assertEqual(self.raw("T-3"), before)

    def test_list_cycles_reports_all(self) -> None:
        self._seed_cycle("T-1", "T-2")
        self._force_status("T-2", "已完成")
        rc, out, _ = run_keel(self.root, "task", "list", "--cycles")
        self.assertEqual(rc, 1)
        self.assertIn("T-1 → T-2 → T-1", out)
        self.seed(7)
        os.remove(self.path("T-1"))
        os.remove(self.path("T-2"))
        rc, out, _ = run_keel(self.root, "task", "list", "--cycles")
        self.assertEqual((rc, out.strip()), (0, "# 无依赖环"))

    def test_set_superseded_blocks_in_progress(self) -> None:
        self.seed(1)
        adr = add_record(self.root, "adr", "new-way")
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--superseded-by", adr)[0], 0)
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--status", "进行中")
        self.assertEqual(rc, 1)
        self.assertIn(adr, err)
        self.assertIn("(a)", err)
        self.assertEqual(json.loads(self.raw("T-1"))["status"], "待开发")
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--status", "已完成")
        self.assertNotIn("已失效", err)
        self.seed(2)
        rc, _, err = run_keel(self.root, "task", "set", "T-2", "--superseded-by", "T-9", "--status", "进行中")
        self.assertEqual((rc, "T-9" in err), (1, True))
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--superseded-by", "")[0], 0)
        self.assertIsNone(json.loads(self.raw("T-1"))["superseded_by"])
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--status", "进行中")[0], 0)

    def test_parse_spec(self) -> None:
        self.assertEqual(tasks.parse_spec("T-1~T-3,T-8"), ["T-1", "T-2", "T-3", "T-8"])
        with self.assertRaises(store.KeelError) as cm:
            tasks.parse_spec("F-1")
        self.assertEqual(cm.exception.code, 2)

    def _plan(self, *args: str) -> tuple[int, str, str]:
        return run_keel(self.root, "task", "list", "--plan", *args)

    def _force_status(self, tid: str, status: str) -> None:
        t = json.loads(self.raw(tid))
        t["status"] = status  # 绕过完成门，只造队列场景
        with self.p.lock():
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/{tid}.json", dump(t))

    def _dep(self, tid: str, *deps: str, status: str | None = None) -> None:
        extra = ["--status", status] if status else []
        self.assertEqual(run_keel(self.root, "task", "set", tid, "--depends", ",".join(deps), *extra)[0], 0)

    def test_plan_closure_topo(self) -> None:
        self.seed(2, 3, 5)
        self._dep("T-3", "T-2")
        self._dep("T-5", "T-3")
        self._force_status("T-2", "已完成")
        rc, out, _ = self._plan("T-5")
        self.assertEqual(rc, 0)
        self.assertEqual(out.strip().splitlines(),
                         ["T-3 · 待开发 · 补入依赖", "T-5 · 待开发 · 目标", "# 共 2 张"])

    def test_plan_marks_in_progress_dep(self) -> None:
        self.seed(3, 5)
        self._dep("T-5", "T-3")
        self.assertEqual(run_keel(self.root, "task", "set", "T-3", "--status", "进行中")[0], 0)
        _, out, _ = self._plan("T-5")
        self.assertIn("T-3 · 进行中 · 补入依赖 · 进行中依赖", out)

    def test_plan_no_spec_takes_open_cards(self) -> None:
        self.seed(1, 2, 3)
        self.assertEqual(run_keel(self.root, "task", "set", "T-2", "--status", "进行中")[0], 0)
        self._force_status("T-3", "已完成")
        rc, out, _ = self._plan()
        self.assertEqual(rc, 0)
        self.assertEqual(out.strip().splitlines(), ["T-1 · 待开发 · 目标", "T-2 · 进行中 · 目标", "# 共 2 张"])

    def test_plan_rejects_superseded_in_queue(self) -> None:
        self.seed(3, 5)
        self._dep("T-5", "T-3")
        adr = add_record(self.root, "adr", "new-way")
        self.assertEqual(run_keel(self.root, "task", "set", "T-3", "--superseded-by", adr)[0], 0)
        rc, out, err = self._plan("T-5")
        self.assertEqual((rc, out), (1, ""))
        self.assertIn("T-3", err)
        self.assertIn(adr, err)

    def test_plan_cycle_in_closure(self) -> None:
        self._seed_cycle("T-1", "T-2")
        rc, out, err = self._plan("T-1")
        self.assertEqual((rc, out), (1, ""))
        self.assertIn("T-1 → T-2 → T-1", err)

    def test_plan_missing_dep_and_modes_exclusive(self) -> None:
        self.seed(1)
        t = json.loads(self.raw("T-1"))
        t["depends_on"] = ["T-99"]  # set 会拒绝不存在的依赖，直接写盘造场景
        with self.p.lock():
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(t))
        rc, _, err = self._plan("T-1")
        self.assertEqual(rc, 1)
        self.assertIn("T-99", err)
        self.assertEqual(run_keel(self.root, "task", "list", "--plan", "--ready")[0], 2)

    def _write_cards(self, deps: dict[str, list[str]]) -> None:
        with self.p.lock():
            for tid, ds in deps.items():
                t = card_record(tid, [self.bug], depends_on=ds)
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/{tid}.json", dump(t))

    def _bad_file(self) -> None:
        with open(self.path("T-99"), "w", encoding="utf-8") as f:
            f.write("{broken")

    def test_plan_matches_zero_padded_ids(self) -> None:
        self._write_cards({"T-01": [], "T-02": ["T-01"]})
        rc, out, err = self._plan("T-2")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.strip().splitlines(), ["T-01 · 待开发 · 补入依赖", "T-02 · 待开发 · 目标", "# 共 2 张"])
        rc, out, err = self._plan("T-1~T-2")
        self.assertEqual((rc, out.strip().splitlines()[-1]), (0, "# 共 2 张"), err)
        self.assertIn("T-01 · 待开发 · 目标", out)

    def test_plan_and_cycles_reject_unreadable_file(self) -> None:
        self.seed(1)
        self._bad_file()
        for args in ((), ("T-1",)):
            rc, out, err = self._plan(*args)
            self.assertEqual((rc, out), (1, ""))
            self.assertIn("T-99.json", err)
        rc, out, err = run_keel(self.root, "task", "list", "--cycles")
        self.assertEqual((rc, out), (1, ""))
        self.assertIn("T-99.json", err)

    def test_plan_tolerates_duplicate_depends(self) -> None:
        self._write_cards({"T-1": [], "T-2": ["T-1", "T-1"]})
        rc, out, err = self._plan("T-2")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.strip().splitlines(), ["T-1 · 待开发 · 补入依赖", "T-2 · 待开发 · 目标", "# 共 2 张"])

    def test_set_depends_dedupes_keeping_order(self) -> None:
        self.seed(1, 2, 3)
        self.assertEqual(run_keel(self.root, "task", "set", "T-3", "--depends", "T-2,T-1,T-2")[0], 0)
        self.assertEqual(json.loads(self.raw("T-3"))["depends_on"], ["T-2", "T-1"])

    def test_cycles_reports_shared_node_members(self) -> None:
        self._write_cards({"T-1": ["T-2", "T-3"], "T-2": ["T-1"], "T-3": ["T-2"]})
        rc, out, _ = run_keel(self.root, "task", "list", "--cycles")
        self.assertEqual(rc, 1)
        self.assertEqual(len(out.strip().splitlines()), 1)
        self.assertIn("成员 T-1、T-2、T-3", out)
        rc, _, err = self._plan("T-1")
        self.assertEqual(rc, 1)
        self.assertIn("T-3", err)

    def test_set_depends_rejects_cycle_through_shared_node(self) -> None:
        self._write_cards({"T-2": ["T-3"], "T-3": [], "T-4": ["T-2", "T-3"]})
        rc, _, err = run_keel(self.root, "task", "set", "T-3", "--depends", "T-4")
        self.assertEqual(rc, 1)
        self.assertIn("依赖成环", err)

    def test_find_cycles_deep_chain_no_recursion_error(self) -> None:
        graph = {f"T-{i}": {"id": f"T-{i}", "depends_on": [f"T-{i + 1}"] if i < 2000 else []} for i in range(1, 2001)}
        self.assertEqual(tasks.find_cycles(graph), [])
        self.assertEqual(tasks.find_cycles(graph, start="T-1"), [])
        graph["T-2000"]["depends_on"] = ["T-1"]
        self.assertEqual(len(tasks.find_cycles(graph)), 1)
        self.assertEqual(len(tasks.find_cycles(graph, start="T-7")[0]), 2001)

    def test_plan_multiple_specs_deduped(self) -> None:
        self.seed(1, 2, 3)
        self._dep("T-3", "T-1")
        rc, out, err = self._plan("T-1", "T-3", "T-1~T-2")
        self.assertEqual(rc, 0, err)
        self.assertEqual(self._plan("T-1", "T-3", "--plan", "T-1~T-2")[1], out)
        self.assertEqual(out.strip().splitlines(),
                         ["T-1 · 待开发 · 目标", "T-2 · 待开发 · 目标", "T-3 · 待开发 · 目标", "# 共 3 张"])

    def test_plan_exact_id_beats_numeric_and_ambiguity_rejected(self) -> None:
        self._write_cards({"T-1": [], "T-01": []})
        rc, out, err = self._plan("T-1")
        self.assertEqual((rc, out.strip().splitlines()), (0, ["T-1 · 待开发 · 目标", "# 共 1 张"]), err)
        rc, out, err = self._plan("T-01")
        self.assertEqual((rc, out.strip().splitlines()), (0, ["T-01 · 待开发 · 目标", "# 共 1 张"]), err)
        rc, _, err = self._plan("T-01~T-01")
        self.assertEqual(rc, 2)
        self.assertIn("T-01", err)
        self._write_cards({"T-002": [], "T-02": []})
        rc, _, err = self._plan("T-2")
        self.assertEqual(rc, 2)
        self.assertIn("T-002", err)

    def test_illegal_id_file_counts_as_bad(self) -> None:
        self.seed(1)
        with open(self.path("oops"), "w", encoding="utf-8") as f:
            f.write('{"id":"oops"}')
        for args in (("task", "list", "--cycles"), ("task", "list", "--plan"), ("task", "groups")):
            rc, _, err = run_keel(self.root, *args)
            self.assertEqual(rc, 1, args)
            self.assertIn("oops.json", err)

    def test_numeric_order_for_padded_ids(self) -> None:
        self._write_cards({"T-10": [], "T-001": []})
        _, out, _ = self._plan()
        self.assertEqual(out.strip().splitlines()[:2], ["T-001 · 待开发 · 目标", "T-10 · 待开发 · 目标"])

    def test_superseded_by_must_exist(self) -> None:
        self.seed(1, 2)
        bug = add_record(self.root, "bug", "login-500")
        for bad in ("X-1", "T-9", "T-1", "ADR-15", "ADR-2026-01-01-none", bug):
            rc, _, err = run_keel(self.root, "task", "set", "T-1", "--superseded-by", bad)
            self.assertEqual((rc, "superseded_by" in err), (1, True), bad)
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--superseded-by", "T-2")[0], 0)

    def test_cancelled(self) -> None:
        self.seed(1, 2, 3)
        self._dep("T-2", "T-1")
        before = self.raw("T-1")
        for extra in ((), ("--cancel-reason", " ")):
            rc, _, err = run_keel(self.root, "task", "set", "T-1", "--status", "已取消", *extra)
            self.assertEqual((rc, "cancel_reason" in err), (1, True), err)
        self.assertEqual(self.raw("T-1"), before)
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--status", "已取消", "--cancel-reason", "需求撤了")
        self.assertEqual(rc, 0, err)
        rc, out, err = run_keel(self.root, "task", "list", "--ready", "--fields", "id")
        self.assertEqual((rc, out.splitlines()[:-1]), (0, ["T-3"]))
        self.assertIn("T-2 依赖的 T-1 已取消", err)
        rc, out, err = self._plan("T-2")  # 取消的卡没人会做，不能当依赖补进队列
        self.assertEqual((rc, out), (1, ""))
        self.assertIn("T-2 依赖的 T-1 已取消", err)
        rc, out, _ = self._plan("T-1,T-3")
        self.assertEqual((rc, out.strip().splitlines()), (0, ["T-3 · 待开发 · 目标", "# 共 1 张"]))

    def test_set_multiple_fields_atomic(self) -> None:
        self.seed(1)
        rc = run_keel(self.root, "task", "set", "T-1", "--status", "review_pending",
                      "--due", "2026-11-30", "--pending-reason", "deferred-fast", "--test-exempt-reason", "夹具")[0]
        self.assertEqual(rc, 0)
        before = self.raw("T-1")
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--layer", "x", "--profile", "乱写")[0], 1)
        self.assertEqual(self.raw("T-1"), before)

    def test_concurrent_set_keeps_both(self) -> None:
        self.seed(1)
        cmds = [["--due", "2026-12-31"], ["--layer", "core"]]
        ps = [subprocess.Popen([sys.executable, KEEL, "--root", self.root, "task", "set", "T-1", *c],
                               env=CLEAN_ENV, stderr=subprocess.PIPE, text=True) for c in cmds]
        for p in ps:
            self.assertEqual(p.wait(), 0, p.stderr.read() if p.stderr else "")
        t = json.loads(self.raw("T-1"))
        self.assertEqual((t["due"], t["layer"]), ("2026-12-31", "core"))

    def test_list_reports_unreadable(self) -> None:
        self.seed(1)
        with open(os.path.join(self.root, tasks.TASKS_REL, "bad.json"), "w") as f:
            f.write("{")
        rc, out, _ = run_keel(self.root, "task", "list")
        self.assertEqual(rc, 0)
        last = out.strip().splitlines()[-1]
        self.assertIn("无法识别 1 个", last)
        self.assertIn("bad.json", last)

    def test_list_fields(self) -> None:
        self.seed(1)
        rc, _, err = run_keel(self.root, "task", "list", "--fields", "id,nope")
        self.assertEqual(rc, 2)
        self.assertIn("nope", err)
        _, out, _ = run_keel(self.root, "task", "list", "--fields", "id,status")
        self.assertEqual(out.splitlines()[:-1], ["T-1 · 待开发"])

    def test_list_ready(self) -> None:
        spec = {1: ("待开发", []), 2: ("待开发", ["T-3", "T-4"]), 3: ("已完成", []), 4: ("review_pending", []),
                5: ("待开发", ["T-6"]), 6: ("review_pending", []), 7: ("待开发", ["T-1"]),
                8: ("待开发", ["T-3", "T-9"]), 9: ("进行中", [])}
        with self.p.lock():
            for n, (status, deps) in spec.items():
                t = card_record(f"T-{n}", [self.bug], status=status, depends_on=deps)
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-{n}.json", dump(t))
        rc, out, _ = run_keel(self.root, "task", "list", "--ready", "--fields", "id")
        lines = out.splitlines()
        self.assertEqual((rc, lines[:-1]), (0, ["T-1", "T-2", "T-5"]))
        self.assertIn("扫描", lines[-1])

    def test_list_ready_missing_dep_reported(self) -> None:
        with self.p.lock():
            t = card_record("T-1", [self.bug], depends_on=["T-99"])
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(t))
        rc, out, err = run_keel(self.root, "task", "list", "--ready", "--fields", "id")
        self.assertEqual((rc, out.splitlines()[:-1]), (0, []))
        self.assertIn("T-1 依赖的 T-99 不在台账", err)

    def test_session_start_progress_missing_dep_silent(self) -> None:
        with self.p.lock():
            t = card_record("T-1", [self.bug], depends_on=["T-99"])
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(t))
        rc, _, err = run_keel(self.root, "event", "session-start")
        self.assertEqual((rc, err), (0, ""))

    def test_list_ready_conflicts_status(self) -> None:
        self.seed(1)
        self.assertEqual(run_keel(self.root, "task", "list", "--ready", "--status", "待开发")[0], 2)

    def test_commit_get(self) -> None:
        self.seed(1)
        self.assertEqual(run_keel(self.root, "task", "commit", "T-1", "repo@abc1234", "--note", "n")[0], 0)
        t = json.loads(run_keel(self.root, "task", "get", "T-1")[1])
        self.assertEqual((t["status"], t["commits"][0]["ref"]), ("待开发", "repo@abc1234"))
        self.assertEqual(run_keel(self.root, "task", "get", "T-9")[0], 1)

    def test_commit_kind_cli(self) -> None:
        self.seed(1)
        self.assertEqual(run_keel(self.root, "task", "commit", "T-1", "app@abcdef1", "--note", "t", "--kind", "test")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "commit", "T-1", "app@abcdef2", "--note", "c")[0], 0)
        out = run_keel(self.root, "task", "get", "T-1")[1]
        self.assertIn('"kind": "test"', out)
        c = json.loads(out)["commits"]
        self.assertNotIn("kind", c[1])

    def test_diff_range_spans_test_and_code(self) -> None:
        self.seed(1)
        for ref, extra in (("app@aaaaaaa", ["--kind", "test"]), ("app@bbbbbbb", []), ("lib@ccccccc", [])):
            self.assertEqual(run_keel(self.root, "task", "commit", "T-1", ref, "--note", "n", *extra)[0], 0)
        rc, out, _ = run_keel(self.root, "task", "get", "T-1", "--diff-range")
        self.assertEqual((rc, out.splitlines()), (0, ["app aaaaaaa^..bbbbbbb", "lib ccccccc^..ccccccc"]))

    def test_diff_range_no_commits(self) -> None:
        self.seed(1)
        self.assertEqual(run_keel(self.root, "task", "get", "T-1", "--diff-range")[0], 1)

    def test_write_refused_when_tampered(self) -> None:
        self.seed(1)
        with open(self.path("T-1"), "a") as f:
            f.write(" ")
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--layer", "x")[0], 3)

    def test_traversal_id_rejected(self) -> None:
        rc = run_keel(self.root, "task", "set", "../../x", "--layer", "y")[0]
        self.assertEqual(rc, 2)
        self.assertFalse(os.path.exists(os.path.join(self.root, "x.json")))
        self.assertEqual(run_keel(self.root, "task", "get", "T-1\n")[0], 2)

    def test_mismatched_filename_unreadable(self) -> None:
        self.seed(1)
        os.rename(self.path("T-1"), self.path("T-2"))
        self.assertIn("无法识别 1 个", run_keel(self.root, "task", "list")[1])

    def _seed_group(self, *cards: tuple[str, str, str]) -> None:
        """(id, status, profile)，批次统一 F-1；状态直接写盘，绕过完成门。"""
        with self.p.lock():
            for tid, status, prof in cards:
                t = card_record(tid, [self.bug], batch="F-1", status=status, review_profile=prof)
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/{tid}.json", dump(t))

    def _groups(self, *args: str) -> list[str]:
        rc, out, err = run_keel(self.root, "task", "groups", *args)
        self.assertEqual(rc, 0, err)
        return out.strip().splitlines()

    def test_groups_excludes_move_counts_cancelled(self) -> None:
        self._seed_group(("T-1", "review_pending", "fast"), ("T-2", "已取消", "fast"), ("T-3", "待开发", "move"))
        self.assertEqual(self._groups(), ["F-1 · 成员 2 [T-1, T-2] · review_pending 1 / 已取消 1 · 未提交 — · ready=true"])

    def test_groups_pending_listed(self) -> None:
        self._seed_group(("T-1", "review_pending", "fast"), ("T-4", "待开发", "fast"))
        self.assertEqual(self._groups(), ["F-1 · 成员 2 [T-1, T-4] · 待开发 1 / review_pending 1 · 未提交 T-4 · ready=false"])

    def test_groups_status_filter(self) -> None:
        self._seed_group(("T-1", "review_pending", "fast"))
        with self.p.lock():
            t = card_record("T-2", [self.bug], batch="F-2", status="已完成")
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-2.json", dump(t))
        self.assertEqual(len(self._groups()), 2)
        self.assertEqual([ln.split(" · ")[0] for ln in self._groups("--status", "review_pending")], ["F-1"])

    def test_groups_all_move_batch_listed_empty(self) -> None:
        self._seed_group(("T-3", "待开发", "move"))
        self.assertEqual(self._groups(), ["F-1 · 成员 0 [] · — · 未提交 — · ready=false"])
        self.assertEqual(self._groups("--status", "review_pending"), [])

    def test_done_card_fills_bug_fix_commits(self) -> None:
        """引用 BUG 的卡转已完成时登记修复提交；多张卡累加、去重，重复执行不变。"""
        def fixed(rid: str) -> "list[str]":
            return list(json.loads(run_keel(self.root, "get", rid)[1])["fix_commits"])

        other = add_record(self.root, "bug", "logout-500")
        git(self.root, "commit", "-q", "--allow-empty", "-m", "c2")
        c1, c2 = ("app@" + git(self.root, "rev-parse", r) for r in ("HEAD~1", "HEAD"))
        for n, refs, commits in ((1, [self.bug], [c1]), (2, [self.bug, other], [c1, c2])):
            with self.p.lock():
                t = card_record(f"T-{n}", refs, test_exempt_reason="纯配置",
                                commits=[{"ref": c, "note": "n"} for c in commits])
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-{n}.json", dump(t))
        with mock.patch.object(tasks.donegate, "check", return_value=[]):
            for args, want in ((("T-1", "--status", "进行中"), ([], [])), (("T-1", "--status", "已完成"), ([c1], [])),
                               (("T-2", "--status", "review_pending"), ([c1], [])),
                               (("T-2", "--status", "已完成"), ([c1, c2], [c1, c2])),
                               (("T-2", "--layer", "后端"), ([c1, c2], [c1, c2]))):
                self.assertEqual(keel.main(["--root", self.root, "task", "set", *args]), 0)
                self.assertEqual((fixed(self.bug), fixed(other)), want)
            tasks.commit(self.p, "T-1", "app@abc1234", "补一个")  # 已完成的卡再登记也跟上
        self.assertEqual(fixed(self.bug), [c1, "app@abc1234", c2])
        self.assertEqual(run_keel(self.root, "check")[0], 0)

    def test_fix_commits_recomputed_from_cards(self) -> None:
        """BUG 的修复提交 = 主分支上已有的 + 引用它的已完成的卡现在登记的。"""
        old, shared, other, early, new = (f"app@{c * 7}" for c in "abcde")

        def fixed() -> "list[str]":
            return list(json.loads(run_keel(self.root, "get", self.bug)[1])["fix_commits"])

        def put(tid: str, status: str, *refs: str) -> None:
            """直接写卡：代替登记，以及人手删 sha 加 state accept。"""
            with self.p.lock():
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/{tid}.json", dump(card_record(
                    tid, [self.bug], status=status, commits=[{"ref": r, "note": "n"} for r in refs])))

        def save(msg: str) -> None:
            git(self.root, "add", "-A")
            git(self.root, "commit", "-qm", msg)

        def done(tid: str) -> None:
            tasks.set_fields(self.p, tid, {"status": "已完成"})

        with mock.patch.object(tasks.donegate, "check", return_value=[]):
            for committed in (True, False):
                with self.subTest(committed=committed):
                    put("T-2", "待开发")
                    put("T-1", "进行中", old, shared)
                    done("T-1")
                    self.assertEqual(fixed(), [old, shared])
                    if committed:
                        save("ledger")
                    put("T-1", "已完成", shared)
                    tasks.commit(self.p, "T-1", new, "重新登记")
                    self.assertEqual(fixed(), [shared, new])
            put("T-2", "进行中", shared, other)
            done("T-2")
            self.assertEqual(fixed(), [shared, new, other])
            tasks.set_fields(self.p, "T-2", {"status": "进行中"})  # 从已完成转走也重算
            self.assertEqual(fixed(), [shared, new])
            done("T-2")
            tasks.set_fields(self.p, "T-1", {"status": "已取消", "cancel_reason": "x"})
            self.assertEqual(fixed(), [shared, other])
            # 以前的需求修过一次，主分支上已有提交
            with self.p.lock():
                tasks.records.set_tool_field(self.p, self.bug, "fix_commits", [early])
            save("early")
            git(self.root, "branch", "-f", "main", "HEAD")
            tasks.set_fields(self.p, "T-2", {"layer": "后端"})
            self.assertEqual(fixed(), [early, shared, other])
            tasks.set_fields(self.p, "T-2", {"status": "已取消", "cancel_reason": "x"})
            self.assertEqual(fixed(), [early])
        self.assertEqual(run_keel(self.root, "check")[0], 0)

    def test_fix_commits_read_every_main_ref(self) -> None:
        """本地主分支落后或没有时，origin 上以前需求留下的修复提交也要保留。"""
        local, remote, new = (f"app@{c * 7}" for c in "abc")
        for ref, commits in (("refs/heads/main", [local]), ("refs/remotes/origin/main", [local, remote])):
            with self.p.lock():
                tasks.records.set_tool_field(self.p, self.bug, "fix_commits", commits)
            git(self.root, "add", "-A")
            git(self.root, "commit", "-qm", ref)
            git(self.root, "update-ref", ref, "HEAD")
        for has_local in (True, False):
            with self.subTest(has_local=has_local), mock.patch.object(tasks.donegate, "check", return_value=[]):
                if not has_local:
                    git(self.root, "update-ref", "-d", "refs/heads/main")
                with self.p.lock():
                    store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(card_record(
                        "T-1", [self.bug], status="进行中", commits=[{"ref": new, "note": "n"}])))
                tasks.set_fields(self.p, "T-1", {"status": "已完成"})
                self.assertEqual(json.loads(run_keel(self.root, "get", self.bug)[1])["fix_commits"], [local, remote, new])

    def test_fix_commits_kept_without_main_ref(self) -> None:
        """两个主分支引用都没有时读不到以前的修复提交，以记录里已有的为底，不抹掉。"""
        early, new = (f"app@{c * 7}" for c in "ab")
        with self.p.lock():
            tasks.records.set_tool_field(self.p, self.bug, "fix_commits", [early])
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(card_record(
                "T-1", [self.bug], status="进行中", commits=[{"ref": new, "note": "n"}])))
        git(self.root, "branch", "-D", "main")
        with mock.patch.object(tasks.donegate, "check", return_value=[]):
            tasks.set_fields(self.p, "T-1", {"status": "已完成"})
        self.assertEqual(json.loads(self.keel("get", self.bug))["fix_commits"], [early, new])

    def test_bug_write_failure_can_be_retried(self) -> None:
        """写 BUG 失败时卡还没动，原样重跑就能算对：换引用、从已完成转走、补登记提交都一样。"""
        other, c1, c2 = add_record(self.root, "bug", "logout-500"), "app@" + "a" * 7, "app@" + "b" * 7
        real = tasks.records.set_tool_field

        def reset() -> None:
            with self.p.lock():
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(card_record(
                    "T-1", [self.bug], status="已完成", commits=[{"ref": c1, "note": "n"}])))
                real(self.p, self.bug, "fix_commits", [c1])
                real(self.p, other, "fix_commits", [])

        for name, act, nth, want in (
                ("换引用，旧 BUG 没写成", lambda: tasks.records.update(self.p, "T-1", {"refs": [other]}), 1, ([], [c1])),
                ("换引用，新 BUG 没写成", lambda: tasks.records.update(self.p, "T-1", {"refs": [other]}), 2, ([], [c1])),
                ("从已完成转走", lambda: tasks.set_fields(self.p, "T-1", {"status": "进行中"}), 1, ([], [])),
                ("补登记提交", lambda: tasks.commit(self.p, "T-1", c2, "补"), 1, ([c1, c2], []))):
            with self.subTest(name), mock.patch.object(tasks.donegate, "check", return_value=[]):
                reset()
                results = [mock.DEFAULT] * (nth - 1) + [OSError("磁盘满")]
                with mock.patch.object(tasks.records, "set_tool_field", wraps=real, side_effect=results), \
                        self.assertRaises(OSError):
                    act()
                act()
                self.assertEqual(tuple(json.loads(self.keel("get", b))["fix_commits"] for b in (self.bug, other)), want)

    def test_manifest_write_failure_can_be_retried(self) -> None:
        """文件已替换、manifest 没存上：文件恢复原样，不会被 K1 拦，同一条命令重跑就能算对。"""
        other, c1 = add_record(self.root, "bug", "logout-500"), "app@" + "a" * 7
        with self.p.lock():
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(card_record(
                "T-1", [self.bug], status="已完成", commits=[{"ref": c1, "note": "n"}])))
            tasks.records.set_tool_field(self.p, self.bug, "fix_commits", [c1])

        def failing() -> "mock._patch[mock.MagicMock]":
            return mock.patch.object(store.Project, "save_manifest", side_effect=[OSError("磁盘满")])

        def files() -> "dict[str, bytes]":
            out = {}
            for d, _, names in os.walk(os.path.join(self.root, "docs/devdocs")):
                for n in names:
                    with open(os.path.join(d, n), "rb") as f:
                        out[os.path.join(d, n)] = f.read()
            return out

        before = files()
        with failing(), self.assertRaisesRegex(OSError, "磁盘满"):
            tasks.records.update(self.p, "T-1", {"refs": [other]})
        self.assertEqual(files(), before)
        with failing(), self.assertRaisesRegex(OSError, "磁盘满"), self.p.lock():
            store.write_atomic(self.p, "docs/devdocs/records/bugs/new.json", b"{}")  # 原来没有的删掉
        self.assertEqual(files(), before)
        with failing(), self.assertRaisesRegex(OSError, "磁盘满"), self.p.lock():
            store.remove(self.p, f"docs/devdocs/records/bugs/{other}.json")
        self.assertEqual(files(), before)
        self.assertEqual(run_keel(self.root, "set", "T-1", stdin=json.dumps({"refs": [other]}))[0], 0)
        self.assertEqual([json.loads(self.keel("get", b))["fix_commits"] for b in (self.bug, other)], [[], [c1]])
        self.assertEqual(run_keel(self.root, "check")[0], 0)

    def test_set_refs_of_done_card_moves_fix_commits(self) -> None:
        """`keel set` 改已完成的卡引用的 BUG：换掉的和换上的都重算；没完成的卡不影响。"""
        other, c1, c2 = add_record(self.root, "bug", "logout-500"), "app@" + "a" * 7, "app@" + "b" * 7
        with self.p.lock():
            for tid, status, ref in (("T-1", "已完成", c1), ("T-2", "进行中", c2)):
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/{tid}.json", dump(card_record(
                    tid, [self.bug], status=status, commits=[{"ref": ref, "note": "n"}])))
            tasks.records.set_tool_field(self.p, self.bug, "fix_commits", [c1])

        def fixed() -> "list[list[str]]":
            return [json.loads(self.keel("get", b))["fix_commits"] for b in (self.bug, other)]

        self.keel("set", "T-2", data={"refs": [other]})
        self.assertEqual(fixed(), [[c1], []])
        self.keel("set", "T-1", data={"refs": [other]})
        self.assertEqual(fixed(), [[], [c1]])
        self.keel("set", "T-1", data={"refs": [self.bug, other]})
        self.assertEqual(fixed(), [[c1], [c1]])
        self.assertEqual(run_keel(self.root, "check")[0], 0)

    def test_groups_all_done_not_ready(self) -> None:
        self._seed_group(("T-1", "已完成", "fast"))
        self.assertTrue(self._groups()[0].endswith("ready=false"))

    def test_groups_wait_for_bug_only_repair(self) -> None:
        """只引用 BUG 的修复卡自成一组，没了结前原组不算齐备。"""
        self._seed_group(("T-1", "review_pending", "guarded"))

        def repair(status: str, batch: str, refs: "list[str]") -> str:
            with self.p.lock():
                t = card_record("T-2", refs, batch=batch, status=status, derived_from="T-1")
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-2.json", dump(t))
            return next(ln for ln in self._groups() if ln.startswith("F-1 "))

        base = "F-1 · 成员 1 [T-1] · review_pending 1 · 未提交 — · "
        for status in ("待开发", "进行中", "review_pending"):
            self.assertEqual(repair(status, "T-2", [self.bug]), base + "等修复卡 T-2 · ready=false")
        for status in ("已完成", "已取消"):
            self.assertEqual(repair(status, "T-2", [self.bug]), base + "ready=true")
        self.assertEqual(repair("待开发", "F-2", ["AC-9"]), base + "ready=true")  # 引用 AC 的派生卡不影响别的组

    def test_groups_wait_through_repair_chain(self) -> None:
        """修复卡的修复卡没了结，最初的组也要等；derived_from 成环不死循环。"""
        self._seed_group(("T-1", "review_pending", "guarded"))

        def lines(*cards: "tuple[str, str, str]") -> "dict[str, str]":
            with self.p.lock():
                for tid, status, src in cards:
                    t = card_record(tid, [self.bug], status=status, derived_from=src)
                    store.write_atomic(self.p, f"{tasks.TASKS_REL}/{tid}.json", dump(t))
            return {ln.split(" · ")[0]: ln for ln in self._groups()}

        for status in ("已取消", "已完成"):
            got = lines(("T-2", status, "T-1"), ("T-3", "待开发", "T-2"))
            self.assertTrue(got["F-1"].endswith("未提交 — · 等修复卡 T-3 · ready=false"), got["F-1"])
            self.assertIn("等修复卡 T-3 ·", got["T-2"])
        self.assertTrue(lines(("T-3", "已完成", "T-2"))["F-1"].endswith("未提交 — · ready=true"))
        self.assertIn("等修复卡 T-2、T-3 ·", lines(("T-2", "待开发", "T-1"), ("T-3", "待开发", "T-2"))["F-1"])
        got = lines(("T-2", "待开发", "T-3"), ("T-3", "待开发", "T-2"))
        self.assertIn("等修复卡 T-3 ·", got["T-2"])
        self.assertIn("等修复卡 T-2 ·", got["T-3"])
        self.assertTrue(got["F-1"].endswith("ready=true"))

    def test_groups_rejects_unreadable_task_file(self) -> None:
        self._seed_group(("T-1", "review_pending", "fast"))
        with open(self.path("T-2"), "w", encoding="utf-8") as f:
            f.write("{broken")
        rc, _, err = run_keel(self.root, "task", "groups")
        self.assertEqual(rc, 1)
        self.assertIn("T-2.json", err)


if __name__ == "__main__":
    unittest.main()
