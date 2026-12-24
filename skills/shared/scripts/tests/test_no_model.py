"""没有大模型，只靠工具也能管好台账的布局、格式和编号：一个需求从 init 走到合入主分支。

内容全是写死的，编号取自命令输出，记录和生成区只经垫片 .keel/bin/keel 写；真实 git、真实钩子、真实骨架。
"""
import json
import os
import subprocess
import tempfile
import unittest

from helpers import CLEAN_ENV, LOG, git, new_doc, run_keel, try_git
from keellib import gates, layout

DD = "docs/devdocs/"
REQS, DESIGN = DD + "01-requirements.md", DD + "02-system-design.md"
ENTRIES = [
    {"kind": "goal", "ref": "@g", "title": "读者能导出借阅记录", "priority": "P1"},
    {"kind": "req", "ref": "@fn", "goal": "@g", "type": "功能", "title": "导出为 CSV", "actor": "读者",
     "steps": [{"text": "读者要求导出"}, {"text": "系统生成 CSV"}]},
    {"kind": "ac", "ref": "@ok", "req": "@fn", "condition": "当读者导出时", "subject": "系统",
     "response": "下载一个 CSV", "verify": "接口测试"},
    {"kind": "req", "ref": "@nf", "goal": "@g", "type": "非功能", "title": "导出够快"},
    {"kind": "ac", "ref": "@fast", "req": "@nf", "condition": "当记录有 1000 条时", "subject": "系统",
     "response": "在 2 秒内开始下载", "verify": "用 1000 条记录计时"},
]


def cases(ok: str, fast: str) -> "list[dict[str, object]]":
    return [
        {"kind": "case", "level": "integration", "acs": [ok], "priority": "P0", "scenario": "导出接口：3 条借阅",
         "input": "3 条借阅记录", "expected": "4 行，第一行是表头"},
        {"kind": "case", "level": "integration", "acs": [fast], "priority": "P1", "scenario": "导出接口：1000 条借阅",
         "input": "1000 条借阅记录", "expected": "2 秒内开始下载"},
    ]


def cards(ok: str, fast: str) -> "list[dict[str, object]]":
    return [
        {"ref": "@api", "title": "导出接口", "refs": [ok], "description": "加 GET /loans/export", "files": ["export.py"]},
        {"title": "分批读取", "refs": [fast], "description": "export() 分批读", "files": ["batch.py"], "depends_on": ["@api"]},
        {"title": "导出进度条", "refs": [fast], "description": "导出时显示进度"},
    ]


def shim(root: str, *args: str, stdin: "str | None" = None) -> "tuple[int, str, str]":
    p = subprocess.run([os.path.join(root, ".keel", "bin", "keel"), *args], cwd=root, input=stdin,
                       capture_output=True, text=True, env=CLEAN_ENV)
    return p.returncode, p.stdout, p.stderr


class NoModelTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = os.path.join(os.path.realpath(self._t.name), "app")
        os.makedirs(self.root)
        git(self.root, "init", "-q", "-b", "main")
        self.write("README.md", "app\n")
        self.commit("init")
        self.assertEqual(run_keel(self.root, "init", "--main", "main")[0], 0)  # 垫片由它写好，之后都走垫片
        self.keel("git-hook", "install")
        self.commit("接入 keel")
        git(self.root, "checkout", "-q", "-b", "feat/export")
        self.keel("req", "start", "--title", "导出借阅记录")
        self.commit("开始需求")

    def write(self, rel: str, text: str) -> None:
        with open(os.path.join(self.root, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, rel: str) -> str:
        with open(os.path.join(self.root, rel), encoding="utf-8") as f:
            return f.read()

    def commit(self, msg: str) -> str:
        """经已装的提交钩子提交，返回完整提交号。"""
        git(self.root, "add", "-A")
        p = try_git(self.root, "commit", "-qm", msg)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return git(self.root, "rev-parse", "HEAD")

    def keel(self, *args: str, stdin: object = "", code: int = 0) -> str:
        text = stdin if isinstance(stdin, str) else json.dumps(stdin, ensure_ascii=False)
        rc, out, err = shim(self.root, *args, stdin=text)
        self.assertEqual(rc, code, out + err)
        return out + (err if code else "")

    def rows(self, kind: str) -> "list[dict[str, object]]":
        rows: list[dict[str, object]] = json.loads(self.keel("list", kind, "--json"))
        return rows

    def doc(self, kind: str, *opts: str) -> None:
        new_doc(self.root, kind, *opts, run=shim)

    def write_requirement(self) -> "list[str]":
        """返回两条 AC 的编号。"""
        self.doc("requirements")
        _, _, ok, _, fast = self.keel("add", stdin=ENTRIES).split()
        self.doc("design")
        return [ok, fast]

    def do_card(self, tid: str, name: str, case: "str | None" = None) -> str:
        """按 dev-workflow 的顺序做一张卡：开工、测试提交、用例位置、代码提交、注错记录、过完成门。返回测试文件。"""
        test = f"test_{name}.py"
        self.keel("task", "set", tid, "--status", "进行中")
        self.write(test, f"import {name}\nassert {name}.run() == 1\n")
        self.keel("task", "commit", tid, "app@" + self.commit("test: " + name), "--kind", "test", "--note", "测试")
        if case:
            self.keel("set", case, stdin={"impl": test})
        self.write(f"{name}.py", "def run():\n    return 1\n")
        self.keel("task", "commit", tid, "app@" + self.commit("feat: " + name), "--note", "实现")
        rec = f"{DD}audit/{tid}/"
        os.makedirs(os.path.join(self.root, rec))
        self.write(rec + "mutation.md", "返回值改成 2 时测试变红，已还原\n")
        self.keel("task", "set", tid, "--record", rec, "--status", "review_pending")
        self.keel("task", "set", tid, "--status", "已完成")
        return test

    def rejected(self, got: "tuple[int, str, str]", *want: str) -> None:
        self.assertEqual(got[0], 1, got)
        for text in want:
            self.assertIn(text, got[1] + got[2])

    def try_commit(self) -> "tuple[int, str, str]":
        git(self.root, "add", "-A")
        p = try_git(self.root, "commit", "-qm", "写错的")
        return p.returncode, p.stdout, p.stderr

    def assert_mistakes_rejected(self) -> None:
        """布局、格式、编号写错都会被拦。每行：先改哪个文件（原文、换成），再跑什么（None 是提交），报错里要有什么。"""
        goal_file = next(f for f in git(self.root, "ls-files", DD + "state").splitlines() if "/goals/" in f)
        goal, req, ac = ENTRIES[:3]
        heading = (REQS, "## 1. 背景与目标", "## 1. 背景")
        table: list[tuple[str, tuple[str, str, str] | None, list[str] | None, object, list[str]]] = [
            ("手改记录", (goal_file, "P1", "P0"), None, "", ["K1", goal_file]),
            ("手改生成区", (REQS, "在 2 秒内开始下载", "在 3 秒内开始下载"), None, "", ["K2", REQS]),
            ("放未登记的文件", (DD + "notes.md", "", "随手记"), None, "", ["K6", "notes.md"]),
            ("改章节标题，检查", heading, ["doc", "check"], "", ["拦截", "背景与目标"]),
            ("改章节标题，提交", heading, None, "", ["K7", "背景与目标"]),
            ("字段取值不合法", None, ["add"], [{**goal, "priority": "P9"}], ["`priority`"]),
            ("一组里有一条不合法", None, ["add"], [goal, req, {**ac, "verify": ""}], ["第 3 条", "`verify`"]),
            ("自己给编号", None, ["add"], [{**goal, "id": "F-9"}], ["`id`"]),
        ]
        head = git(self.root, "rev-parse", "HEAD")
        for what, edit, args, stdin, want in table:
            with self.subTest(what):
                if edit:
                    rel, old, new = edit
                    text = self.read(rel) if old else ""
                    self.assertIn(old, text)
                    self.write(rel, text.replace(old, new) if old else new)
                try:
                    self.rejected(self.try_commit() if args is None else shim(self.root, *args, stdin=json.dumps(stdin)), *want)
                    self.assertEqual(git(self.root, "rev-parse", "HEAD"), head)
                    if not edit:  # 一条也没写
                        self.assertEqual(git(self.root, "status", "--porcelain"), "")
                finally:  # 还原，一条没拦住不连累后面的
                    git(self.root, "reset", "-q", "--hard", head)
                    git(self.root, "clean", "-fdq", "docs")
                self.assertEqual(git(self.root, "status", "--porcelain"), "")

        first = self.keel("add", stdin=[goal]).strip()
        self.keel("rm", first)
        again = self.keel("add", stdin=[goal]).strip()
        self.keel("rm", again)
        self.assertNotEqual(first, again)  # 删掉的编号不再用
        self.commit("编号只增不减")

    def test_init_to_main(self) -> None:
        ok, fast = self.write_requirement()
        self.assertIn("没有用例：全部 2 条行为型 AC", self.keel("trace", code=1))
        self.doc("test-cases")
        case_ok, case_fast = self.keel("add", stdin=cases(ok, fast)).split()
        api, batch, progress = self.keel("task", "add", stdin=cards(ok, fast)).split()
        self.assertEqual(self.keel("trace"), "无缺口\n")
        self.doc("readiness-report")
        self.keel("doc", "check")
        self.commit("需求、设计、用例、任务")
        self.assert_mistakes_rejected()

        self.assertIn(api, self.keel("req", "close", code=1))  # 卡没了结，不能收尾
        self.do_card(api, "export", case_ok)
        self.do_card(batch, "batch", case_fast)
        bug = self.keel("add", "bug", stdin={"slug": "export-bom", "title": "Excel 打开导出文件是乱码", "severity": "P1",
                                             "found_by": "用户反馈"}).strip()
        fix = self.keel("task", "add", stdin={"title": "修复乱码", "description": "文件开头加 BOM", "refs": [bug]}).strip()
        test = self.do_card(fix, "bom")
        self.keel("set", bug, stdin={"root_cause": "没写 BOM", "regression": test, "status": "已修复"})
        for kind in ("test-report", "verify-report", "progress-report"):
            self.doc(kind)
        self.commit("验收")

        # 收尾，次序同 constraints.md 的 req/lifecycle
        git(self.root, "checkout", "-q", "main")
        self.write("README.md", "app，借阅系统\n")
        tip = self.commit("主分支又有了提交")
        p = try_git(self.root, "merge", "--no-edit", "feat/export")  # 没收尾就合
        self.rejected((p.returncode, p.stdout, p.stderr), "K8")
        git(self.root, "merge", "--abort")
        self.assertEqual((git(self.root, "status", "--porcelain"), git(self.root, "rev-parse", "HEAD")), ("", tip))
        git(self.root, "checkout", "-q", "feat/export")
        self.assertIn("主分支还没合入", self.keel("req", "close", code=1, stdin=LOG))
        git(self.root, "merge", "-q", "--no-edit", "main")
        self.doc("baseline")
        adr = self.keel("add", "adr", stdin={"slug": "export-stream", "title": "导出走流式响应", "why": "记录多时内存放不下",
                                             "constrains": "不得先在内存里拼完整文件", "status": "已采纳"}).strip()
        parked = self.keel("backlog", "park", "--slug", "export-progress", "--note", "导出时显示进度", "--by", "pipeline").strip()
        self.keel("task", "set", progress, "--status", "已取消", "--cancel-reason", "转暂缓：" + parked)
        self.doc("pattern", "--slug", "stream-large-export")
        self.keel("doc", "check")
        self.assertEqual(self.keel("trace"), "无缺口\n")
        self.commit("刷新长期文档")
        gone = {f"D  {f}" for f in gates.requirement_files(git(self.root, "ls-files", DD).splitlines())}
        log_rel = f"{DD}records/log/{git(self.root, 'rev-parse', 'HEAD')[:12]}.json"
        self.keel("req", "close", stdin=LOG)
        # 不用 self.commit：它的 git add -A 会补上工具漏暂存的
        self.assertEqual(set(git(self.root, "status", "--porcelain").splitlines()), {f"A  {log_rel}", *gone})
        git(self.root, "commit", "-qm", "收尾")
        git(self.root, "checkout", "-q", "main")
        git(self.root, "merge", "-q", "--no-edit", "feat/export")

        on_main = git(self.root, "ls-files").splitlines()
        rows = layout.load_layout()
        kept = {f: layout.lifetime_of(rows, f[len(DD):]) for f in on_main if f.startswith(DD)}
        self.assertEqual({f: life for f, life in kept.items() if life != "项目"}, {})
        self.assertLessEqual({"export.py", "batch.py", "bom.py", "test_export.py", "test_batch.py", test}, set(on_main))
        self.assertEqual(git(self.root, "status", "--porcelain"), "")
        self.assertFalse(os.path.exists(os.path.join(self.root, DD, "state")))
        self.assertEqual([self.rows(k)[0]["id"] for k in ("bug", "adr", "backlog")], [bug, adr, parked])
        for kind, title in (("bug", "Excel"), ("adr", "流式"), ("backlog", "进度"), ("log", "导出借阅记录")):
            self.assertIn(title, self.keel("list", kind))
        log, = self.rows("log")
        self.assertIn("读者能导出借阅记录", git(self.root, "show", f"{log['ledger_commit']}:{REQS}"))
        self.keel("doc", "check")

    def test_board_reads_records_and_writes_back(self) -> None:
        """混合评审：条目从记录取、用命令改；02 的章节直接编辑。"""
        ok, fast = self.write_requirement()
        self.commit("需求、设计")
        reqs_of, (goal,) = self.rows("req"), self.rows("goal")
        self.assertEqual([(a["id"], a["req"]) for a in self.rows("ac")], [(ok, reqs_of[0]["id"]), (fast, reqs_of[1]["id"])])
        self.assertEqual({r["goal"] for r in reqs_of}, {goal["id"]})
        self.keel("set", fast, stdin={"response": "在 1 秒内开始下载"})
        reqs = self.read(REQS)
        self.assertIn("在 1 秒内开始下载", reqs)
        self.assertNotIn("在 2 秒内开始下载", reqs)
        self.assertIn("正文", reqs)  # 手写章节还在
        head, mark, rest = self.read(DESIGN).partition("## 6. AC 落点\n")
        self.assertTrue(mark)
        self.write(DESIGN, head + mark + f"{ok}、{fast} 落在 ExportService。\n" + rest.replace("正文\n", "", 1))
        self.keel("doc", "check")
        self.commit("评审修订")


if __name__ == "__main__":
    unittest.main()
