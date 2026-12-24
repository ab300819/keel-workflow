"""keel next：按台账算阶段。记录直接写盘造场景：只读命令，不走写入校验。"""
import json
import os
import re
import subprocess
import tempfile
import unittest
from typing import Any
from unittest import mock

from helpers import CLEAN_ENV, SCRIPTS, _fill, card_record, git, make_project, run_keel, start_requirement, try_git

from keellib import doc, ids, schema, stage, store
from keellib.store import Project

META = store.STATE_META


class StageTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = os.path.realpath(self._t.name)
        self.root = make_project(os.path.join(self.tmp, "p"))
        start_requirement(self.root)

    def write(self, rel: str, text: str, root: "str | None" = None) -> None:
        path = os.path.join(root or self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def rec(self, kind: str, rid: str, **fields: Any) -> None:
        k = ids.by_kind(kind)
        self.write(f"docs/devdocs/{k.rel_dir}/{rid}.json", json.dumps({**schema.blank(kind), "id": rid, **fields}))

    def card(self, n: int, status: str = "待开发", refs: "list[str] | None" = None, **fields: Any) -> None:
        self.write(f"docs/devdocs/state/tasks/T-{n}.json",
                   json.dumps(card_record(f"T-{n}", refs or ["AC-1"], status=status, **fields)))

    def chain(self, *acs: str) -> None:
        self.rec("goal", "F-1", title="导出")
        self.rec("req", "REQ-1", goal="F-1", type="非功能", title="够快", steps=[])
        for ac in acs or ("AC-1",):
            self.rec("ac", ac, req="REQ-1", subject="系统", response="返回", verify="压测")

    def case(self, *acs: str) -> None:
        self.rec("case", "TC-1", acs=list(acs or ("AC-1",)))

    def docs(self, *kinds: str, filled: bool = True) -> None:
        for kind in kinds or ("requirements", "design"):
            with open(os.path.join(SCRIPTS, "templates", kind + ".md"), encoding="utf-8") as f:
                text = f.read()
            if filled:
                text = _fill(text).replace("### 7.2 本次不包含\n", "### 7.2 本次不包含\n正文\n")
            self.write("docs/devdocs/" + doc.DOCS[kind].path, text)

    def bug(self, name: str = "BUG-2026-12-23-login", status: str = "待修复") -> str:
        self.rec("bug", name, title="登录报 500", status=status)
        return name

    def stage(self, row: int, *words: str) -> str:
        """断言命中的行与建议里的词，返回全部输出。"""
        p = Project.find(self.root)
        got = stage.decide(p)
        out = "\n".join(stage.lines(p))
        self.assertEqual(got.row, row, out)
        for w in words:
            self.assertIn(w, got.advice)
        self.assertTrue(out.startswith("阶段：" + got.name), out)
        self.assertIn("建议：" + got.advice, out)
        return out

    def commit(self) -> None:
        git(self.root, "add", "-A", "docs")
        git(self.root, "commit", "-qm", "c")

    # --- 不在需求分支上，或没有进行中的需求 ---

    def test_branch_checked_out_twice_prefers_main_checkout(self) -> None:
        copy = os.path.join(self.tmp, "copy")
        cur = store.current_branch(Project(self.root)) or ""
        git(self.root, "worktree", "add", "--force", copy, cur)
        self.assertEqual(store.branch_worktree(Project(self.root), cur), self.root)

    def test_row_01(self) -> None:
        os.remove(os.path.join(self.root, META))
        self.stage(1, "先提交")

    def closed(self) -> None:
        git(self.root, "rm", "-q", META)
        git(self.root, "commit", "-qm", "close")

    def test_row_02(self) -> None:
        self.closed()
        self.stage(2, "合入")

    def test_closed_on_origin_main_only(self) -> None:
        self.closed()
        git(self.root, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.stage(3)

    def test_row_03(self) -> None:
        git(self.root, "checkout", "-q", "main")
        self.rec("backlog", "BL-2026-12-23-later", note="以后再说")
        self.rec("backlog", "BL-2026-12-23-done", note="不要了", status="closed")
        self.bug()
        out = self.stage(3, "接着做哪个")
        self.assertIn("「测试需求」，分支 feat/x", out)
        self.assertIn("BL-2026-12-23-later 以后再说", out)
        self.assertNotIn("BL-2026-12-23-done", out)
        self.assertIn("BUG-2026-12-23-login 登录报 500", out)

    def test_row_03_nothing_active(self) -> None:
        git(self.root, "checkout", "-q", "main")
        git(self.root, "branch", "-qD", "feat/x")
        self.stage(3, "问用户做什么")

    def test_row_04(self) -> None:
        wt = os.path.join(self.tmp, "wt")
        self.rec("question", "Q-1", question="要不要含已注销读者")
        self.commit()
        git(self.root, "worktree", "add", "-q", "-b", "feat/x-T-1", wt)
        main, self.root = self.root, wt
        out = self.stage(4, "dev-workflow", "执行者")
        self.assertIn(f"feat/x，在 {main}", out)
        self.assertIn("待确认的问题：Q-1 要不要含已注销读者", out)

    def test_active_requirements(self) -> None:
        git(self.root, "branch", "feat/x-T-1")          # 子工作树的分支：台账是继承来的
        git(self.root, "checkout", "-q", "-b", "feat/bad")
        self.write(META, "{")
        self.commit()
        git(self.root, "checkout", "-q", "main")
        wt = os.path.join(self.tmp, "wt")
        git(self.root, "worktree", "add", "-q", wt, "feat/x")
        p = Project.find(self.root)
        self.assertEqual(stage.active_requirements(p), [stage.Active("测试需求", "feat/x", wt)])
        code, _, err = run_keel(self.root, "req", "abandon", "feat/x", "--reason", "不做了")
        self.assertEqual(code, 0, err)
        self.assertEqual(stage.active_requirements(p), [])

    def test_many_branches_one_batch(self) -> None:
        git(self.root, "checkout", "-q", "main")
        names = [f"b/{n}" for n in range(60)]
        meta = {n: json.dumps({"title": n, "branch": n}) for n in names}
        stream = "".join(f"commit refs/heads/{n}\ncommitter t <t@t> 0 +0000\ndata 1\nx\n"
                         f"M 100644 inline {META}\ndata {len(m)}\n{m}\n" for n, m in meta.items())
        subprocess.run(["git", "-C", self.root, "fast-import", "--quiet"], input=stream, text=True, check=True, env=CLEAN_ENV)
        with mock.patch.object(store, "_git", wraps=store._git) as g:
            found = stage.active_requirements(Project.find(self.root))
        self.assertEqual({a.branch for a in found}, {*names, "feat/x"})
        self.assertLess(g.call_count, 10)
        batches = [c for c in g.call_args_list if c.args[1:3] == ("cat-file", "--batch")]
        self.assertEqual(len(batches), 1)
        for name in names:
            self.assertIn(f"{name}:{META}", batches[0].kwargs["stdin"].decode())

    def test_detached_head_and_unborn_branch(self) -> None:
        git(self.root, "checkout", "-q", "--detach")
        self.stage(4)
        os.remove(os.path.join(self.root, META))
        self.stage(1)
        root = make_project(os.path.join(self.tmp, "new"), commit=False)
        self.assertEqual(run_keel(root, "next")[0], 3)
        self.assertEqual(run_keel(root, "init", "--main", "main")[0], 0)
        code, out, err = run_keel(root, "next")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("还没开始需求", out)

    # --- 有没了结的卡 ---

    def test_row_05(self) -> None:
        self.chain()
        self.card(1, "review_pending")
        self.card(2, "已完成")
        self.assertIn("T-1", self.stage(5, "verify（清审）"))

    def test_row_06(self) -> None:
        self.chain()
        self.card(1, "进行中")
        for n in range(2, 9):
            self.card(n)
        out = self.stage(6, "readiness-report", "verify（开发就绪）")
        self.assertIn("要放行的卡：T-2、T-3、T-4、T-5、T-6，另有 2 个", out)
        self.assertIn("可开工 T-2、T-3、T-4、T-5、T-6，另有 2 张", out)
        self.assertIn("进行中 T-1", out)
        self.assertIn("还没有 readiness-report", out)
        self.write("docs/devdocs/readiness-report.md", "x")
        self.assertIn("已有 readiness-report", self.stage(6))

    def test_row_07(self) -> None:
        self.card(1, refs=[self.bug()])
        self.stage(7, "bugfix")

    def test_row_08(self) -> None:
        self.chain()
        self.card(1, "进行中")
        self.stage(8, "dev-workflow")

    def test_derived_card_needs_no_release(self) -> None:
        self.chain()
        self.card(1, "已完成")
        self.card(2, derived_from="T-1")
        self.stage(8)

    def test_row_09(self) -> None:
        self.chain()
        self.card(1, "已完成", refs=[self.bug()])
        self.assertIn("BUG-2026-12-23-login", self.stage(9, "bugfix"))
        self.card(1, "已取消", refs=["BUG-2026-12-23-login"])
        self.stage(11)

    # --- 需求与设计 ---

    def test_row_10(self) -> None:
        self.bug()
        self.bug("BUG-2026-12-23-fixed", "已修复")
        self.card(1, "已取消", refs=["BUG-2026-12-23-login"])
        out = self.stage(10, "requirements", "bugfix")
        self.assertIn("测试需求", out)
        self.assertIn("T-1（已取消）", out)
        self.assertIn("BUG-2026-12-23-login", out)
        self.assertNotIn("BUG-2026-12-23-fixed", out)

    def test_row_11(self) -> None:
        self.docs("requirements")
        self.stage(11, "requirements")                       # 没有目标
        self.rec("goal", "F-1", title="导出")
        self.assertIn("没有 REQ：F-1", self.stage(11))
        self.rec("req", "REQ-1", goal="F-1", type="功能", title="导出", steps=[{"key": "s1", "text": "系统确认有权限"}])
        out = self.stage(11)
        self.assertIn("没有 AC：REQ-1", out)
        self.assertIn("确认步骤没有失败 AC：REQ-1 s1", out)

    def test_row_11_without_requirements_doc(self) -> None:
        self.chain()
        self.assertIn("没有 01", self.stage(11))

    def test_empty_requirements_section_never_pushes_design(self) -> None:
        self.docs("requirements", filled=False)
        self.chain()
        self.rec("question", "Q-1", question="导出要不要包含已注销读者")
        self.rec("question", "Q-2", question="答过了", status="已确认")
        out = self.stage(11, "先问待确认的问题")
        self.assertIn("01 还是空的章节：原始需求、背景与目标、范围边界", out)
        self.assertIn("待确认的问题：Q-1 导出要不要包含已注销读者", out)
        self.assertNotIn("Q-2", out)
        for word in ("system-design", "用例设计", "任务卡"):
            self.assertNotIn(word, out)

    def test_broken_section_marker_is_not_empty(self) -> None:
        self.chain()
        self.docs("requirements")
        path = os.path.join(self.root, store.REQS_MD)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.write(store.REQS_MD, re.sub(r"<!-- keel:section .*?-->\n", "", text))
        self.stage(12)

    def test_row_12(self) -> None:
        self.chain()
        self.docs("requirements")
        self.stage(12, "谈定", "system-design（设计）")

    def test_row_13(self) -> None:
        self.chain()
        self.docs("requirements")
        self.docs("design", filled=False)
        self.assertIn("02 还是空的章节", self.stage(13, "谈定", "继续 system-design（设计）"))

    def test_row_14(self) -> None:
        self.chain("AC-1", "AC-2")
        self.docs()
        self.case("AC-1")
        out = self.stage(14, "谈定", "verify（用例设计）")
        self.assertIn("没有用例：AC-2", out)
        self.assertIn("没有任务卡：AC-1、AC-2", out)
        self.case("AC-1", "AC-2")
        self.stage(14, "谈定", "system-design（拆任务）")

    def test_brief_card_needs_no_docs(self) -> None:
        self.chain()
        self.card(1, "已完成", description="简短契约：导出")
        self.assertIn("没有用例：AC-1", self.stage(14, "简短契约"))

    def test_row_14_mixed_points_at_the_gap(self) -> None:
        self.chain("AC-1", "AC-2")
        self.docs()
        self.card(1, "已完成", description="简短契约：导出")
        self.card(2, "已完成", refs=["AC-2"])
        self.case("AC-2")
        self.assertNotIn("先看 02", self.stage(14, "看卡上的简短契约"))  # 缺用例的只有 AC-1
        self.rec("case", "TC-1", acs=[])
        self.stage(14, "先看 02 写到没有", "看卡上的简短契约")

    def test_light_entry_card_needs_nothing(self) -> None:
        self.chain()
        self.card(1, description="简短契约（轻量入口）：导出")
        self.stage(8)
        self.card(1, "已完成", description="简短契约（轻量入口）：导出")
        self.stage(16)

    # --- 收尾 ---

    def test_row_15_cancelled_card_settles_its_ac(self) -> None:
        self.chain()
        self.card(1, "已取消")
        self.stage(15, "放弃（要留的暂缓项带回主分支）还是重新拆任务")

    def test_row_16(self) -> None:
        self.chain()
        self.docs()
        self.case()
        self.card(1, "已完成")
        out = self.stage(16, "verify（运行与验收、文档对齐），通过后收尾")
        self.assertIn("没有填实现位置：TC-1", out)
        self.assertIn("还没有 verify-report", out)
        for plan in ("plan", "rewrite"):  # 重写流程只写 rewrite
            self.write(f"docs/devdocs/05-refactor-{plan}.md", "x")
            self.stage(16, "refactor（验证与报告）")
            os.remove(os.path.join(self.root, f"docs/devdocs/05-refactor-{plan}.md"))
        self.write("docs/devdocs/05-refactor-plan.md", "x")
        self.write("docs/devdocs/05-refactor-report.md", "x")
        self.write("docs/devdocs/verify-report.md", "x")
        self.stage(16, "看 verify-report", "都满足就收尾")

    # --- 命令 ---

    def test_unreadable_record(self) -> None:
        self.write("docs/devdocs/state/tasks/T-1.json", "{")
        code, _, err = run_keel(self.root, "next")
        self.assertEqual(code, 3)
        self.assertIn("T-1.json", err)

    def test_read_only(self) -> None:
        def snapshot() -> "dict[str, float]":
            return {os.path.join(d, f): os.stat(os.path.join(d, f)).st_mtime_ns for d, _, fs in os.walk(self.root)
                    if ".git" not in d.split(os.sep) for f in fs}  # git 会在后台自己维护 .git

        self.chain()
        before, status = snapshot(), try_git(self.root, "--no-optional-locks", "status", "--porcelain", "--ignored").stdout
        code, out, err = run_keel(self.root, "next")
        self.assertEqual(code, 0, err)
        self.assertIn("阶段：需求澄清（需求「测试需求」，分支 feat/x）", out)
        self.assertEqual(snapshot(), before)
        self.assertEqual(try_git(self.root, "--no-optional-locks", "status", "--porcelain", "--ignored").stdout, status)


if __name__ == "__main__":
    unittest.main()
