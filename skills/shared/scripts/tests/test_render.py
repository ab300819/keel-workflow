import json
import os
import re
import shutil
import tempfile
import unittest
from typing import Any, Optional
from unittest import mock

from helpers import EMPTY_REGIONS, add_card, add_record, git, make_project, new_doc, new_requirements, run_keel, start_requirement
from keellib import doc, gates, layout, render, store
from keellib.store import Project

DD = "docs/devdocs/"
REQS, CASES, TASKS = store.REQS_MD, store.CASES_MD, store.TASKS_MD
APPENDIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..",
                        "docs/superpowers/specs/2026-12-23-m4-templates.md")
READY = DD + "readiness-report.md"
HEAD, TAIL = "# 需求\n\n人写的前言\n\n", "\n## 7. 范围边界\n人写的尾部\n"

# 附录 §3 样张对应的记录
SAMPLE: "list[dict[str, Any]]" = [
    {"kind": "milestone", "ref": "@m", "goal": "用户能注册登录，并看到自己的清单"},
    {"kind": "goal", "ref": "@f", "title": "用户能用邮箱注册登录", "why": "新用户目前只能找管理员开户", "priority": "P0", "milestone": "@m"},
    {"kind": "req", "ref": "@r1", "goal": "@f", "type": "功能", "title": "邮箱注册", "actor": "新用户",
     "rules": [{"name": "密码要求", "text": "至少 8 位，含字母和数字"}],
     "steps": [{"text": "新用户提交邮箱和密码"}, {"ref": "@s2", "text": "系统按规则「密码要求」校验并建立账号"}]},
    {"kind": "ac", "ref": "@a1", "req": "@r1", "at": "@s2", "condition": "当邮箱已被注册时", "subject": "系统",
     "response": "拒绝注册，并提示「邮箱已存在」", "verify": "接口测试：用已注册邮箱再注册一次"},
    {"kind": "req", "ref": "@r2", "goal": "@f", "type": "非功能", "title": "登录接口足够快"},
    {"kind": "ac", "ref": "@a2", "req": "@r2", "condition": "在 500 并发登录期间", "subject": "登录接口",
     "response": "在 P95 300 毫秒内返回", "verify": "`k6 run load/login.js`"},
    {"kind": "case", "level": "integration", "acs": ["@a1"], "scenario": "重复邮箱注册", "input": "已存在的 a@b.com",
     "expected": "返回 409 与提示文案", "priority": "P0"},
]


class RenderTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_project(self._tmp.name)
        start_requirement(self.root)
        self.p = Project.find(self.root)

    def path(self, rel: str) -> str:
        return os.path.join(self.root, rel)

    def read(self, rel: str) -> str:
        with open(self.path(rel), encoding="utf-8", newline="") as f:
            return f.read()

    def write(self, rel: str, text: str) -> None:
        with open(self.path(rel), "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def ok(self, *args: str, stdin: Optional[str] = None) -> str:
        code, out, err = run_keel(self.root, *args, stdin=stdin)
        self.assertEqual(code, 0, err)
        return out.strip()

    def refused(self, code: int, has: str, *args: str, stdin: Optional[str] = None) -> None:
        rc, _, err = run_keel(self.root, *args, stdin=stdin)
        self.assertEqual(rc, code, err)
        self.assertIn(has, err)

    def add(self, *items: "dict[str, Any]") -> "list[str]":
        return self.ok("add", stdin=json.dumps(items)).split()

    def seed(self, *rels: str) -> None:
        for rel in rels or (REQS, CASES):
            if rel == REQS:
                region = store.region_text(text := new_requirements(self.root), "entries")
                assert region
                self.head, _, self.tail = text.partition(region)
            else:
                new_doc(self.root, "test-cases")

    def generated(self) -> "set[str]":
        return {os.path.basename(p) for p in store.generated_files(self.p)}

    def violations(self) -> "list[str]":
        return store.integrity_violations(self.p)

    def tree(self, goals: int, reqs: int, size: int = 60) -> None:
        """goals 个 F，各 reqs 条 REQ；每条 REQ 一条 AC、一条用例、一张卡，正文约 size 字。"""
        items: list[dict[str, Any]] = []
        for g in range(goals):
            items.append({"kind": "goal", "ref": f"@f{g}", "title": f"目标{g}", "priority": "P1"})
            for r in range(reqs):
                k = f"{g}-{r}"
                items += [{"kind": "req", "ref": f"@r{k}", "goal": f"@f{g}", "type": "非功能", "title": "够快",
                           "rules": [{"name": "细则", "text": "字" * size}]},
                          {"kind": "ac", "ref": f"@a{k}", "req": f"@r{k}", "subject": "系统", "response": "很快返回", "verify": "压测"},
                          {"kind": "case", "level": "unit", "acs": [f"@a{k}"], "scenario": "字" * size, "input": "x",
                           "expected": "y", "priority": "P1"},
                          {"kind": "task", "title": "做", "description": "字" * size, "refs": [f"@a{k}"]}]
        self.add(*items)

    # ---- 样张 ----

    def sample(self) -> None:
        self.add(*SAMPLE)
        # 样张里挂 AC-1 的卡是 T-3：前两张只修缺陷，不进 01
        bug = add_record(self.root, "bug", "login-500")
        for refs in ([bug], [bug], ["AC-1"]):
            add_card(self.root, refs=refs)

    @unittest.skipUnless(os.path.isfile(APPENDIX), "附录只在插件仓里有")
    def test_sample_01(self) -> None:
        self.seed()
        self.sample()
        with open(APPENDIX, encoding="utf-8") as f:
            want = re.findall(r"^```markdown\n(<!-- keel:generated begin entries.*?)\n```$", f.read(), re.S | re.M)
        self.assertEqual(len(want), 1)
        got = render.requirement_pages(self.p)
        self.assertEqual(got[REQS], want[0])
        self.assertEqual(self.read(REQS), self.head + want[0] + self.tail)

    def test_render_deterministic(self) -> None:
        self.seed()
        self.sample()
        self.assertEqual(render.requirement_pages(self.p), render.requirement_pages(self.p))
        before = {rel: os.stat(self.path(rel)).st_ino for rel in (REQS, CASES, TASKS)}
        self.ok("render")
        self.assertEqual({rel: os.stat(self.path(rel)).st_ino for rel in before}, before)  # 没变就不重写

    def test_req_block_full(self) -> None:
        """触发、前置、表格规则、不挂步骤的 AC、制品型 AC、第 10 步的缩进。"""
        self.seed(REQS)
        self.add({"kind": "goal", "ref": "@f", "title": "目标", "priority": "P0"},
                 {"kind": "req", "ref": "@r", "goal": "@f", "type": "功能", "title": "登录", "actor": "用户", "trigger": "点登录",
                  "preconditions": "已注册", "non_goal": "短信登录",
                  "rules": [{"name": "锁定时长", "columns": ["连续失败", "锁定"], "rows": [["5 次", "10 分钟"]]}],
                  "steps": [*({"text": f"第 {n} 步"} for n in range(1, 10)), {"text": "最后", "ref": "@s"}]},
                 {"kind": "ac", "req": "@r", "at": "@s", "subject": "系统", "response": "进首页", "verify": "点一遍"},
                 {"kind": "ac", "req": "@r", "subject": "文档", "response": "写明锁定规则。", "verify": "看文档", "tier": "人工",
                  "manual_reason": "没有脚本能判"})
        text = self.read(REQS)
        self.assertIn("- **执行者**：用户\n- **触发**：点登录\n- **前置条件**：已注册\n- **不包含**：短信登录\n\n1. 第 1 步\n", text)
        self.assertIn("\n10. 最后\n    - **AC-1** 系统应进首页。验证：点一遍\n\n"
                      "- **AC-2** 文档应写明锁定规则。验证：看文档（人工：没有脚本能判）\n\n"
                      "**规则「锁定时长」**：\n\n| 连续失败 | 锁定 |\n|---|---|\n| 5 次 | 10 分钟 |\n", text)
        self.assertIn("| F-1 | 目标 | 待补 | P0 | — | 待开发 |", text)
        self.assertIn("未覆盖：全部 2 条 AC 没有任务卡；AC-1 没有用例\n", text)

    def test_goal_status(self) -> None:
        cards = [[], ["已取消"], ["待开发"], ["已完成", "review_pending"], ["已完成", "已取消"]]
        self.assertEqual([render._goal_status([{"status": s} for s in c]) for c in cards],
                         ["待开发", "待开发", "进行中", "进行中", "已完成"])

    def test_gaps(self) -> None:
        self.seed(REQS)
        self.sample()
        self.add({"kind": "goal", "ref": "@f", "title": "空目标", "priority": "P2"},
                 {"kind": "req", "goal": "F-1", "type": "非功能", "title": "空需求"})
        add_card(self.root, refs=["AC-2"])
        self.ok("task", "set", "T-4", "--status", "已取消", "--cancel-reason", "不做了")
        self.ok("task", "set", "T-3", "--test-exempt-reason", "纯配置", "--status", "已完成")
        self.assertIn("未覆盖：F-2 没有 REQ；REQ-3 没有 AC；AC-2 没有用例、没有任务卡；TC-1 没有填实现位置\n", self.read(REQS))
        self.assertIn("| F-1 | REQ-3 | — | — | — |\n| F-2 | — | — | — | — |\n", self.read(REQS))

    # ---- 03、04 ----

    def test_cases_view(self) -> None:
        self.seed(CASES)
        self.sample()
        self.assertIn("### REQ-1 邮箱注册（F-1）\n\n| 编号 | 层级 | AC | 场景 | 输入 | 预期 | 优先级 | 实现位置 |\n"
                      "|---|---|---|---|---|---|---|---|\n"
                      "| TC-1 | integration | AC-1 | 重复邮箱注册 | 已存在的 a@b.com | 返回 409 与提示文案 | P0 | — |\n\n"
                      "未覆盖：AC-2 没有用例\n", self.read(CASES))

    def test_report_metrics(self) -> None:
        """数字与 keel trace 同一份计算；台账一变就跟着变，手写的结论不动。"""
        new_doc(self.root, "readiness-report")
        self.assertIn("| 有用例的行为型 AC | — |\n", self.read(READY))
        self.assertIn("\n未覆盖：没有 AC 可查\n\n依赖环：无\n", self.read(READY))  # 空台账不能说成全覆盖
        self.write(READY, self.read(READY).replace("正文", "手写的结论"))
        self.sample()
        self.add({"kind": "ac", "req": "REQ-2", "subject": "文档", "response": "写明上限", "verify": "grep", "tier": "可执行"},
                 {"kind": "case", "level": "e2e", "acs": ["AC-1"], "scenario": "s", "input": "i", "expected": "e", "priority": "P1"})
        text = self.read(READY)
        self.assertIn("| AC | 3（行为型 2、带档 1） |\n| 有用例的行为型 AC | 1（50%） |\n"
                      "| 用例 | 2（integration 1、e2e 1） |\n| 任务卡 | 3（待开发 3） |\n", text)
        code, out, _ = run_keel(self.root, "trace")
        self.assertEqual((code, out), (1, "没有用例：AC-2\n没有任务卡：AC-2、AC-3\n"))
        self.assertIn("\n未覆盖：AC-2 没有用例、没有任务卡；AC-3 没有任务卡\n", text)
        self.assertIn("手写的结论", text)
        self.assertNotIn("正文", text)
        self.ok("render")
        self.assertEqual(self.read(READY), text)
        self.assertEqual(self.violations(), [])
        self.write(READY, text.replace("（50%）", "（100%）"))
        self.assertEqual(self.violations(), [READY + "#metrics"])
        self.ok("render")
        self.assertEqual(self.read(READY), text)

    def test_refactor_and_progress_reports_have_metrics(self) -> None:
        for kind, name in (("refactor-audit", "05-refactor-audit"), ("refactor-plan", "05-refactor-plan"),
                           ("refactor-rewrite", "05-refactor-rewrite"), ("refactor-report", "05-refactor-report"),
                           ("progress-report", "00-progress-report")):
            with self.subTest(kind=kind):
                rel = f"{DD}{name}.md"
                new_doc(self.root, kind)
                self.assertIn("| AC | 0", self.read(rel))
                self.write(rel, self.read(rel).replace("| AC | 0", "| AC | 9"))
                self.assertEqual(self.violations(), [rel + "#metrics"])
                self.ok("render")
                self.assertIn("| AC | 0", self.read(rel))
                self.assertEqual(self.violations(), [])

    def test_report_metrics_cycle_and_rounding(self) -> None:
        def card(tid: str, dep: str) -> "dict[str, Any]":
            return {"id": tid, "status": "待开发", "refs": ["AC-1"], "depends_on": [dep]}
        recs: render.Recs = {k: {} for k in render._KINDS}
        recs["ac"] = {f"AC-{n}": {"id": f"AC-{n}", "req": "REQ-1"} for n in range(1, 201)}
        recs["case"] = {"TC-1": {"id": "TC-1", "level": "unit", "acs": [f"AC-{n}" for n in range(1, 200)]}}
        recs["task"] = {"T-1": card("T-1", "T-2"), "T-2": card("T-2", "T-1")}
        text = render._metrics(recs)
        self.assertIn("| 199（99%） |", text)  # 差一条也不能显示成 100%
        self.assertIn("依赖环：T-1 → T-2 → T-1", text)

    def test_tasks_view(self) -> None:
        self.add(*SAMPLE)
        bug = add_record(self.root, "bug", "login-500")
        add_card(self.root, refs=[bug])
        add_card(self.root, refs=["AC-1"], title="拒绝重复邮箱", description="注册接口拒绝重复邮箱", depends_on=["T-1"],
                 files=["src/signup.py"], steps=["写测试", "写实现"], review_focus="并发注册")
        self.ok("task", "set", "T-2", "--record", DD + "audit/T-2/")
        text = self.read(TASKS)
        self.assertTrue(text.startswith("<!-- keel:generated begin tasks — 由 keel render 生成，勿手改 -->\n# 开发任务\n\n"
                                        "| 编号 | 标题 | 状态 | profile | 依赖 | 里程碑 | 记录 |\n"))
        self.assertIn("| T-2 | 拒绝重复邮箱 | 待开发 | fast | T-1 | M-1 | [记录](audit/T-2/) |\n", text)
        self.assertIn(f"## T-1 x\n\n- **描述**：做 x\n- **验收标准**：\n  - **{bug}** login-500\n\n", text)
        self.assertIn("## T-2 拒绝重复邮箱\n\n- **描述**：注册接口拒绝重复邮箱\n- **验收标准**：\n"
                      "  - **AC-1** 当邮箱已被注册时，系统应拒绝注册，并提示「邮箱已存在」。验证：接口测试：用已注册邮箱再注册一次\n"
                      "- **涉及文件**：`src/signup.py`\n- **审查要点**：并发注册\n\n执行步骤：\n\n1. 写测试\n2. 写实现\n", text)
        adr = add_record(self.root, "adr", "use-queue")
        self.ok("task", "set", "T-2", "--superseded-by", adr)
        self.ok("task", "set", "T-1", "--status", "已取消", "--cancel-reason", "不做了")
        text = self.read(TASKS)
        self.assertIn(f"| T-2 | ⚠️ 已失效（{adr}） 拒绝重复邮箱 |", text)
        self.assertIn("| T-1 | x | 已取消 |", text)
        self.assertIn("- **取消原因**：不做了", text)

    def test_no_01_no_crash(self) -> None:
        """小缺陷路径：没有 F，只有 04。"""
        self.assertEqual(self.generated(), set())
        add_card(self.root, refs=[add_record(self.root, "bug", "login-500")])
        self.assertEqual(self.generated(), {"04-dev-tasks.md"})
        self.assertFalse(os.path.exists(self.path(REQS)) or os.path.exists(self.path(CASES)))
        self.ok("check")

    # ---- 分页 ----

    def test_paging_by_goal(self) -> None:
        self.seed()
        self.tree(3, 12, 260)
        add_card(self.root, refs=[add_record(self.root, "bug", "login-500")], title="只修缺陷")
        pages = {f"{m}-F-{n}.md" for m in ("01-requirements", "03-test-cases", "04-dev-tasks") for n in (1, 2, 3)}
        self.assertEqual(self.generated(), {*pages, "04-dev-tasks.md"})
        main = self.read(REQS)
        self.assertTrue(main.startswith(self.head) and main.endswith(self.tail))
        self.assertIn("- F-2 目标1：[01-requirements-F-2.md](01-requirements-F-2.md)\n", main)
        self.assertNotIn("### REQ-", main)
        page = self.read(DD + "01-requirements-F-2.md")
        self.assertEqual(re.findall(r"^### (REQ-\d+)", page, re.M), [f"REQ-{n}" for n in range(13, 25)])
        self.assertIn("| F-2 | REQ-13 | AC-13 | TC-13 | T-13 |", page)
        tasks = self.read(TASKS)
        self.assertIn("- F-1 目标0（待开发 12）：[04-dev-tasks-F-1.md](04-dev-tasks-F-1.md)\n", tasks)
        self.assertEqual(re.findall(r"^## (T-\d+)", tasks, re.M), ["T-37"])  # 不属于任何 F 的留在主文件
        for name in self.generated():
            self.assertLessEqual(os.path.getsize(self.path(DD + name)), layout.SIZE_TARGET, name)
        self.assertEqual(self.violations(), [])
        git(self.root, "add", "docs")
        self.assertEqual(run_keel(self.root, "check", "--staged"), (0, "", ""))

    def test_single_huge_goal_can_commit(self) -> None:
        self.seed()
        self.tree(1, 60, 260)
        self.assertLessEqual({"01-requirements-F-1.md", "01-requirements-F-1-2.md", "04-dev-tasks-F-1-2.md"}, self.generated())
        self.assertIn("[01-requirements-F-1.md](01-requirements-F-1.md)、[01-requirements-F-1-2.md](01-requirements-F-1-2.md)",
                      self.read(REQS))
        seen = [r for name in sorted(self.generated(), key=lambda n: (len(n), n)) if name.startswith("01")
                for r in re.findall(r"^### (REQ-\d+)", self.read(DD + name), re.M)]
        self.assertEqual(seen, [f"REQ-{n}" for n in range(1, 61)])  # 不丢不重
        git(self.root, "add", "docs")
        self.assertEqual(run_keel(self.root, "check", "--staged"), (0, "", ""))

    def test_single_huge_req_only_warns(self) -> None:
        self.seed(REQS)
        self.add({"kind": "goal", "ref": "@f", "title": "目标", "priority": "P0"},
                 {"kind": "req", "goal": "@f", "type": "非功能", "title": "大",
                  "rules": [{"name": f"规则{n}", "text": "字" * 1000} for n in range(15)]})
        git(self.root, "add", "docs")
        code, _, err = run_keel(self.root, "check", "--staged")
        self.assertEqual(code, 0, err)
        self.assertIn("K4 `docs/devdocs/01-requirements-F-1.md`", err)

    def test_handwritten_growth_still_blocked(self) -> None:
        self.seed(REQS)
        self.tree(2, 30, 100)
        with mock.patch.object(layout, "SIZE_TARGET", 10 ** 9):  # 生成区再大也不算进手写部分
            region = render.requirement_pages(self.p)[REQS]
        data = (self.head + region + self.tail).encode()
        self.assertGreater(len(data), gates.SIZE_TARGET * 0.8)
        self.assertEqual(gates.check_k4(self.p, REQS, data), [])
        self.write(REQS, self.read(REQS) + "字" * 14000)
        self.refused(1, "手写部分 42", "check")
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "c")
        self.write(REQS, self.read(REQS)[:-10])
        self.assertEqual(run_keel(self.root, "check")[0], 0)  # 变小只警告
        self.write(REQS, self.read(REQS) + "字" * 20)
        self.refused(1, "K4", "check")

    def test_stale_page_removed(self) -> None:
        self.seed()
        self.tree(2, 1, 60)
        with mock.patch.object(layout, "SIZE_TARGET", 1000), self.p.lock():
            render.render_all(self.p)
        self.assertIn("01-requirements-F-2.md", self.generated())
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "c")
        self.ok("render")
        self.assertEqual(self.generated(), {"04-dev-tasks.md"})
        self.assertEqual(self.violations(), [])  # 工具删的，合法
        git(self.root, "add", "docs")
        self.assertEqual(run_keel(self.root, "check", "--staged"), (0, "", ""))

    # ---- 不许手改 ----

    def test_generated_edit_blocked(self) -> None:
        self.seed()
        self.tree(2, 1)
        with mock.patch.object(layout, "SIZE_TARGET", 1000), self.p.lock():
            render.render_all(self.p)
        page = DD + "01-requirements-F-1.md"
        for rel, key in ((REQS, REQS + "#entries"), (CASES, CASES + "#cases"), (TASKS, TASKS), (page, page)):
            with self.subTest(rel=rel):
                good = self.read(rel)
                self.write(rel, good.replace("勿手改 -->\n", "勿手改 -->\n改了"))
                self.assertEqual(self.violations(), [key])
                self.refused(1, "K2 `" + rel, "check")
                self.refused(3, "keel render", "add", "goal", stdin='{"title": "x", "priority": "P0"}')
                self.write(rel, good)
        os.remove(self.path(page))
        self.assertEqual(self.violations(), [])  # 没提交过的，删了也看不出
        self.ok("render")

    def test_render_restores_k2_not_k1(self) -> None:
        self.seed()
        add_card(self.root, title="甲")
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "c")
        good = {rel: self.read(rel) for rel in (REQS, TASKS)}
        self.write(REQS, good[REQS].replace("够快", "手改"))
        os.remove(self.path(TASKS))
        self.assertEqual(self.violations(), [REQS + "#entries", TASKS])
        self.ok("render")
        self.assertEqual({rel: self.read(rel) for rel in good}, good)
        self.write(DD + "state/tasks/T-1.json", "{}\n")
        self.refused(3, "状态文件被非工具改动", "render")

    def overwritten(self) -> "list[str]":
        d = self.path(".keel/overwritten")
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def test_end_marker_moved_over_sections(self) -> None:
        """结束标记被移到文件末尾：吞掉了后面的章节。认得出就拒绝，认不出也要留底。"""
        end = "<!-- keel:generated end entries -->\n"
        for tail in ("<!-- keel:section 范围边界 required -->\n## 7. 范围边界\n人写的尾部\n", "人写的尾部，没有标记\n"):
            with self.subTest(tail=tail):
                self.write(REQS, HEAD + "<!-- keel:generated begin entries -->\n" + end + tail)
                self.ok("render")
                bad = self.read(REQS).replace(end, "") + end
                self.write(REQS, bad)
                if "section" in tail:
                    for args in (("render",), ("add", "goal")):
                        self.refused(3, "从 git 还原", *args, stdin='{"title": "x", "priority": "P0"}')
                        self.assertNotIn("render` 从", run_keel(self.root, *args, stdin="{}")[2])
                    self.assertEqual((self.read(REQS), self.overwritten()), (bad, []))
                else:
                    out = self.ok("render")
                    self.assertNotIn("人写的尾部", self.read(REQS))
                    self.assertEqual(self.read(re.findall(r"\.keel/overwritten/\S+\.md", out)[0]), bad)

    def test_text_written_inside_region_is_kept(self) -> None:
        self.seed(REQS)
        self.ok("render")
        saved = []
        for n in range(2):  # 同一秒里再来一次，也不互相覆盖
            bad = self.read(REQS).replace("## 5. 追溯", f"人写在生成区里的第 {n} 段\n\n## 5. 追溯")
            self.write(REQS, bad)
            self.refused(3, ".keel/overwritten/", "add", "goal", stdin='{"title": "x", "priority": "P0"}')
            saved += re.findall(r"\.keel/overwritten/\S+\.md", self.ok("render"))
            self.assertEqual(self.read(saved[-1]), bad)
            self.assertNotIn("人写在", self.read(REQS))
        self.assertEqual(len(set(saved)), 2)
        self.assertEqual(self.ok("render"), "")  # 没有手改就不留底
        self.assertEqual(len(self.overwritten()), 2)

    def test_unregistered_region_text_is_kept(self) -> None:
        """doc new 写完文件、登记之前断掉：第一次接管时区里手写的内容要留底，骨架占位和已提交的不用。"""
        for kind, rel in (("requirements", REQS), ("test-cases", CASES), ("verify-report", DD + "verify-report.md")):
            with self.subTest(kind=kind):
                with mock.patch.object(render, "requirement_pages", return_value={}):
                    doc.new(self.p, kind)
                self.assertNotIn(store.region_key(rel), self.p.manifest())
                blank = self.read(rel)
                self.assertIn(f"\n{render.PLACEHOLDER}\n", blank)
                self.ok("render")
                self.assertEqual(self.overwritten(), [])
                self.unregister(rel)
                self.ok("render")  # 已经是要写入的内容
                self.assertEqual(self.overwritten(), [])
                self.unregister(rel)
                bad = blank.replace(render.PLACEHOLDER, "人写在里面的话")
                self.write(rel, bad)
                code, out, err = run_keel(self.root, "add", "goal", stdin='{"title": "x", "priority": "P0"}')
                self.assertEqual(code, 0, err)
                self.assertRegex(out, r"^F-[0-9]+\n$")
                saved = re.findall(r"原文件存在 (\.keel/overwritten/\S+\.md)", err)
                self.assertEqual([self.read(s) for s in saved], [bad])
                self.assertNotIn("人写在", self.read(rel))
                shutil.rmtree(self.path(".keel/overwritten"))
                # 新克隆的仓没有登记，但 HEAD 里有
                git(self.root, "add", "docs")
                git(self.root, "commit", "-qm", "c")
                self.unregister(rel)
                self.ok("add", "goal", stdin='{"title": "x", "priority": "P0"}')
                self.assertEqual(self.overwritten(), [])

    def unregister(self, rel: str) -> None:
        with self.p.lock():
            self.p.save_manifest({k: v for k, v in self.p.manifest().items() if k != store.region_key(rel)})

    def test_text_appended_to_generated_file_is_kept(self) -> None:
        self.seed(REQS)
        self.tree(2, 1)
        with mock.patch.object(layout, "SIZE_TARGET", 1000), self.p.lock():
            render.render_all(self.p)
        bad = {}
        for rel in (TASKS, DD + "01-requirements-F-1.md"):  # 分页会因不再需要而被删，同样要留底
            bad[rel] = self.read(rel) + "人追加的备注\n"
            self.write(rel, bad[rel])
        out = self.ok("render")
        self.assertFalse(os.path.exists(self.path(DD + "01-requirements-F-1.md")))
        saved = re.findall(r"\.keel/overwritten/\S+\.md", out)
        self.assertEqual(sorted(map(self.read, saved)), sorted(bad.values()))

    def test_page_size_counts_trailing_newline(self) -> None:
        units: list[render.Unit] = [({"id": "REQ-1"}, []), ({"id": "REQ-2"}, [])]
        for size, pages in ((99, 1), (100, 2)):  # 两条合在一页共 size 字节，另加末尾换行
            with mock.patch.object(layout, "SIZE_TARGET", 100):
                got = render._paged(REQS, {"id": "F-1"}, units, lambda g, us, n=size: "x" * (n if len(us) == 2 else 40))
            self.assertEqual(len(got), pages)
            self.assertTrue(all(len(t) <= 100 for t in got.values()))

    def test_edit_outside_region_ok(self) -> None:
        self.seed()
        add_card(self.root)
        self.write(REQS, self.read(REQS).replace("正文", "改过的前言").replace("\n", "\r\n"))
        self.assertEqual(self.violations(), [])
        add_card(self.root, refs=["AC-1"])
        text = self.read(REQS)
        self.assertIn("改过的前言", text)
        self.assertIn("T-1、T-2", text)
        self.assertNotIn("\n", text.replace("\r\n", ""))  # 换行保持原样
        self.assertEqual(self.violations(), [])
        man = self.p.manifest()
        self.assertIn(REQS + "#entries", man)
        self.assertNotIn(REQS, man)

    def test_bad_markers_refused_before_writing(self) -> None:
        begin, end = EMPTY_REGIONS.splitlines()[:2]
        for text in ("# 没有标记\n", begin + begin + end, end + begin, begin):
            self.write(REQS, text)
            self.refused(3, "keel doc new requirements", "add", "goal", stdin='{"title": "x", "priority": "P0"}')
            self.assertEqual(self.read(REQS), text)
        self.assertFalse(os.path.exists(self.path(DD + "state/goals")))

    def test_handwritten_04_not_overwritten(self) -> None:
        self.write(TASKS, "# 手写的任务\n")
        self.refused(3, "整份由 keel 生成", "render")
        self.assertEqual(self.read(TASKS), "# 手写的任务\n")
        os.remove(self.path(TASKS))
        add_card(self.root)
        self.assertEqual(self.generated(), {"04-dev-tasks.md"})

    def test_other_branch_not_rendered(self) -> None:
        self.seed()
        add_card(self.root)
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "c")
        git(self.root, "checkout", "-q", "-b", "card-1")
        good = self.read(TASKS)
        self.write(TASKS, good.replace("做 x", "手改"))
        self.refused(3, "git checkout HEAD -- " + TASKS, "render")

    # ---- 转义 ----

    def test_user_content_cannot_break_views(self) -> None:
        self.seed()
        evil = "a|b \\| `c|d` ` <b> <!-- keel:generated end entries --> z\n## 标题"
        goal = {"id": "F-1", "title": evil, "priority": "P0"}
        recs: render.Recs = {k: {} for k in render._KINDS}
        recs["goal"]["F-1"] = goal
        recs["req"]["REQ-1"] = {"id": "REQ-1", "goal": "F-1", "type": "非功能", "title": evil}
        recs["ac"]["AC-1"] = {"id": "AC-1", "req": "REQ-1", "subject": evil, "response": evil, "verify": evil}
        recs["case"]["TC-1"] = {"id": "TC-1", "acs": ["AC-1"], "scenario": evil, "impl": evil}
        recs["task"]["T-1"] = {"id": "T-1", "title": evil, "description": evil, "refs": ["AC-1"], "files": [evil],
                               "steps": [evil], "record": DD + "audit/a (1)|b/"}
        for build, main, name in ((render._requirements, REQS, "entries"), (render._cases, CASES, "cases"), (render._tasks, TASKS, "tasks")):
            text = build(recs)[main]
            self.assertEqual(store.region_text(text, name), text.rstrip("\n"))
            self.assertNotIn("\n## 标题", text)
            for table in re.findall(r"(?:^\|.*\n?)+", text, re.M):
                widths = {len(re.findall(r"(?:\\.|[^\\|])+", ln)) for ln in table.splitlines()}  # GFM：反斜杠转义后一个字符
                self.assertEqual(len(widths), 1, table)
        self.assertEqual(render._cell("a|b `c|d` 落单 `"), "a\\|b `c\\|d` 落单 \\`")
        self.assertEqual(render._md("P95 <300 毫秒、`<div>`、<div>"), "P95 <300 毫秒、`<div>`、&lt;div>")

    def test_rule_table_with_pipes(self) -> None:
        """列名和单元格里的竖线不能把规则表撑错列。"""
        self.seed(REQS)
        self.add({"kind": "goal", "ref": "@f", "title": "目标", "priority": "P0"},
                 {"kind": "req", "goal": "@f", "type": "非功能", "title": "限流",
                  "rules": [{"name": "a|b", "columns": ["次数|秒", "动作"], "rows": [["5|10", "拒绝 | 提示"]]}]})
        self.assertIn("**规则「a|b」**：\n\n| 次数\\|秒 | 动作 |\n|---|---|\n| 5\\|10 | 拒绝 \\| 提示 |\n", self.read(REQS))

    def test_injection_rejected(self) -> None:
        for bad in ("a\nb", "a\rb", "x <!-- keel:generated end tasks -->"):
            self.refused(1, "`title`：含换行", "task", "add", stdin=json.dumps({"title": bad}))
        self.assertFalse(os.path.exists(self.path(DD + "state/tasks")))

    def test_symlinked_targets_refused(self) -> None:
        outside = os.path.join(self._tmp.name + "-out")
        os.makedirs(outside, exist_ok=True)
        self.addCleanup(lambda: shutil.rmtree(outside, ignore_errors=True))
        target = os.path.join(outside, "victim.md")
        with open(target, "w", encoding="utf-8") as f:
            f.write("orig")
        for rel in (TASKS, REQS, DD + "04-dev-tasks-F-1.md"):
            os.symlink(target, self.path(rel))
            self.refused(3, "", "backlog", "park", "--slug", "abc", "--note", "n", "--by", "verify")
            self.refused(3, "符号链接", "render")
            os.remove(self.path(rel))
        self.assertFalse(os.path.exists(self.path(DD + "records/backlog")))
        with open(target, encoding="utf-8") as f:
            self.assertEqual(f.read(), "orig")
        # devdocs 目录整体换成符号链接
        real = self.path("docs/devdocs")
        os.rename(real, real + ".bak")
        os.symlink(outside, real)
        with self.p.lock(), self.assertRaises(store.KeelError) as cm:
            store.write_atomic(self.p, TASKS, b"x")
        self.assertEqual(cm.exception.code, 3)
        self.assertFalse(os.path.exists(os.path.join(outside, "04-dev-tasks.md")))

    # ---- 项目级汇总 ----

    def test_project_views(self) -> None:
        add_record(self.root, "bug", "login-500")
        self.ok("backlog", "park", "--slug", "abc", "--note", "以后|再做", "--by", "verify")
        self.ok("render")
        self.assertEqual(sorted(os.listdir(self.path(".keel/views"))), ["adr.md", "backlog.md", "bugs.md", "log.md"])
        self.assertIn("login-500 | 待修复 | P1 | 用户反馈 | feat/x |", self.read(".keel/views/bugs.md"))
        self.assertIn("| parked | 以后\\|再做 | feat/x |", self.read(".keel/views/backlog.md"))
        self.assertIn("# 架构决策\n\n无\n", self.read(".keel/views/adr.md"))
        self.assertIn("# 功能日志\n\n无\n", self.read(".keel/views/log.md"))
        self.assertNotIn(".keel/views", git(self.root, "status", "--porcelain", "-uall"))
        self.assertFalse(os.path.exists(self.path(DD + "backlog.md")))

    def test_render_cmd_refuses_unmigrated(self) -> None:
        root = make_project(tempfile.mkdtemp(dir=self._tmp.name))
        self.assertEqual(run_keel(root, "render")[0], 3)


if __name__ == "__main__":
    unittest.main()
