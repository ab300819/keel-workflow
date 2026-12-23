import json
import os
import subprocess
import sys
import tempfile
import unittest

from helpers import CLEAN_ENV, KEEL, make_project, run_keel
from keellib import schema, store, tasks
from keellib.common import dump


class TaskTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(self._t.name)
        self.assertEqual(run_keel(self.root, "init")[0], 0)
        self.p = store.Project(self.root)

    def seed(self, *nums: int) -> None:
        with self.p.lock():
            for n in nums:
                t = schema.new_task(f"T-{n}", f"任务{n}", "dev-tasks")
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-{n}.json", dump(t))

    def path(self, tid: str) -> str:
        return os.path.join(self.root, tasks.TASKS_REL, tid + ".json")

    def raw(self, tid: str) -> bytes:
        with open(self.path(tid), "rb") as f:
            return f.read()

    def test_add_allocates_next_id(self) -> None:
        self.seed(7, 12)
        rc, out, _ = run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks")
        self.assertEqual((rc, out.strip()), (0, "T-13"))

    def test_add_batch_defaults_to_new_id(self) -> None:
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks")[0], 0)
        self.assertEqual(json.loads(run_keel(self.root, "task", "get", "T-1")[1])["batch"], "T-1")

    def test_add_batch_explicit(self) -> None:
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks", "--batch", "F-001")[0], 0)
        self.assertEqual(json.loads(run_keel(self.root, "task", "get", "T-1")[1])["batch"], "F-001")

    def _seed_cycle(self, a: str, b: str) -> None:
        with self.p.lock():
            for x, y in ((a, b), (b, a)):
                t = schema.new_task(x, "环", "dev-tasks")
                t["depends_on"] = [y]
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
        run_keel(self.root, "task", "archive", "T-2")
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
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--superseded-by", "ADR-15")[0], 0)
        rc, _, err = run_keel(self.root, "task", "set", "T-1", "--status", "进行中")
        self.assertEqual(rc, 1)
        self.assertIn("ADR-15", err)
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
        self.assertEqual(run_keel(self.root, "task", "set", "T-3", "--superseded-by", "ADR-15")[0], 0)
        rc, out, err = self._plan("T-5")
        self.assertEqual((rc, out), (1, ""))
        self.assertIn("T-3", err)
        self.assertIn("ADR-15", err)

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
                t = schema.new_task(tid, "x", "dev-tasks")
                t["depends_on"] = ds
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

    def test_set_superseded_bad_format_rejected(self) -> None:
        self.seed(1)
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--superseded-by", "X-1")[0], 1)

    def test_add_requires_source(self) -> None:
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x")[0], 2)

    def test_set_multiple_fields_atomic(self) -> None:
        self.seed(1)
        rc = run_keel(self.root, "task", "set", "T-1", "--status", "review_pending", "--batch", "b1",
                      "--due", "2026-11-30", "--pending-reason", "deferred-fast", "--test-exempt-reason", "夹具")[0]
        self.assertEqual(rc, 0)
        before = self.raw("T-1")
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--batch", "")[0], 1)
        self.assertEqual(self.raw("T-1"), before)

    def test_set_review_pending_alone_rejected(self) -> None:
        self.seed(1)
        before = self.raw("T-1")
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--status", "review_pending")[0], 1)
        self.assertEqual(self.raw("T-1"), before)

    def define_milestone(self, m: str) -> None:
        with open(os.path.join(self.root, "docs", "devdocs", "01-requirements.md"), "a", encoding="utf-8") as f:
            f.write(f"\n## 2.5 里程碑\n\n| 里程碑 | 目标 | 验收状态 |\n|---|---|---|\n| {m} | 目标 | ⏳ |\n")

    def test_milestone_must_be_defined(self) -> None:
        self.seed(1)
        before = self.raw("T-1")
        self.assertEqual(run_keel(self.root, "task", "add", "--title", "x", "--source", "dev-tasks", "--milestone", "M-9")[0], 1)
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--milestone", "M-9")[0], 1)
        self.assertEqual(self.raw("T-1"), before)
        self.define_milestone("M-9")
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--milestone", "M-9")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "set", "T-1", "--milestone", "")[0], 0)

    def test_concurrent_set_keeps_both(self) -> None:
        self.seed(1)
        self.define_milestone("M-1")
        cmds = [["--milestone", "M-1"], ["--layer", "core"]]
        ps = [subprocess.Popen([sys.executable, KEEL, "--root", self.root, "task", "set", "T-1", *c],
                               env=CLEAN_ENV, stderr=subprocess.PIPE, text=True) for c in cmds]
        for p in ps:
            self.assertEqual(p.wait(), 0, p.stderr.read() if p.stderr else "")
        t = json.loads(self.raw("T-1"))
        self.assertEqual((t["milestone"], t["layer"]), ("M-1", "core"))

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
        _, out, _ = run_keel(self.root, "task", "list", "--fields", "id,status")
        self.assertEqual(out.splitlines()[:-1], ["T-1 · 待开发"])

    def test_list_ready(self) -> None:
        spec = {1: ("待开发", []), 2: ("待开发", ["T-3", "T-4"]), 3: ("已完成", []), 4: ("已归档", []),
                5: ("待开发", ["T-6"]), 6: ("review_pending", []), 7: ("待开发", ["T-1"]),
                8: ("待开发", ["T-3", "T-9"]), 9: ("进行中", [])}
        with self.p.lock():
            for n, (status, deps) in spec.items():
                t = schema.new_task(f"T-{n}", f"任务{n}", "dev-tasks")
                t.update(status=status, depends_on=deps)
                if status == "review_pending":
                    t.update(batch="T-6", due="2026-12-31", pending_reason="deferred-fast")
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-{n}.json", dump(t))
        rc, out, _ = run_keel(self.root, "task", "list", "--ready", "--fields", "id")
        lines = out.splitlines()
        self.assertEqual((rc, lines[:-1]), (0, ["T-1", "T-2", "T-5"]))
        self.assertIn("扫描", lines[-1])

    def test_list_ready_missing_dep_reported(self) -> None:
        with self.p.lock():
            t = schema.new_task("T-1", "任务1", "dev-tasks")
            t.update(depends_on=["T-99"])
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(t))
        rc, out, err = run_keel(self.root, "task", "list", "--ready", "--fields", "id")
        self.assertEqual((rc, out.splitlines()[:-1]), (0, []))
        self.assertIn("T-1 依赖的 T-99 不在台账", err)

    def test_session_start_progress_missing_dep_silent(self) -> None:
        with self.p.lock():
            t = schema.new_task("T-1", "任务1", "dev-tasks")
            t.update(depends_on=["T-99"])
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-1.json", dump(t))
        rc, _, err = run_keel(self.root, "event", "session-start")
        self.assertEqual((rc, err), (0, ""))

    def test_list_ready_conflicts_status(self) -> None:
        self.seed(1)
        self.assertEqual(run_keel(self.root, "task", "list", "--ready", "--status", "待开发")[0], 2)

    def test_commit_archive_get(self) -> None:
        self.seed(1)
        self.assertEqual(run_keel(self.root, "task", "commit", "T-1", "repo@abc1234", "--note", "n")[0], 0)
        self.assertEqual(run_keel(self.root, "task", "archive", "T-1")[0], 0)
        t = json.loads(run_keel(self.root, "task", "get", "T-1")[1])
        self.assertEqual((t["status"], t["commits"][0]["ref"]), ("已归档", "repo@abc1234"))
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
        rc = run_keel(self.root, "task", "set", "../../x", "--title", "y")[0]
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
                t = schema.new_task(tid, "x", "dev-tasks")
                t.update(batch="F-1", status=status, review_profile=prof)
                store.write_atomic(self.p, f"{tasks.TASKS_REL}/{tid}.json", dump(t))

    def _groups(self, *args: str) -> list[str]:
        rc, out, err = run_keel(self.root, "task", "groups", *args)
        self.assertEqual(rc, 0, err)
        return out.strip().splitlines()

    def test_groups_excludes_move_counts_archived(self) -> None:
        self._seed_group(("T-1", "review_pending", "fast"), ("T-2", "已归档", "fast"), ("T-3", "待开发", "move"))
        self.assertEqual(self._groups(), ["F-1 · 成员 2 [T-1, T-2] · review_pending 1 / 已归档 1 · 未提交 — · ready=true"])

    def test_groups_pending_listed(self) -> None:
        self._seed_group(("T-1", "review_pending", "fast"), ("T-4", "待开发", "fast"))
        self.assertEqual(self._groups(), ["F-1 · 成员 2 [T-1, T-4] · 待开发 1 / review_pending 1 · 未提交 T-4 · ready=false"])

    def test_groups_status_filter(self) -> None:
        self._seed_group(("T-1", "review_pending", "fast"))
        with self.p.lock():
            t = schema.new_task("T-2", "x", "dev-tasks")
            t.update(batch="F-2", status="已完成")
            store.write_atomic(self.p, f"{tasks.TASKS_REL}/T-2.json", dump(t))
        self.assertEqual(len(self._groups()), 2)
        self.assertEqual([ln.split(" · ")[0] for ln in self._groups("--status", "review_pending")], ["F-1"])

    def test_groups_all_move_batch_listed_empty(self) -> None:
        self._seed_group(("T-3", "待开发", "move"))
        self.assertEqual(self._groups(), ["F-1 · 成员 0 [] · — · 未提交 — · ready=false"])
        self.assertEqual(self._groups("--status", "review_pending"), [])

    def test_groups_all_done_not_ready(self) -> None:
        self._seed_group(("T-1", "已完成", "fast"))
        self.assertTrue(self._groups()[0].endswith("ready=false"))


    def test_groups_rejects_unreadable_task_file(self) -> None:
        self._seed_group(("T-1", "review_pending", "fast"))
        with open(self.path("T-2"), "w", encoding="utf-8") as f:
            f.write("{broken")
        rc, _, err = run_keel(self.root, "task", "groups")
        self.assertEqual(rc, 1)
        self.assertIn("T-2.json", err)


if __name__ == "__main__":
    unittest.main()
