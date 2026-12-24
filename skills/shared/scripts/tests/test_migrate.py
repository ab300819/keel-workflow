"""旧项目迁移：真实 git、真实钩子，夹具在 fixtures/migrate/，内容自造。"""
import json
import os
import re
import shutil
import tempfile
import unittest
from typing import Any
from unittest import mock

from helpers import CHAIN, LOG, git, make_project, new_doc, run_keel, try_git
from keellib import migrate, schema, store
from keellib.store import Project

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "migrate")
DD = "docs/devdocs/"
DRAFT, REPORT = ".keel/migration-draft.json", ".keel/migration-report.md"
HISTORY = (DD + "archive/01-requirements-archive.md", DD + "audit/migration-v3.md", DD + "audit/migration-v3-backlog.md")
START = ("req", "start", "--title", "续做旧需求")
# 夹具 -> 没做完的部分里该迁入的旧 AC
EXPECTED_ACS: "dict[str, set[str]]" = {
    "ledger-v3": {"AC-003"}, "tasks-v2": set(), "split-tables": set(), "handwritten-lists": {"AC-002", "AC-003"},
    "handwritten-files": {"AC-01"}}
# 草稿里空着的必填字段，替模型填的内容
BLANKS: "dict[str, Any]" = {
    "found_by": "用户反馈", "severity": "P2", "why": "原文没写", "status": {"bug": "待修复", "adr": "已采纳", "backlog": "parked", "task": "待开发"},
    "created_by_skill": "backlog", "title": "补的标题", "note": "补的说明", "priority": "P1", "subject": "系统", "response": "照原文执行",
    "verify": "接口测试", "actor": "用户", "steps": [{"text": "用户操作"}], "input": "见场景", "expected": "符合 AC", "scenario": "补的场景",
    "description": "照原文实现", "review_profile": "guarded", "level": "unit", "goal": "补的目标", "question": "补的问题",
    "impact": "不影响开工", "owner": "用户", "acceptance": "待验证", "exploration_mode": False,
    "root_cause": "旧记录没写", "regression": "旧记录没写", "reason": "旧记录没写"}


def fill(d: "dict[str, Any]") -> None:
    """替模型补草稿：只留没做完的卡和它们引用的条目（一张卡也没有就全留），空字段填占位。"""
    items: list[dict[str, Any]] = [i for i in d["items"] if i.get("status") not in ("已完成", "已取消")]
    if d["stage"] == "进行中的需求":
        acs = {i["old_id"] for i in items if i["kind"] == "ac"}
        cards = [i for i in items if i["kind"] == "task"]
        for i in cards:
            i["refs"] = [r for r in i.get("refs") or [] if r in acs or r in d["known"]] or ["@ac"]
        if cards:
            acs &= {r for i in cards for r in i["refs"]}
        cases = [i for i in items if i["kind"] == "case" and set(i.get("acs") or ()) & acs]
        for i in cases:
            i["acs"] = [a for a in i["acs"] if a in acs]
        kept = [i for i in items if i["kind"] == "ac" and i["old_id"] in acs]
        reqs = {i["old_id"]: i for i in items if i["kind"] == "req"}
        goals = {i["old_id"]: i for i in items if i["kind"] == "goal"}
        for i in kept:
            i["req"] = i["req"] if i["req"] in reqs else "@req"
        used = {i["req"] for i in kept} if cards else set(reqs)
        for i in reqs.values():
            i["goal"] = i["goal"] if i["goal"] in goals else "@f"
        used_goals = {reqs[r]["goal"] for r in used & reqs.keys()} if cards else set(goals)
        items = [*CHAIN, *(g for k, g in goals.items() if k in used_goals), *(r for k, r in reqs.items() if k in used), *kept, *cases, *cards]
        for g in goals.values():
            g.pop("milestone", None)
    for i in items:
        if "slug" in i:
            i["slug"] = i["slug"] or "old-" + re.sub(r"[^a-z0-9]", "-", i["old_id"].lower())
        for f, v in list(i.items()):
            if v is None and f in BLANKS and (f, i["kind"]) != ("steps", "task"):  # 卡的 steps 可空，写法也不同
                i[f] = BLANKS[f][i["kind"]] if f == "status" else i["old_id"] if f == "title" and i["kind"] != "adr" else BLANKS[f]
    d["items"] = items


class MigrateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = ""

    def load(self, name: str) -> None:
        """夹具铺在主分支 main 上，停在迁移用的短分支。"""
        self.root = make_project(os.path.join(self._t.name, name))
        shutil.copytree(os.path.join(FIXTURES, name), self.root, dirs_exist_ok=True)
        self.commit("旧项目")
        git(self.root, "checkout", "-q", "-b", "chore/migrate")

    def commit(self, msg: str) -> str:
        git(self.root, "add", "-A")
        p = try_git(self.root, "commit", "-qm", msg)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return git(self.root, "rev-parse", "HEAD")

    def ok(self, *args: str, stdin: Any = None) -> str:
        code, out, err = run_keel(self.root, *args, stdin=None if stdin is None else json.dumps(stdin))
        self.assertEqual(code, 0, out + err)
        return out

    def refused(self, *args: str, has: str, code: int = 1) -> str:
        rc, out, err = run_keel(self.root, *args)
        self.assertEqual(rc, code, out + err)
        self.assertIn(has, err)
        return err

    def read(self, rel: str) -> str:
        with open(os.path.join(self.root, rel), encoding="utf-8") as f:
            return f.read()

    def write(self, rel: str, text: str) -> None:
        with open(os.path.join(self.root, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def draft(self, *args: str) -> "dict[str, Any]":
        self.ok("migrate", "--draft", *args)
        d: dict[str, Any] = json.loads(self.read(DRAFT))
        return d

    def apply(self, d: "dict[str, Any]") -> None:
        self.write(DRAFT, json.dumps(d, ensure_ascii=False))
        self.ok("migrate", "--apply")

    def project_stage(self, name: str) -> str:
        """迁完项目级内容并合入主分支，停在 main；返回迁移前的提交。"""
        self.load(name)
        before = git(self.root, "rev-parse", "HEAD")
        d = self.draft()
        fill(d)
        self.apply(d)
        new_doc(self.root, "retrofit-report")
        with open(os.path.join(self.root, DD + "00-retrofit-report.md"), "a", encoding="utf-8") as f:
            f.write("\n" + self.read(REPORT).split("## 编号映射\n")[1])
        self.ok("doc", "check")
        self.commit("迁移项目级内容")
        git(self.root, "checkout", "-q", "main")
        git(self.root, "merge", "-q", "--no-edit", "chore/migrate")
        self.assertEqual(json.loads(self.read(DD + "records/meta.json"))["migrated_from"], before)
        return before

    def requirement_stage(self, before: str) -> "dict[str, Any]":
        git(self.root, "checkout", "-q", "-b", "feat/rest")
        self.ok(*START)
        return self.draft("--from", before)

    def rows(self, kind: str) -> "list[dict[str, Any]]":
        rows: list[dict[str, Any]] = json.loads(self.ok("list", kind, "--json"))
        return rows

    def snapshot(self) -> "tuple[str, str, dict[str, bytes]]":
        files = {}
        for base, _, names in os.walk(os.path.join(self.root, "docs")):
            for n in names:
                p = os.path.join(base, n)
                with open(p, "rb") as f:
                    files[p] = f.read()
        return git(self.root, "status", "--porcelain"), git(self.root, "write-tree"), files

    def test_project_then_requirement(self) -> None:
        for name, want in EXPECTED_ACS.items():
            with self.subTest(name):
                before = self.project_stage(name)
                left = git(self.root, "ls-files", DD)
                self.assertNotRegex(left, r"(?m)devdocs/(0[1-5]|state/|bugs/|insights/|backlog\.md|(verify|readiness)-report)")
                d = self.requirement_stage(before)
                for i in d["items"] + json.loads(self.read(".keel/migration-draft.applied.json"))["items"]:
                    want_fields = {f for f in schema.FIELDS[i["kind"]] if not schema.tool_owned(i["kind"], f)}
                    if i.get("type") == "非功能":
                        want_fields -= set(schema._FUNCTIONAL_ONLY)
                    self.assertLessEqual(want_fields, set(i), i["old_id"])
                fill(d)
                self.assertEqual({i["old_id"] for i in d["items"] if i["kind"] == "ac" and "old_id" in i}, want)
                self.apply(d)
                self.assertEqual({t["status"] for t in self.rows("task")} & {"已完成", "已取消"}, set())
                for kind in ("requirements", "design", "test-cases"):
                    new_doc(self.root, kind)
                acs, had = [a["id"] for a in self.rows("ac")], {t["id"] for t in self.rows("task")}
                self.assertEqual(len(acs), len([i for i in d["items"] if i["kind"] == "ac"]))
                added = self.ok("task", "add", stdin=[{"title": "接着加的卡", "description": "做", "refs": [a]} for a in acs]).split()
                self.assertEqual([t["refs"] for t in self.rows("task") if t["id"] in set(added) - had], [[a] for a in acs])
                self.ok("doc", "check")
                self.commit("迁入没做完的需求")  # 真实钩子：K1、K2、K6、K7
                for t in self.rows("task"):
                    end = (("--profile", "fast", "--test-exempt-reason", "只验证流程", "--status", "已完成") if t["id"] in set(added) - had
                           else ("--status", "已取消", "--cancel-reason", "只验证流程"))
                    self.ok("task", "set", t["id"], *end)
                self.commit("了结")
                self.ok("req", "close", stdin=LOG)
                self.commit("收尾")
                git(self.root, "checkout", "-q", "main")
                git(self.root, "merge", "-q", "--no-edit", "feat/rest")
                self.assertFalse(os.path.exists(os.path.join(self.root, DD + "state")))
                for p in git(self.root, "ls-tree", "-r", "--name-only", before, "--", *HISTORY).split():  # 迁移加一次收尾后手写备份不变
                    self.assertEqual(git(self.root, "rev-parse", "HEAD:" + p), git(self.root, "rev-parse", f"{before}:{p}"), p)

    def test_draft_belongs_to_its_requirement(self) -> None:
        """草稿不进 git，切了分支还在：不能写进另一个需求。"""
        before = self.project_stage("ledger-v3")
        d = self.requirement_stage(before)
        fill(d)
        self.write(DRAFT, json.dumps(d))
        self.commit("开始")
        git(self.root, "checkout", "-q", "-b", "feat/other", "main")
        self.ok("req", "start", "--title", "另一个需求")
        self.refused("migrate", "--apply", has="feat/rest")
        self.assertEqual((self.rows("task"), json.loads(self.read(DRAFT))), ([], d))
        self.commit("开始")
        git(self.root, "checkout", "-q", "feat/rest")
        self.ok("migrate", "--apply")
        self.assertTrue(self.rows("task"))

    def test_rm_removes_migrated_document(self) -> None:
        """迁来的记录沿用旧文件名，删记录时按记录里写的路径删；正文提到自己不算被引用。"""
        self.load("handwritten-files")
        d = self.draft()
        fill(d)
        self.apply(d)
        self.commit("迁移")
        for kind, field in (("adr", "body"), ("backlog", "detail")):
            with self.subTest(kind):
                rec = next(r for r in self.rows(kind) if r[field])
                self.write(rec[field], self.read(rec[field]) + f"\n即 {rec['id']}\n")
                self.commit("正文提到自己")
                self.assertIn(rec[field], self.ok("rm", rec["id"]))
                self.assertFalse(os.path.exists(os.path.join(self.root, rec[field])))
                self.commit("删掉")

    def test_rm_keeps_document_shared_by_split_records(self) -> None:
        """一份旧文件拆成两条记录：删一条时正文留给另一条，都删了才删正文。"""
        self.load("handwritten-files")
        d = self.draft()
        fill(d)
        adr = next(i for i in d["items"] if i["kind"] == "adr")
        d["items"].append({**adr, "slug": "second-half"})
        self.apply(d)
        self.commit("迁移")
        first, second = self.rows("adr")
        self.assertEqual(first["body"], second["body"])
        self.write(first["body"], self.read(first["body"]).replace(first["id"], "旧决策"))
        self.commit("正文只提还留着的那条")
        self.ok("rm", first["id"])
        self.assertTrue(os.path.exists(os.path.join(self.root, first["body"])))
        self.ok("rm", second["id"])
        self.assertFalse(os.path.exists(os.path.join(self.root, first["body"])))

    def test_rm_keeps_document_shared_across_kinds(self) -> None:
        """同一份旧文件既是决策正文又是暂缓项详情：先删哪一边，另一边的文件都还在。"""
        for order in (("adr", "backlog"), ("backlog", "adr")):
            with self.subTest(order):
                shutil.rmtree(os.path.join(self._t.name, "handwritten-files"), ignore_errors=True)
                self.load("handwritten-files")
                d = self.draft()
                fill(d)
                adr = next(i for i in d["items"] if i["kind"] == "adr")
                next(i for i in d["items"] if i["kind"] == "backlog")["detail"] = adr["body"]
                self.apply(d)
                path = os.path.join(self.root, adr["body"])
                self.write(adr["body"], "# 共用的正文\n")
                self.commit("迁移")
                first, second = (next(x["id"] for x in self.rows(k) if adr["body"] in (x.get("body"), x.get("detail"))) for k in order)
                self.ok("rm", first)
                self.assertTrue(os.path.exists(path))
                self.ok("rm", second)
                self.assertFalse(os.path.exists(path))

    def test_draft_lists_every_field(self) -> None:
        """没抽到的字段在草稿里是 null，并逐条列在报告里；选填的留 null 也能写入。"""
        self.load("tasks-v2")
        self.put({"05-bugfix-log.md": "# 日志\n\n## BUG-001 登录失败\n\n- 严重程度：P1\n- 状态：待修复\n\n点两次才行。\n",
                  "05-insights.md": "# 洞察\n\n## INS-001 支持 Excel\n\n有一家只给 xlsx。\n"})
        d = self.draft()
        bug, idea = d["items"]
        self.assertEqual((bug["root_cause"], bug["regression"], idea["detail"], idea["reason"]), (None,) * 4)
        report = self.read(REPORT)
        self.assertIn("- BUG-001（bug）：必填 slug、found_by；选填 root_cause、regression\n", report)
        self.assertRegex(report, r"- INS-001（backlog）：必填 slug；选填 .*detail")
        self.write(DRAFT, json.dumps({**d, "items": [{**bug, "slug": "login-fails"}, {**idea, "slug": "support-excel"}]}))
        self.assertNotIn("root_cause", self.refused("migrate", "--apply", has="`found_by`：必填"))
        self.apply({**d, "items": [{**bug, "slug": "login-fails", "found_by": "用户反馈"}, {**idea, "slug": "support-excel"}]})
        self.assertEqual((self.rows("bug")[0]["root_cause"], self.rows("backlog")[0]["detail"]), (None, None))
        after = self.read(REPORT).split("## 下一步\n")[1].split("## ")[0]
        self.assertEqual(after.count("\n- "), 1)
        self.assertIn("version-migration.md", after)

    def test_extracted_fields(self) -> None:
        self.load("ledger-v3")
        bug, adr, bl = self.draft()["items"]
        self.assertEqual({k: bug[k] for k in ("old_id", "date", "title", "status", "severity", "found_by", "root_cause", "regression", "fix_commits")},
                         {"old_id": "BUG-001", "date": "2026-11-20", "title": "重复借阅", "status": "已修复", "severity": "P1",
                          "found_by": "用户反馈", "root_cause": "没有判重", "regression": "test_borrow", "fix_commits": ["app@1a2b3c4"]})
        self.assertIn("要能追查谁借过", bug["source_text"] + adr["source_text"])
        self.assertEqual((adr["title"], adr["status"], adr["date"]), ("借阅记录只增不改", "已采纳", git(self.root, "show", "-s", "--format=%as")))
        self.assertEqual((bl["old_id"], bl["created_by_skill"], bl["related_ids"]), ("F-001#1", "dev-workflow", ["BUG-001"]))
        self.refused("migrate", "--draft", has="已存在")  # 不覆盖补过的草稿

        before = self.project_stage("handwritten-lists")
        items = {i["old_id"]: i for i in self.requirement_stage(before)["items"]}
        self.assertEqual({k: i["status"] for k, i in items.items() if i["kind"] == "task"},
                         {"T-001": "已完成", "T-002": "进行中", "T-003": "待开发"})
        self.assertEqual([items[k]["title"] for k in ("T-001", "T-002", "T-003")], ["解析 CSV", "报错指出行号", "规则匹配"])
        self.assertNotRegex(items["T-001"]["description"], "[✅🔄⬜]")
        self.assertEqual((items["AC-003"]["req"], items["US-002"]["goal"], items["T-002"]["refs"]), ("US-002", "F-002", ["AC-002"]))
        self.assertIn("不认识的编号前缀 ZZ", self.read(REPORT))
        self.assertEqual(items["T-003"]["depends_on"], ["T-002"])
        self.assertIn("T-003 的 depends_on 括号里提到 T-001，没算进去", self.read(REPORT))
        d = json.loads(self.read(DRAFT))
        fill(d)
        for i in d["items"]:
            if i.get("old_id") == "T-002":
                i["depends_on"] = ["T-003"]
        self.write(DRAFT, json.dumps(d))
        self.refused("migrate", "--apply", has="依赖成环：T-002 → T-003 → T-002")

    def test_table_title_drops_status_mark(self) -> None:
        self.load("tasks-v2")
        self.put({"05-bugfix-log.md": "# 日志\n\n| 编号 | 标题 | 严重程度 |\n|---|---|---|\n| BUG-001 | 登录失败 ✅ | P1 |\n"})
        bug = self.draft()["items"][0]
        self.assertEqual((bug["title"], bug["status"]), ("登录失败", "已修复"))

    def test_title_untouched_when_status_is_written(self) -> None:
        self.load("tasks-v2")
        self.put({"05-bugfix-log.md": "# 日志\n\n| 编号 | 标题 | 状态 |\n|---|---|---|\n| BUG-001 | 展示 ✅ 已修复（点击后返回列表） | 待修复 |\n"})
        bug = self.draft()["items"][0]
        self.assertEqual((bug["title"], bug["status"]), ("展示 ✅ 已修复（点击后返回列表）", "待修复"))

    def test_mark_is_content_outside_title_status(self) -> None:
        """编号格里编号后面的正文、外部建议的标题，符号都是内容。"""
        self.load("tasks-v2")
        self.put({"05-bugfix-log.md": "# 日志\n\n| 编号 | 描述 |\n|---|---|\n| BUG-001：支持 ✅ 图标 | 调整按钮 |\n| BUG-002 ✅ 已修复 | 改颜色 |\n",
                  "insights/INS-01.md": "# INS-01 ✅ 显示图标\n\n内容\n"})
        got = {i["old_id"]: i for i in self.draft()["items"]}
        self.assertEqual((got["BUG-001"]["title"], got["BUG-001"]["status"]), ("支持 ✅ 图标", None))
        self.assertEqual((got["BUG-002"]["title"], got["BUG-002"]["status"]), ("改颜色", "已修复"))
        self.assertEqual((got["INS-01"]["note"], got["INS-01"]["status"]), ("✅ 显示图标", "parked"))

    def test_name_column_beats_id_cell(self) -> None:
        self.load("tasks-v2")
        self.put({"04-dev-tasks.md": "# 任务\n\n| 编号 | 任务名称 | 状态 |\n|---|---|---|\n| T-01 ✅：已验收 | 登录接口 | 已完成 |\n"})
        before = git(self.root, "rev-parse", "HEAD")
        git(self.root, "rm", "-rq", "docs")
        self.ok("init")
        self.commit("新格式")
        git(self.root, "checkout", "-q", "main")
        git(self.root, "merge", "-q", "chore/migrate")
        task = next(i for i in self.requirement_stage(before)["items"] if i["old_id"] == "T-01")
        self.assertEqual((task["title"], task["status"]), ("登录接口", "已完成"))

    def test_repeated_commit_rows_all_kept(self) -> None:
        """一行一个提交号、同一标签重复写，全部迁入。"""
        self.load("tasks-v2")
        self.put({"04-dev-tasks.md": "# 任务\n\n#### T-01: 守卫助手\n\n| 属性 | 内容 |\n|------|------|\n| **状态** | 已完成 |\n"
                  "| **commits** | `app@1111111` |\n| **commits** | `app@2222222`（patch_id `abc`）补丁 |\n"})
        before = git(self.root, "rev-parse", "HEAD")
        git(self.root, "rm", "-rq", "docs")
        self.ok("init")
        self.commit("新格式")
        git(self.root, "checkout", "-q", "main")
        git(self.root, "merge", "-q", "chore/migrate")
        task = next(i for i in self.requirement_stage(before)["items"] if i["old_id"] == "T-01")
        self.assertEqual([c["ref"] for c in task["commits"]], ["app@1111111", "app@2222222"])

    def test_status_mark_in_title(self) -> None:
        """只认标题开头或末尾的状态，正文里的符号原样留着。"""
        cases = {"登录接口 ✅": ("登录接口", "已完成"), "登录接口 ✅ 已完成（2026-10-01）": ("登录接口", "已完成"),
                 "🔍 登录接口": ("登录接口", "review_pending"), "显示 ✅ 图标": ("显示 ✅ 图标", None),
                 "显示 ✅ 完成图标": ("显示 ✅ 完成图标", None), "显示 ✅ 图标 🔄": ("显示 ✅ 图标", "进行中"),
                 "展示 ✅ 完成，点击后返回列表": ("展示 ✅ 完成，点击后返回列表", None)}
        rows = "".join(f"| T-{i} | {t} |\n" for i, t in enumerate(cases, 1))
        for col in ("标题", "任务名称", "任务"):
            with self.subTest(col), tempfile.TemporaryDirectory() as tmp:
                self.root = make_project(tmp)
                self.put({"04-dev-tasks.md": f"# 任务\n\n| 编号 | {col} |\n|---|---|\n{rows}",
                          "03-test-cases.md": "# 用例\n\n| 编号 | 测试场景 |\n|---|---|\n| UT-001 | 按钮显示 ✅ |\n"})
                before = git(self.root, "rev-parse", "HEAD")
                git(self.root, "rm", "-q", DD + "04-dev-tasks.md", DD + "03-test-cases.md")
                self.ok("init")
                self.commit("新格式")
                items = self.requirement_stage(before)["items"]
                self.assertEqual([i["scenario"] for i in items if i["kind"] == "case"], ["按钮显示 ✅"])  # 没有状态的类型不动
                self.assertIn("T-1 的状态取自标题 `登录接口 ✅` 里的 `✅`", self.read(REPORT))
                got = {i["old_id"]: (i["title"], i["status"]) for i in items if i["kind"] == "task"}
                self.assertEqual(got, {f"T-{i}": w for i, w in enumerate(cases.values(), 1)})

    def test_new_requirement_after_project_migration(self) -> None:
        self.project_stage("ledger-v3")
        git(self.root, "checkout", "-q", "-b", "feat/new")
        self.ok("req", "start", "--title", "全新的需求")
        self.assertEqual(self.ok("add", stdin=list(CHAIN)).split(), ["F-1", "REQ-1", "AC-1"])
        self.commit("开始")

    def test_reverse_order_refused(self) -> None:
        self.load("ledger-v3")
        head = git(self.root, "rev-parse", "HEAD")
        self.refused("migrate", "--draft", "--from", head, has="次序反了：先迁项目级内容")
        self.assertFalse(os.path.exists(os.path.join(self.root, DRAFT)))
        git(self.root, "checkout", "-q", "main")
        self.refused("migrate", "--draft", has="先从主分支另开分支")
        before = self.project_stage("tasks-v2")
        git(self.root, "checkout", "-q", "-b", "feat/rest")
        self.refused("migrate", "--draft", "--from", before, has="req start", code=3)
        self.refused("migrate", "--draft", has=before)  # 项目级迁过了，给出下一步的命令
        self.ok(*START)
        self.refused("migrate", "--draft", "--from", "HEAD", has="迁移前的提交")
        self.refused("migrate", "--apply", has="--draft")
        self.refused("migrate", "--apply", "--from", before, has="--from", code=2)

    def test_dep_and_derived_from_split(self) -> None:
        """前置和来源没迁的去掉并写进报告；迁了的换成新编号。"""
        before = self.project_stage("ledger-v3")
        d = self.requirement_stage(before)
        fill(d)
        self.apply(d)
        listing, export = self.rows("task")
        self.assertEqual((listing["title"], listing["depends_on"], listing["status"], listing["commits"][0]["ref"]),
                         ("借阅列表", [], "进行中", "app@2b3c4d5"))
        self.assertEqual((export["depends_on"], export["derived_from"], export["record"]), ([listing["id"]], None, None))
        report = self.read(REPORT)
        self.assertIn("T-02（task） 的 depends_on 去掉了 `T-01`", report)
        self.assertIn("T-03（task） 的 derived_from 去掉了 `T-01`", report)
        design = self.read(".keel/migrated/02-system-design.md")
        self.assertIn(f"见 {listing['id']}", design)
        self.assertRegex(design, r"### ADR-\d{4}-\d\d-\d\d-old-adr-001 ")  # 项目级编号取自 00-retrofit-report.md 里的映射表

    def test_only_01_02_can_continue(self) -> None:
        """还没拆卡的旧项目：01、02 迁进来就能接着拆。"""
        self.load("ledger-v3")
        git(self.root, "checkout", "-q", "main")
        git(self.root, "rm", "-rqf", DD + "state", DD + "04-dev-tasks.md", DD + "03-test-cases.md", DD + "audit", DD + "archive")
        self.commit("只剩 01 02")
        git(self.root, "branch", "-D", "chore/migrate")
        git(self.root, "checkout", "-q", "-b", "chore/migrate")
        before = git(self.root, "rev-parse", "HEAD")
        d = self.draft()
        fill(d)
        self.apply(d)
        self.commit("迁移项目级内容")
        git(self.root, "checkout", "-q", "main")
        git(self.root, "merge", "-q", "--no-edit", "chore/migrate")
        d = self.requirement_stage(before)
        fill(d)
        self.apply(d)
        self.assertEqual(self.rows("task"), [])
        new_doc(self.root, "requirements")
        new_doc(self.root, "design")
        acs = [a["id"] for a in self.rows("ac")]
        self.assertEqual(len(acs), 4)  # 三条旧的，一条补的
        self.ok("task", "add", stdin={"title": "拆出的卡", "description": "做", "refs": acs[:1]})
        self.ok("doc", "check")
        self.commit("接着拆")

    def test_history_bytes_unchanged(self) -> None:
        self.load("ledger-v3")
        with open(os.path.join(self.root, HISTORY[2]), "ab") as f:  # 行尾空格、CRLF、非 UTF-8 都原样
            f.write("- T-02 之后  \r\n".encode() + b"\xff\n")
        self.commit("手写备份")
        want = [git(self.root, "rev-parse", "HEAD:" + p) for p in HISTORY]
        d = self.draft()
        fill(d)
        self.apply(d)
        self.commit("迁移")
        self.assertEqual([git(self.root, "rev-parse", "HEAD:" + p) for p in HISTORY], want)
        text = self.read(DD + "00-context.md")
        adr, bl = self.rows("adr")[0]["id"], self.rows("backlog")[0]["id"]
        self.assertIn(f"借书窗口的约定见 {adr}；`T-01` 已做完，{bl} 还没排期。`ADR-001` 这种写法原样保留。", text)
        self.assertIn("ADR-001 在代码块里", text)
        self.assertEqual(json.loads(self.read(DD + "records/gates.json")), {"K6": {"level": "warn", "reason": "先观察"}})
        self.assertIn("K99", self.read(REPORT))

    def test_apply_all_or_nothing(self) -> None:
        self.load("handwritten-files")
        d = self.draft()
        text = self.read(DRAFT)
        before = self.snapshot()
        self.refused("migrate", "--apply", has="第 1 条 BUG-001 `slug`")  # 还空着
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.read(DRAFT), text)
        fill(d)

        def bad(has: str, **change: Any) -> None:
            self.write(DRAFT, json.dumps({**d, "items": [{**d["items"][0], **change}, *d["items"][1:]]}))
            self.refused("migrate", "--apply", has=has)
            self.assertEqual(self.snapshot(), before)

        bad("`date`", date="2999-01-01")
        bad("`fix_commits`", fix_commits=["没有仓名"])
        bad("kind", kind="task")
        self.write(DRAFT, json.dumps({**d, "main_branch": "trunk"}))
        self.refused("migrate", "--apply", has="没有主分支 trunk")
        self.assertEqual(self.snapshot(), before)
        # 写到一半失败：编号已改写、前几条记录已写好，都要还原
        self.write(DRAFT, json.dumps(d))
        write, seen = store.write_atomic, []

        def failing(project: Project, rel: str, data: bytes, **kw: Any) -> None:
            seen.append(rel)
            if "records/backlog/" in rel:
                raise OSError("磁盘满了")
            write(project, rel, data, **kw)

        with mock.patch.object(store, "write_atomic", failing), self.assertRaises((OSError, store.KeelError)):
            migrate.apply(Project.find(self.root))
        self.assertIn(DD + "README.md", seen)
        self.assertTrue([r for r in seen if "records/bugs/" in r])
        self.assertEqual(self.snapshot(), before)
        self.write(DD + "README.md", "没提交的改动\n")
        dirty = self.snapshot()
        self.refused("migrate", "--apply", has="还不能迁移")
        self.assertEqual(self.snapshot(), dirty)
        git(self.root, "checkout", "-q", "--", DD + "README.md")
        self.ok("migrate", "--apply")
        bug = self.rows("bug")[0]["id"]
        self.assertIn(f"等 `T-9` 做完，见 {bug}。", self.read(DD + "backlog/02-mail-login.md"))  # 文件名以 02- 开头，不是另一套设计
        self.assertIn(f"再看 {bug} 与 {self.rows('adr')[0]['id']}、BL-", self.read(DD + "README.md"))
        self.refused("migrate", "--apply", has="没有 " + DRAFT)  # 草稿已改名，不会重复写入

    def put(self, files: "dict[str, str]", msg: str = "旧文档") -> None:
        for rel, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(self.root, DD + rel)), exist_ok=True)
            self.write(DD + rel, text)
        self.commit(msg)

    def test_hidden_and_nested_refused(self) -> None:
        """让 git 不看改动的旧文档、嵌套仓：不删、不改写，两步都拒绝。"""
        self.load("handwritten-lists")
        self.put({"bugs/BUG-009.md": "# BUG-009 x\n", "adr/index.md": "# 索引\n", "backlog.md": "# 池\n", "README.md": "见 BUG-001\n"})
        d = self.draft()
        fill(d)
        self.write(DRAFT, json.dumps(d))
        for rel in ("05-bugfix-log.md", "05-insights.md", "backlog.md", "bugs/BUG-009.md", "adr/index.md", "README.md"):
            for on, off in (("--assume-unchanged", "--no-assume-unchanged"), ("--skip-worktree", "--no-skip-worktree")):
                with self.subTest(rel=rel, flag=on):
                    old = self.read(DD + rel)
                    git(self.root, "update-index", on, DD + rel)
                    self.write(DD + rel, old + "没提交的内容\n")
                    before = self.snapshot()
                    self.assertIn(rel, self.refused("migrate", "--apply", has="让 git 不看改动"))
                    self.assertEqual(self.snapshot(), before)
                    self.write(DD + rel, old)
                    git(self.root, "update-index", off, DD + rel)
        sub = os.path.join(self.root, DD, "insights", "sub")
        os.makedirs(sub)
        git(sub, "init", "-q")
        git(sub, "commit", "-q", "--allow-empty", "-m", "x")
        self.commit("嵌套仓")
        os.remove(os.path.join(self.root, DRAFT))
        self.refused("migrate", "--draft", has="嵌套的 git 仓")

    def test_draft_refuses_uncommitted(self) -> None:
        self.load("handwritten-lists")
        for rel, text in (("05-insights.md", "改了\n"), ("bugs/BUG-009.md", "# BUG-009 没跟踪\n")):
            with self.subTest(rel):
                os.makedirs(os.path.dirname(os.path.join(self.root, DD + rel)), exist_ok=True)
                self.write(DD + rel, text)
                self.assertIn(rel, self.refused("migrate", "--draft", has="工作区不干净"))
                self.assertFalse(os.path.exists(os.path.join(self.root, DRAFT)))
                git(self.root, "add", "-A")
                git(self.root, "reset", "-q", "--hard")

    def test_same_id_two_definitions(self) -> None:
        self.load("tasks-v2")
        self.put({"05-bugfix-log.md": "# 日志\n\n| 编号 | 描述 | 状态 |\n|---|---|---|\n| BUG-002 | 金额 | 已修复 |\n\n"
                  "## BUG-001 登录失败\n\n- 严重程度：P1\n\n## BUG-001 导出乱码\n\n- 严重程度：P2\n- 根因：没写 BOM\n- 状态：已修复\n\n"
                  "## BUG-002 金额丢小数\n\n- 严重程度：P1\n- 根因：用了浮点\n\n"
                  "## BUG-003 慢\n\n- 严重程度：P1\n\n## BUG-003 慢\n\n- 严重程度：P2\n- 根因：没索引\n"})
        items = {i["old_id"]: i for i in self.draft()["items"]}
        one, two, three = items["BUG-001"], items["BUG-002"], items["BUG-003"]
        self.assertEqual((one["title"], one["severity"], one.get("root_cause"), one["status"]), ("登录失败", "P1", None, None))
        self.assertIn("没写 BOM", one["source_text"])
        self.assertEqual((two["severity"], two["root_cause"], two["status"]), ("P1", "用了浮点", "已修复"))  # 索引一行、正文一节，照常合并
        self.assertEqual((three["severity"], three["root_cause"]), (None, "没索引"))
        report = self.read(REPORT).split("## 要核对的")[1].split("\n## ")[0]
        self.assertRegex(report, r"BUG-001 有几处内容不同的定义.*05-bugfix-log\.md:7 `登录失败`；05-bugfix-log\.md:11 `导出乱码`")
        self.assertIn("BUG-003 的 severity 说法不一致，留空：`P1`；`P2`", report)
        self.assertNotIn("BUG-002", report)

    def test_missed_is_reported(self) -> None:
        """没抽到的每一处都要在报告里，原文件会被删。"""
        self.load("tasks-v2")
        self.put({
            "05-bugfix-log.md": "# 日志\n\n## 已修复\n\n### BUG-001 好的\n\n- 根因：x\n\n## BUG-2025-001 带年份\n\n正文\n\n"
                                "## BUG003 没有连字符\n\n## 登录页白屏\n\n- 原因不明\n\n| 编号 | 描述 |\n|---|---|\n| BUG-2025-009 | 表格里的 |\n",
            "bugs/BUG-2025-03-01-login.md": "# BUG-2025-03-01-login 登录\n", "bugs/index.md": "# 索引\n\n- [BUG-001](x.md) 好的\n",
            "bugs/two.md": "# 合集\n\n## BUG-011 甲\n\n## BUG-012 乙\n",
            "backlog.md": "# 池\n\n- 逾期提醒\n* [ ] 换图标\n", "05-insights.md": "# 洞察\n\n1. 支持 Excel\n", "insights/note.md": "只有一段话\n",
            "04-dev-tasks-x.md": "# 分册\n\n### BUG-007 写错地方\n\n### BUG-001 又提到\n",
            "05-insights-big.md": "# 多\n\n" + "".join(f"- 想法 {n}\n" for n in range(30))})
        got = {i["old_id"] for i in self.draft()["items"]}
        self.assertEqual(got, {"BUG-001", "BUG-011", "BUG-012"})
        report = self.read(REPORT)
        part = report.split("## 没认出的")[1].split("## 要核对的")[0]
        for want in ("05-bugfix-log.md:9", "05-bugfix-log.md:13", "05-bugfix-log.md:15", "05-bugfix-log.md:17", "05-bugfix-log.md:21",
                     "bugs/BUG-2025-03-01-login.md", "backlog.md:3", "backlog.md:4", "05-insights.md:3", "insights/note.md",
                     "BUG-007：写在 04-dev-tasks-x.md:3", "05-insights-big.md：30 行，行号 3-32"):
            self.assertIn(want, part)
        for noise in ("05-bugfix-log.md:1：", "已修复", "05-bugfix-log.md:19", "BUG-001", "bugs/index.md", "bugs/two.md"):
            self.assertNotIn(noise, part)

    def test_missed_led_by_foreign_id(self) -> None:
        """行首是别类条目的编号，不算那条的重复；同类的索引行才算。"""
        self.load("tasks-v2")
        self.put({"05-bugfix-log.md": "# 日志\n\n### BUG-001 登录白屏\n\n- 根因：x\n\n## 其他\n\n- BUG-001 登录白屏\n- BUG-001 还影响导出\n", "bugs/index.md": "# 索引\n\n- [BUG-001](x.md) 登录白屏\n",
                  "05-insights.md": "# 洞察\n\n### INS-001 支持导出\n\n- BUG-001 属于这条\n\n## 其他\n\n- BUG-001 之后想加验证码\n",
                  "insights/index.md": "# 索引\n\n- INS-001 支持导出\n", "backlog/T-26-1.md": "# T-26#1 换图标\n",
                  "backlog.md": "# 池\n\n| 编号 | 描述 |\n|---|---|\n| BUG-001 | 补监控告警 |\n\n- T-26#1 换图标\n"})
        self.assertEqual({i["old_id"] for i in self.draft()["items"]}, {"BUG-001", "INS-001", "T-26#1"})
        part = self.read(REPORT).split("## 没认出的")[1].split("## 要核对的")[0]
        self.assertNotIn("05-bugfix-log.md:9", part)
        for want in ("05-bugfix-log.md:10：- BUG-001 还影响导出", "05-insights.md:9：- BUG-001 之后想加验证码", "backlog.md:5：| BUG-001 | 补监控告警 |"):
            self.assertIn(want, part)
        for noise in ("bugs/index.md", "insights/index.md", "T-26#1", "05-insights.md:5"):
            self.assertNotIn(noise, part)

    def test_rerun_never_duplicates(self) -> None:
        before = self.project_stage("ledger-v3")
        d = self.requirement_stage(before)
        fill(d)
        self.write(DRAFT, json.dumps(d))
        project, draft, report = Project.find(self.root), self.read(DRAFT), self.read(REPORT)
        write = store.write_atomic
        for bad in (".keel/migrated/", REPORT, "state/acs/"):  # 副本、报告、记录写到一半
            fired: list[str] = []

            def failing(p: Project, rel: str, data: bytes, bad: str = bad, fired: "list[str]" = fired, **kw: Any) -> None:
                if bad in rel and not fired:
                    fired.append(rel)
                    raise OSError("磁盘满了")
                write(p, rel, data, **kw)

            with self.subTest(bad), mock.patch.object(store, "write_atomic", failing), self.assertRaises((OSError, store.KeelError)):
                migrate.apply(project)
            self.assertTrue(fired)
            self.assertEqual((self.rows("task"), self.read(DRAFT), self.read(REPORT)), ([], draft, report))
        with mock.patch("keellib.common.render_all", side_effect=OSError("磁盘满了")), self.assertRaises(store.KeelError) as cm:
            migrate.apply(project)
        self.assertIn("已写入，别再执行 migrate --apply", str(cm.exception))
        self.ok("render")
        self.assertEqual(len(self.rows("task")), 2)
        self.refused("migrate", "--apply", has="不会重复写")
        self.assertEqual(len(self.rows("task")), 2)

    def test_restore_then_reuse(self) -> None:
        self.load("ledger-v3")
        d = self.draft()
        fill(d)
        before = self.snapshot()
        self.write(DRAFT, json.dumps(d))
        out = self.ok("migrate", "--apply")
        self.assertIn("撤掉迁移后", out)
        self.assertIn(".keel/migration-draft.applied.json 改名为 " + DRAFT, out)
        git(self.root, "restore", "--source=HEAD", "--staged", "--worktree", "--", "docs/devdocs")
        self.assertEqual(self.snapshot(), before)
        self.refused("migrate", "--apply", has="改名为 " + DRAFT)
        os.replace(os.path.join(self.root, ".keel/migration-draft.applied.json"), os.path.join(self.root, DRAFT))
        self.ok("migrate", "--apply")

    def test_renumber(self) -> None:
        to = {"T-1": ["T-7"], "T-01": ["T-7"], "T-02": ["T-8"], "T-03": ["T-9"], "T-10": ["T-20"], "ADR-001": ["ADR-2026-01-01-x"], "F-01#1": ["BL-2026-01-01-y"]}
        same = ("见 docs/devdocs/adr/ADR-001.md", '<a href="adr/ADR-001.md">决策</a>', "分支 feature/T-1 上", "`T-1`", "ADR-001.md 里",
                "段落\n\n    代码 T-1\n\n    还是 T-1\n", "段落\n\n\t代码 T-1", "[x](a/T-1)", "https://x.cn/T-1", "./T-1/log", "tests/T-1-a/T-1.py")
        for text in same:
            with self.subTest(text):
                self.assertEqual(migrate.renumber(text, to), text)
        for text, want in (("T-1/T-10 一起", "T-7/T-20 一起"), ("见T-1、T-10。", "见T-7、T-20。"), ("T-1/后端", "T-7/后端"), ("需求/T-1", "需求/T-7"),
                           ("F-01#1 与 T-5", "BL-2026-01-01-y 与 `T-5`"), ("- 项\n\n    续行 T-1", "- 项\n\n    续行 T-7"),
                           ("段落\n    T-1 折行", "段落\n    T-7 折行"), ("<b>T-1</b>", "<b>T-7</b>"), ("T-1<br/>T-10", "T-7<br/>T-20"),
                           ("T-1/T-10.", "T-7/T-20."), ("见 T-1.", "见 T-7."), ("`f(x)`（T-1 的）", "`f(x)`（T-7 的）"), ("P1/T-1、T-1/CON", "P1/T-7、T-7/CON")):
            with self.subTest(text):
                self.assertEqual(migrate.renumber(text, to), want)
        for span in ("T-01~03", "T-01～T-03", "T-01/02/03", "T-01 ~ 03", "T-01 到 T-03", "T-01/T-02~T-03", "T-01a/b/c", "T-01a/T-02/b", "T-01/02a/T-03"):
            with self.subTest(span):
                kept: list[str] = []
                self.assertEqual(migrate.renumber(f"一\n做 {span}，再做 T-1", to, kept), f"一\n做 `{span}`，再做 T-7")
                self.assertEqual(kept, [f"2：{span}"])

    def test_kept_spans_in_report(self) -> None:
        before = self.project_stage("ledger-v3")
        d = self.requirement_stage(before)
        fill(d)
        next(i for i in d["items"] if i["kind"] == "task")["description"] = "接着 T-02~03 做"
        self.apply(d)
        self.assertIn("T-02（task） 的 description：T-02~03", self.read(REPORT))
        self.assertIn("接着 `T-02~03` 做", [t["description"] for t in self.rows("task")])

    def test_unmigrated_write_refused_read_ok(self) -> None:
        self.load("ledger-v3")
        before = self.snapshot()
        for args in (("init", "--main", "main"), START, ("render",), ("task", "set", "T-02", "--layer", "x"),
                     ("doc", "new", "retrofit-report")):
            with self.subTest(args):
                self.refused(*args, has="keel migrate", code=3)
        self.ok("task", "list")
        self.ok("check", "--staged")
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
