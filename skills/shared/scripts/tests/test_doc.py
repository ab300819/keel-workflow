import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from helpers import add_record, git, make_project, new_doc, new_requirements, run_keel, start_requirement
import keel
from keellib import doc, gates, store
from keellib.store import KeelError, Project

DD = "docs/devdocs/"
REQ, DESIGN, API = DD + "01-requirements.md", DD + "02-system-design.md", DD + "02-system-design-api.md"
BASE = DD + "00-baseline.md"


class DocTest(unittest.TestCase):
    def setUp(self) -> None:
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = make_project(t.name)
        start_requirement(self.root)
        self.p = Project.find(self.root)

    def read(self, rel: str) -> str:
        with open(os.path.join(self.root, rel), encoding="utf-8", newline="") as f:
            return f.read()

    def write(self, rel: str, text: str) -> None:
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def filled(self) -> str:
        """新建 01 并填好必填章节。"""
        return new_requirements(self.root)

    def keel(self, *args: str) -> "tuple[int, str, str]":
        """在本进程里执行，好用上 mock。"""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.object(keel, "_read_stdin", lambda: b""):
            code = keel.main(["--root", self.root, *args])
        return code, out.getvalue(), err.getvalue()

    def refused(self, code: int, has: str, *args: str) -> None:
        rc, _, err = self.keel(*args)
        self.assertEqual(rc, code, err)
        self.assertIn(has, err)

    def test_new_fills_header(self) -> None:
        code, out, err = self.keel("doc", "new", "requirements")
        self.assertEqual((code, out), (0, REQ + "\n"), err)
        text = self.read(REQ)
        self.assertTrue(text.startswith("---\nspec_version: req.v5\nrequirement: feat/x\n---\n# 需求：测试需求\n"), text)
        self.refused(1, "已存在", "doc", "new", "requirements")
        self.assertEqual(self.read(REQ), text)

    def test_new_requirements_registers_region(self) -> None:
        """生成区当场登记：接着写进区内的字会被拦下，重新生成时留底。"""
        self.assertEqual(self.keel("doc", "new", "requirements")[0], 0)
        self.assertIn(store.region_key(REQ), self.p.manifest())
        self.assertEqual(store.integrity_violations(self.p), [])
        bad = self.read(REQ).replace("## 4. 待确认", "写错地方的字\n\n## 4. 待确认")
        self.write(REQ, bad)
        code, _, err = run_keel(self.root, "add", "goal", stdin='{"title": "目标", "priority": "P0"}')
        self.assertEqual(code, 3)
        self.assertIn("生成内容被手改", err)
        code, out, err = self.keel("render")
        self.assertEqual(code, 0, err)
        self.assertNotIn("写错地方的字", self.read(REQ))
        saved = os.listdir(os.path.join(self.root, store.OVERWRITTEN_REL))
        self.assertEqual([self.read(f"{store.OVERWRITTEN_REL}/{n}") for n in saved], [bad])

    def test_skeletons(self) -> None:
        """必填章节空着只警告、填好就通过；生成区登记在案，重新生成不改文件。"""
        for kind, rel, required in (("design", "02-system-design.md", 4),
                                    ("test-cases", "03-test-cases.md", 2), ("verify-report", "verify-report.md", 3),
                                    ("readiness-report", "readiness-report.md", 5), ("test-report", "05-test-report.md", 3),
                                    ("refactor-audit", "05-refactor-audit.md", 4), ("refactor-plan", "05-refactor-plan.md", 3),
                                    ("refactor-rewrite", "05-refactor-rewrite.md", 3), ("refactor-report", "05-refactor-report.md", 4),
                                    ("progress-report", "00-progress-report.md", 2)):
            with self.subTest(kind=kind):
                doc.new(self.p, kind)
                blocks, warns = doc.check(self.p, DD + rel)
                self.assertEqual((blocks, len(warns)), ([], required), warns)
                if kind != "design":  # 02 全是手写，没有生成区
                    self.assertRegex(self.read(DD + rel), r"[^\n]\n\n<!-- keel:generated begin ")
                self.assertNotRegex(self.read(DD + rel), r"[^\n]\n<!-- keel:section ")
                os.remove(os.path.join(self.root, DD + rel))
                text = new_doc(self.root, kind)
                self.assertEqual(doc.check(self.p, DD + rel), ([], []))
                if kind != "design":
                    self.assertIn(store.region_key(DD + rel), self.p.manifest())
                self.assertEqual(self.keel("render")[0], 0)
                self.assertEqual(self.read(DD + rel), text)

    def test_new_refusals(self) -> None:
        self.refused(2, "可用：requirements / design / test-cases / verify-report / readiness-report / test-report / "
                     "refactor-audit / refactor-plan / refactor-rewrite / refactor-report / progress-report / baseline / retrofit-report / pattern / adr / backlog-detail",
                     "doc", "new", "../x")
        self.refused(2, "不要给 --id", "doc", "new", "design", "--id", "BL-2026-12-23-abc")
        git(self.root, "checkout", "-q", "main")
        self.refused(3, "没有进行中的需求", "doc", "new", "design")
        self.assertFalse(os.path.exists(os.path.join(self.root, DESIGN)))

    def test_new_record_detail_fills_record(self) -> None:
        code, out, err = run_keel(self.root, "backlog", "park", "--slug", "export-csv", "--note", "导出 CSV", "--by", "backlog")
        self.assertEqual(code, 0, err)
        bl = out.strip()
        self.refused(2, "要用 --id", "doc", "new", "backlog-detail")
        self.refused(1, "不存在", "doc", "new", "backlog-detail", "--id", "BL-2020-01-01-nope")
        self.refused(2, "--id", "doc", "new", "backlog-detail", "--id", add_record(self.root, "adr", "some-way"))
        rel = f"{DD}backlog/{bl}.md"
        with mock.patch.object(doc.records, "set_tool_field", side_effect=KeelError("写不了")):
            self.refused(1, "写不了", "doc", "new", "backlog-detail", "--id", bl)
        self.assertFalse(os.path.exists(os.path.join(self.root, rel)))
        code, out, err = self.keel("doc", "new", "backlog-detail", "--id", bl)
        self.assertEqual((code, out.strip()), (0, rel), err)
        self.assertTrue(self.read(rel).startswith(f"# {bl} 导出 CSV\n"))
        self.assertEqual(json.loads(run_keel(self.root, "get", bl)[1])["detail"], rel)
        self.assertEqual(store.integrity_violations(self.p), [])
        self.assertEqual(len(doc.check(self.p, rel)[1]), 2)

    def test_check_blocks_and_warns(self) -> None:
        doc.new(self.p, "requirements")
        blocks, warns = doc.check(self.p, REQ)
        self.assertEqual((blocks, len(warns)), ([], 3))  # 生成区与小标题不算正文
        good = self.filled_text()
        self.write(REQ, good)
        self.assertEqual(doc.check(self.p, REQ), ([], []))
        self.write(REQ, good.replace("\n", "\r\n"))
        self.assertEqual(doc.check(self.p, REQ), ([], []))
        mark = "<!-- keel:section 背景与目标 required -->\n"
        for bad in (good.replace(mark, ""), good.replace("## 1. 背景与目标", "## 1. 背景"),
                    good.replace(mark, mark.replace("required", "optional")), good + mark + "## 1. 背景与目标\n正文\n",
                    good.replace(mark + "## 1. 背景与目标\n", "```\n" + mark + "## 1. 背景与目标\n```\n")):
            self.write(REQ, bad)
            blocks, _ = doc.check(self.p, REQ)
            self.assertEqual(len(blocks), 1, blocks)
            self.assertIn("「背景与目标」", blocks[0])
        self.write(REQ, good + "见 AC-99，历史上的 `AC-98` 不算。\n")
        blocks, _ = doc.check(self.p, REQ)
        self.assertEqual(len(blocks), 1)
        self.assertIn("AC-99 不存在", blocks[0])
        self.assertEqual(self.keel("doc", "check")[0], 1)
        # 可选章节可以整节删掉
        self.write(REQ, good.replace("<!-- keel:section 风险与假设 optional -->\n## 8. 风险与假设\n", ""))
        self.assertEqual(doc.check(self.p, REQ), ([], []))

    def filled_text(self) -> str:
        os.remove(os.path.join(self.root, REQ))
        return self.filled()

    def test_section_ends_at_next_marker_only(self) -> None:
        """正文里的标题不论级别、在不在注释或代码里，都不切断章节。"""
        good = self.filled()
        for body in ("# 用户文档\n原文", "## 背景\n原文", "<!--\n## 旧标题\n-->\n原文", "~~~\n# 注释\n~~~\n原文",
                     "```\n<!-- keel:section 背景与目标 required -->\n## 1. 背景与目标\n```\n原文"):
            with self.subTest(body=body):
                self.write(REQ, good.replace("## 0. 原始需求\n正文\n", f"## 0. 原始需求\n{body}\n"))
                self.assertEqual(doc.check(self.p, REQ), ([], []))
                volume = doc.split(self.p, REQ, "原始需求", "stories")
                self.assertTrue(self.read(volume).endswith(f"## 0. 原始需求\n{body}\n\n"), self.read(volume))
                self.assertNotIn("原文\n", self.read(REQ))
                os.remove(os.path.join(self.root, volume))
        for body in ("## 只有标题", "<!-- 见 `x` -->"):
            self.write(REQ, good.replace("## 0. 原始需求\n正文\n", f"## 0. 原始需求\n{body}\n"))
            self.assertEqual(len(doc.check(self.p, REQ)[1]), 1, body)
        self.write(REQ, good.replace("## 0. 原始需求\n正文\n", "## 0. 原始需求\n`<!--` 开头\n\n`-->` 结尾\n"))
        self.assertEqual(doc.check(self.p, REQ), ([], []))

    def test_baseline_skeleton(self) -> None:
        """护栏一节只有固定的一句话，不算空；标题用项目目录名，在 worktree 里建也一样。"""
        wt = self.root + "-wt"
        git(self.root, "worktree", "add", "-q", "-b", "feat/y", wt, "main")
        self.addCleanup(git, self.root, "worktree", "remove", "--force", wt)
        for root in (self.root, wt):
            os.remove(os.path.join(root, BASE))
            code, out, err = run_keel(root, "doc", "new", "baseline")
            self.assertEqual((code, out), (0, BASE + "\n"), err)
            with open(os.path.join(root, BASE), encoding="utf-8") as f:
                text = f.read()
            self.assertTrue(text.startswith("---\nspec_version: baseline.v2\n---\n"
                                            f"# 项目基线：{os.path.basename(self.root)}\n"), text)
            self.assertIn("\n## 4. 仍在约束未来改动的护栏\n见 `keel list adr --guard`\n", text)
        blocks, warns = doc.check(self.p, BASE)
        self.assertEqual((blocks, len(warns)), ([], 5), warns)
        self.assertNotIn("护栏", "".join(warns))
        os.remove(os.path.join(self.root, BASE))
        new_doc(self.root, "baseline")
        self.assertEqual(doc.check(self.p, BASE), ([], []))
        adr = add_record(self.root, "adr", "some-way")
        self.write(BASE, self.read(BASE) + f"依据 {adr}，来自 REQ-1\n")
        self.assertEqual(len(doc.check(self.p, BASE)[0]), 1)

    def test_adr_body_optional(self) -> None:
        """只有记录也通过；要展开时按编号建正文，路径填进记录。"""
        adr = add_record(self.root, "adr", "some-way")
        self.assertIsNone(json.loads(run_keel(self.root, "get", adr)[1])["body"])
        self.assertEqual(doc.check(self.p, None), ([], []))
        rel = f"{DD}adr/{adr}.md"
        self.refused(2, "要用 --id", "doc", "new", "adr")
        code, out, err = self.keel("doc", "new", "adr", "--id", adr)
        self.assertEqual((code, out.strip()), (0, rel), err)
        self.assertTrue(self.read(rel).startswith(f"---\nid: {adr}\n---\n# some-way\n"), self.read(rel))
        self.assertEqual(json.loads(run_keel(self.root, "get", adr)[1])["body"], rel)
        blocks, warns = doc.check(self.p, rel)
        self.assertEqual((blocks, len(warns)), ([], 4), warns)
        for name in ("背景", "决策", "备选与放弃理由", "后果"):
            self.assertIn(f"「{name}」", "".join(warns))

    def test_pattern_skeleton(self) -> None:
        rel = DD + "patterns/retry-storm.md"
        self.refused(2, "--slug", "doc", "new", "pattern")
        for bad in ("../x", "Ab c", "ab"):
            self.refused(1, "短名格式不对", "doc", "new", "pattern", "--slug", bad)
        self.refused(2, "不要给 --slug", "doc", "new", "baseline", "--slug", "abc")
        code, out, err = self.keel("doc", "new", "pattern", "--slug", "retry-storm")
        self.assertEqual((code, out.strip()), (0, rel), err)
        blocks, warns = doc.check(self.p, rel)
        self.assertEqual((blocks, len(warns)), ([], 5), warns)
        self.assertIn("「来源」", warns[0])
        self.assertTrue(self.read(rel).startswith("# retry-storm\n"))
        self.write(rel, self.read(rel).replace("## 适用条件", "## 适用"))
        self.assertIn("「适用条件」", doc.check(self.p, rel)[0][0])
        self.write(DD + "patterns/notes.md", "自由格式的经验\n")
        self.assertEqual(doc.check(self.p, DD + "patterns/notes.md"), ([], []))

    def test_retrofit_report_skeleton(self) -> None:
        rel = doc.new(self.p, "retrofit-report")
        self.assertNotIn("requirement:", self.read(rel))
        blocks, warns = doc.check(self.p, rel)
        self.assertEqual((blocks, len(warns)), ([], 5), warns)

    def test_mentions_parses_only_files_with_the_id(self) -> None:
        adr = add_record(self.root, "adr", "some-way")
        self.write(DESIGN, f"正文\n\n依据 {adr}\n")
        with mock.patch.object(doc, "ref_lines", wraps=doc.ref_lines) as spy:
            self.assertEqual(doc.mentions(self.p, adr), [f"{DESIGN}:3"])
        self.assertEqual(spy.call_count, 1)

    def test_refs_skip_front_matter_and_generated(self) -> None:
        self.write(DESIGN, "---\nrequirement: feat/T-12\n---\n" + "正文\n")
        self.write(DD + "04-dev-tasks.md", "<!-- keel:generated begin tasks -->\nM-003\n<!-- keel:generated end tasks -->\n")
        with mock.patch.object(doc, "TEMPLATES", "/nonexistent"):
            self.assertEqual(doc.check(self.p, None), ([], []))

    def test_close_refuses_empty_section(self) -> None:
        doc.new(self.p, "requirements")
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "01")
        self.refused(1, "必填章节「原始需求」还是空的", "req", "close")
        os.remove(os.path.join(self.root, REQ))
        self.filled()
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "01")
        code, _, err = self.keel("req", "close")
        self.assertEqual(code, 0, err)

    def test_project_doc_with_requirement_id_blocked(self) -> None:
        code, _, err = run_keel(self.root, "add", "goal", stdin='{"title": "目标", "priority": "P0"}')
        self.assertEqual(code, 0, err)
        adr = add_record(self.root, "adr", "some-way")
        rel = DD + "patterns/retry.md"
        self.write(rel, f"来自 F-1，依据 {adr}\n")
        blocks, _ = doc.check(self.p, rel)
        self.assertEqual(len(blocks), 1)
        self.assertIn("F-1 是需求级编号", blocks[0])
        self.write(DESIGN, f"F-1、{adr}\n")
        with mock.patch.object(doc, "TEMPLATES", "/nonexistent"):
            self.assertEqual(doc.check(self.p, DESIGN), ([], []))

    def test_split_moves_section_and_indexes(self) -> None:
        for nl in ("\n", "\r\n"):
            with self.subTest(nl=nl):
                head = "---\nspec_version: design.v4\nrequirement: feat/x\n---\n"
                part = ("<!-- keel:section 接口 optional -->\n## 3. 接口契约\n\n### 3.1 登录\n\n```sh\n## 不是标题\n```\n"
                        "行尾空格  \n\n")
                before = ("# 系统设计：x\n\n<!-- keel:section 现状 required -->\n## 1. 现状\n正文\n\n"
                          "<!-- keel:section 方案 required -->\n## 2. 方案与关键取舍\n正文\n\n")
                after = ("<!-- keel:section 影响面 required -->\n## 5. 影响面与兼容性\n正文\n\n"
                         "<!-- keel:section 落点 required -->\n## 6. AC 落点\n正文\n")
                head, part, before, after = (s.replace("\n", nl) for s in (head, part, before, after))
                self.write(DESIGN, head + before + part + after)
                code, out, err = self.keel("doc", "split", DESIGN, "--section", "3. 接口契约", "--slug", "api")
                self.assertEqual((code, out.strip()), (0, API), err)
                self.assertEqual(self.read(API), head + part)
                marks = nl.join(part.split(nl)[:2]) + nl
                self.assertEqual(self.read(DESIGN), head + before + marks + nl
                                 + "正文见 [02-system-design-api.md](02-system-design-api.md)。" + nl * 2 + after)
                for rel in (DESIGN, API):
                    self.assertEqual(doc.check(self.p, rel), ([], []))
                os.remove(os.path.join(self.root, API))

    def test_split_refusals_change_nothing(self) -> None:
        text = self.filled()

        def split(code: int, has: str, section: str, slug: str) -> None:
            self.refused(code, has, "doc", "split", REQ, "--section", section, "--slug", slug)
            self.assertEqual(self.read(REQ), text)

        split(2, "没有 01-requirements.md 的分册", "背景与目标", "F-1")  # 生成的分页不能当手写分册
        split(2, "没有章节", "不存在", "nfr")
        split(1, "是空的", "风险与假设", "nfr")
        self.write(DD + "01-requirements-nfr.md", "已有\n")
        split(1, "已存在", "背景与目标", "nfr")
        self.assertEqual(self.read(DD + "01-requirements-nfr.md"), "已有\n")

    def test_split_refuses_placeholder_and_twice(self) -> None:
        """「算不算空」与 doc check 一致：骨架占位也是空的；已经拆走的不再拆。"""
        for kind, rel, section, slug in (("requirements", REQ, "背景与目标", "background"), ("design", DESIGN, "接口", "api")):
            doc.new(self.p, kind)
            text = self.read(rel)
            self.refused(1, "是空的", "doc", "split", rel, "--section", section, "--slug", slug)
            self.assertEqual(self.read(rel), text)
            os.remove(os.path.join(self.root, rel))
        self.filled()
        doc.split(self.p, REQ, "背景与目标", "background")
        text = self.read(REQ)
        self.refused(1, "已经拆到 01-requirements-background.md", "doc", "split", REQ, "--section", "背景与目标", "--slug", "nfr")
        self.assertEqual(self.read(REQ), text)

    def test_empty_volume_counts_as_empty_section(self) -> None:
        self.filled()
        volume = doc.split(self.p, REQ, "背景与目标", "background")
        good = self.read(volume)
        self.assertEqual(doc.check(self.p, None), ([], []))
        heading = "## 1. 背景与目标\n"
        for bad, why in ((good.replace("正文\n", ""), "只剩标题"),
                         (good.replace("正文\n", "<背景、要解决的问题、目标用户>\n"), "只剩标题"),
                         (good.replace(heading, "## 背景\n"), "没有这一节"), (None, "不存在")):
            with self.subTest(why=why):
                self.write(volume, bad) if bad is not None else os.remove(os.path.join(self.root, volume))
                blocks, warns = doc.check(self.p, REQ)
                self.assertEqual((blocks, len(warns)), ([], 1), warns)
                self.assertIn("必填章节「背景与目标」还是空的", warns[0])
                self.assertIn(why, warns[0])
                git(self.root, "add", "docs")
                git(self.root, "commit", "-qm", "01")
                self.refused(1, "必填章节「背景与目标」还是空的", "req", "close")
        # 旁边另写了话，也照样看分册
        self.write(REQ, self.read(REQ).replace("正文见 [", "一句摘要。\n\n正文见 ["))
        self.assertEqual(len(doc.check(self.p, REQ)[1]), 1)
        # 提交时看暂存的分册，不看工作区
        self.write(volume, good.replace("正文\n", ""))
        git(self.root, "add", "docs")
        self.write(volume, good)
        self.assertEqual(doc.check(self.p, REQ), ([], []))
        self.assertEqual([f.level for f in gates.check_k7(self.p, [REQ], True)], ["warn"])

    def test_split_leaves_generated_region(self) -> None:
        self.filled()
        doc.split(self.p, REQ, "背景与目标", "background")
        self.assertIn("keel:generated begin entries", self.read(REQ))
        self.assertNotIn("keel:generated", self.read(DD + "01-requirements-background.md"))

    def test_volume_name_from_layout(self) -> None:
        self.assertEqual(doc._volume(DD + "03-test-cases.md", "unit"), DD + "03-test-unit.md")

    def test_history_files_ignored(self) -> None:
        for rel in ("archive/01-requirements-archive.md", "archive/index.md", "audit/migration-v3.md",
                    "audit/migration-v3-backlog.md"):
            self.write(DD + rel, "AC-99、T-7\n")
        with mock.patch.object(doc, "TEMPLATES", "/nonexistent"):
            self.assertEqual(doc.check(self.p, None), ([], []))
        self.assertEqual(gates.check_k7(self.p, gates._changed(self.p), False), [])

    def test_k7_on_commit(self) -> None:
        self.filled()
        git(self.root, "add", "docs")
        self.assertEqual(self.keel("check", "--staged"), (0, "", ""))
        # 查的是暂存内容，不是工作区
        good = self.read(REQ)
        self.write(REQ, good + "AC-99\n")
        self.refused(1, "K7", "check")
        git(self.root, "add", "docs")
        self.write(REQ, good)
        self.refused(1, "AC-99 不存在", "check", "--staged")
        self.refused(1, "AC-99 不存在", "check", "--merge")
        # 引用的记录没跟着暂存
        self.assertEqual(run_keel(self.root, "add", "goal", stdin='{"title": "目标", "priority": "P0"}')[0], 0)
        self.write(REQ, self.read(REQ) + "F-1\n")  # 生成区已跟着更新
        git(self.root, "add", REQ)
        self.refused(1, "F-1 的记录没有暂存", "check", "--staged")
        git(self.root, "add", "docs")
        self.assertEqual(self.keel("check", "--staged"), (0, "", ""))

    def test_explicit_path_out_of_scope(self) -> None:
        self.write(DD + "archive/index.md", "AC-99\n")
        self.write(DD + "随手记.md", "AC-99\n")
        for rel in (DD + "archive/index.md", DD + "随手记.md", "README.md"):
            self.refused(2, "不在检查范围", "doc", "check", rel)

    def test_k7_crlf_index(self) -> None:
        """暂存区里可以是 CRLF；落单的反引号不能跨段配对，结论要和 doc check 一致。"""
        cases = (("落单 ` 一个\n\nAC-99\n\n又一个 ` 落单\n", 1), ("用 `a\n\n`AC-99` 是历史\n", 0),
                 ("```\nAC-99\n```\n正文 ` 落单\n", 0), ("~~~\nAC-99\n~~~\n", 0), ("~~~\n`\n~~~\nAC-99 `\n", 1))
        for text, code in cases:
            for nl in ("\n", "\r\n"):
                with self.subTest(text=text, nl=nl):
                    self.write(DD + "patterns/verify-blindspots.md", text.replace("\n", nl))
                    git(self.root, "-c", "core.autocrlf=false", "add", "docs")
                    self.assertEqual(self.keel("check", "--staged")[0], code)
                    self.assertEqual(self.keel("doc", "check", DD + "patterns/verify-blindspots.md")[0], code)

    def test_k7_record_existence_follows_index(self) -> None:
        self.assertEqual(run_keel(self.root, "add", "goal", stdin='{"title": "目标", "priority": "P0"}')[0], 0)
        self.write(DESIGN, "F-1\n")
        git(self.root, "add", "docs")
        self.write(DESIGN, "")  # 正文里还引用着就删不掉
        self.assertEqual(run_keel(self.root, "rm", "F-1")[0], 0)  # 删除没暂存：将提交的内容里两边都在
        self.write(DESIGN, "F-1\n")
        with mock.patch.object(doc, "TEMPLATES", "/nonexistent"):
            self.assertEqual(gates.check_k7(self.p, [DESIGN], True), [])
            self.assertIn("F-1 不存在", gates.check_k7(self.p, [DESIGN], False)[0].detail)
            git(self.root, "add", "docs")
            self.assertIn("F-1 不存在", gates.check_k7(self.p, [DESIGN], True)[0].detail)

    def test_k7_deleted_record_still_referenced(self) -> None:
        """只暂存了记录的删除，将提交的快照里没跟着改的文档还引用它：拦。引用一起暂存删掉就放行。"""
        for _ in range(2):
            self.assertEqual(run_keel(self.root, "add", "goal", stdin='{"title": "目标", "priority": "P0"}')[0], 0)
        self.write(API, "接口\n\n落在 F-1，还有 F-2\n")
        self.write(DD + "archive/index.md", "F-1\n")  # 历史档案不查
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "c")
        self.write(API, "接口\n\n还有 F-2\n")
        self.assertEqual(run_keel(self.root, "rm", "F-1")[0], 0)
        git(self.root, "add", DD + "state")
        code, _, err = self.keel("check", "--staged")
        self.assertEqual(code, 1, err)
        self.assertIn(f"K7 `{API}`:3：F-1 ", err)
        self.assertNotIn("F-2", err)
        self.assertNotIn("archive", err)
        git(self.root, "add", API)
        self.assertEqual(self.keel("check", "--staged"), (0, "", ""))

    def test_k7_empty_section_only_warns(self) -> None:
        doc.new(self.p, "requirements")
        git(self.root, "add", "docs")
        code, _, err = self.keel("check", "--staged")
        self.assertEqual(code, 0, err)
        self.assertIn("必填章节「原始需求」还是空的", err)

    def test_unmanaged_not_checked(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            root = make_project(t)
            with open(os.path.join(root, REQ), "w", encoding="utf-8") as f:
                f.write("AC-99\n")
            git(root, "add", "docs")
            self.assertEqual(run_keel(root, "check", "--staged"), (0, "", ""))
            self.assertEqual(run_keel(root, "check"), (0, "", ""))

    def test_symlinked_directory_refused(self) -> None:
        code, out, err = run_keel(self.root, "backlog", "park", "--slug", "export-csv", "--note", "x", "--by", "backlog")
        self.assertEqual(code, 0, err)
        with tempfile.TemporaryDirectory() as outside:
            os.symlink(outside, os.path.join(self.root, DD, "backlog"))
            self.refused(3, "符号链接", "doc", "new", "backlog-detail", "--id", out.strip())
            self.assertEqual(os.listdir(outside), [])


if __name__ == "__main__":
    unittest.main()
