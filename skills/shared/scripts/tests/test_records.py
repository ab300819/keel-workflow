import json
import os
import tempfile
import unittest
from datetime import date
from typing import Any

from helpers import add_card, add_record, git, make_project, run_keel, start_requirement
from keellib import schema

DESIGN_EXAMPLE = """
[ {"kind": "goal", "ref": "@g", "title": "用户能用邮箱注册登录", "why": "新用户目前只能找管理员开户", "priority": "P0"},
  {"kind": "req", "ref": "@r", "goal": "@g", "type": "功能", "title": "邮箱注册", "actor": "新用户",
   "steps": [{"ref": "@s", "text": "系统校验邮箱与密码，见规则「密码要求」"}],
   "rules": [{"name": "密码要求", "text": "至少 8 位，含字母和数字"}]},
  {"kind": "ac", "req": "@r", "at": "@s", "condition": "当邮箱已被注册时", "subject": "系统", "response": "拒绝注册，并提示「邮箱已存在」", "verify": "接口测试：用已注册邮箱再注册一次"} ]
"""
GOAL = {"kind": "goal", "title": "目标", "priority": "P0"}
NFR = {"kind": "req", "goal": "F-1", "type": "非功能", "title": "够快"}
AC = {"kind": "ac", "req": "REQ-1", "subject": "系统", "response": "拒绝登录", "verify": "接口测试"}
ADR = {"kind": "adr", "title": "会话放服务端", "why": "要能随时吊销", "status": "已采纳"}
TODAY = date.today().isoformat()


class RecordsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = make_project(self._t.name)
        start_requirement(self.root)

    def keel(self, *args: str, data: Any = None, rc: int = 0) -> str:
        """rc=0 返回 stdout，否则返回 stderr。"""
        stdin = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
        code, out, err = run_keel(self.root, *args, stdin=stdin)
        self.assertEqual(code, rc, out + err)
        return err if rc else out

    def add(self, *items: Any, rc: int = 0) -> str:
        return self.keel("add", data=list(items), rc=rc)

    def rec(self, rid: str) -> "dict[str, Any]":
        out: dict[str, Any] = json.loads(self.keel("get", rid))
        return out

    def seed(self) -> None:
        self.assertEqual(self.keel("add", data=DESIGN_EXAMPLE), "F-1\nREQ-1\nAC-1\n")

    def tree(self) -> "dict[str, bytes]":
        out = {}
        for d, _, names in os.walk(os.path.join(self.root, "docs")):
            for n in names:
                with open(os.path.join(d, n), "rb") as f:
                    out[os.path.join(d, n)] = f.read()
        return out

    def test_batch_names_in_text(self) -> None:
        """同组条目在文字里也能用 @名字 互相引用，先后不限。"""
        self.add({**GOAL, "ref": "@g"},
                 {**NFR, "ref": "@a", "goal": "@g", "type": "功能", "title": "导出", "actor": "店员",
                  "steps": [{"text": "系统按@ab 规则「口径」汇总，见@b的说明"}],
                  "rules": [{"name": "列", "text": "同 @ab 规则「口径」"},
                            {"name": "表", "columns": ["来源"], "rows": [["@ab"]]}]},
                 {**NFR, "ref": "@ab", "goal": "@g", "rules": [{"name": "口径", "text": "含税"}]},
                 {**NFR, "ref": "@b", "goal": "@g"},
                 {**AC, "ref": "@c", "req": "@a", "response": "按 @ab 规则「口径」汇总",
                  "verify": "发给 me@a 与 `@a`，@none、@a-x 和 https://x.cn/@a 不动"},
                 {"kind": "case", "level": "e2e", "acs": ["@c"], "scenario": "先做 @a，再做 @b", "input": "x", "expected": "y",
                  "priority": "P1"},
                 {"kind": "task", "title": "做", "description": "实现 @a", "refs": ["@c"], "files": ["node_modules/@a/x.js"]})
        req, ac, card = self.rec("REQ-1"), self.rec("AC-1"), self.rec("T-1")
        self.assertEqual(req["steps"][0]["text"], "系统按REQ-2 规则「口径」汇总，见REQ-3的说明")
        self.assertEqual((req["rules"][0]["text"], req["rules"][1]["rows"]), ("同 REQ-2 规则「口径」", [["REQ-2"]]))
        self.assertEqual(ac["response"], "按 REQ-2 规则「口径」汇总")
        self.assertEqual(ac["verify"], "发给 me@a 与 `@a`，@none、@a-x 和 https://x.cn/@a 不动")
        self.assertEqual(self.rec("TC-1")["scenario"], "先做 REQ-1，再做 REQ-3")
        self.assertEqual((card["description"], card["files"]), ("实现 REQ-1", ["node_modules/@a/x.js"]))
        self.assertIn("REQ-1", self.keel("rm", "REQ-2", rc=1))  # 引用关系成立

    def test_step_names_in_text_refused(self) -> None:
        """步骤没有编号可换，留在文字里就是悬空的名字。"""
        def batch(**ac: str) -> "list[dict[str, Any]]":
            return [{**GOAL, "ref": "@g"},
                    {**NFR, "ref": "@登录", "goal": "@g", "type": "功能", "actor": "店员",
                     "steps": [{"ref": "@s", "text": "提交"}, {"ref": "@登录校验", "text": "系统确认密码正确"}]},
                    {**AC, "req": "@登录", "at": "@s", **ac}]

        before = self.tree()
        for name in ("@s", "@登录校验"):  # 后一个以 REQ 的名字开头
            err = self.add(*batch(response=f"回到{name}重来"), rc=1)
            self.assertIn(f"第 3 条（ac） `response`：{name} 是步骤；步骤只能在 at 里引用；文字里写步骤内容", err)
        items = batch()
        items[1]["steps"][1]["text"] = "重复@s"
        self.assertIn("第 2 条（req） `steps[2].text`：@s 是步骤", self.add(*items, rc=1))
        self.assertEqual(self.tree(), before)
        self.add(*batch(response="原样显示 `@s`"))
        self.assertEqual(self.rec("AC-1")["response"], "原样显示 `@s`")

    def test_batch_names_in_text_are_validated(self) -> None:
        before = self.tree()
        err = self.add({**GOAL, "ref": "@g"}, {**NFR, "ref": "@a", "goal": "@g"},
                       {**NFR, "goal": "@g", "rules": [{"name": "列", "text": "同 @a 规则「口径」"}]}, rc=1)
        self.assertIn("REQ-1 没有规则「口径」", err)
        err = self.add({**GOAL, "ref": "@g"}, {**ADR, "slug": "some-way", "why": "为了 @g"}, rc=1)
        self.assertIn("F-1 是需求级编号", err)
        self.assertEqual(self.tree(), before)

    def test_batch_example_from_design(self) -> None:
        self.seed()
        ac = self.rec("AC-1")
        self.assertEqual((ac["req"], ac["at"], ac["schema"], ac["created_at"]), ("REQ-1", "s1", "keel.ac.v1", TODAY))
        self.assertEqual(self.rec("REQ-1")["steps"], [{"key": "s1", "text": "系统校验邮箱与密码，见规则「密码要求」"}])
        with open(os.path.join(self.root, "docs/devdocs/state/meta.json"), encoding="utf-8") as f:
            meta = json.load(f)
        self.assertEqual(meta["counters"], {"F": 1, "REQ": 1, "REQ-1/s": 1, "AC": 1})
        self.assertEqual(meta["branch"], "feat/x")  # 其余字段原样保留
        self.assertEqual(run_keel(self.root, "check")[0], 0)

    def test_forward_ref_and_single_kind(self) -> None:
        self.add({**NFR, "goal": "@g"}, {**GOAL, "ref": "@g"})
        self.assertEqual(self.rec("REQ-1")["goal"], "F-1")
        self.assertEqual(self.keel("add", "milestone", data={"goal": "能走通"}), "M-1\n")
        self.assertEqual(self.rec("M-1")["acceptance"], "待验证")
        self.assertIn("kind", self.keel("add", "milestone", data=GOAL, rc=2))

    def test_bad_input_names_item_and_writes_nothing(self) -> None:
        self.seed()
        before = self.tree()
        for bad in ("", "3", "[]", "{", "[3]"):
            self.keel("add", data=bad, rc=2)
        no_subject = {k: v for k, v in AC.items() if k != "subject"}
        for second, field in (({**GOAL, "colour": "x"}, "colour"), ({**GOAL, "ref": "@g"}, "ref"), (no_subject, "subject"),
                              ({**GOAL, "id": "F-9"}, "id"), ({**ADR, "slug": "A"}, "slug"), ({"title": "x"}, "kind"),
                              ({**GOAL, "priority": ["P0"]}, "priority"), ({**GOAL, "title": 3}, "title"),
                              ({**GOAL, "title": "字" * 81}, "title"), ({**GOAL, "title": "a\nb"}, "title"),
                              ({**GOAL, "milestone": "@none"}, "milestone"), ({**GOAL, "milestone": "F-1"}, "milestone")):
            err = self.add({**GOAL, "ref": "@g"}, second, rc=1)
            self.assertIn("第 2 条", err)
            self.assertIn(f"`{field}`", err)
        self.assertEqual(self.tree(), before)

    def test_seq_not_reused(self) -> None:
        self.add(GOAL, NFR, NFR)
        self.keel("rm", "REQ-2")
        self.assertEqual(self.add(NFR), "REQ-3\n")

    def test_lagging_counter_never_overwrites(self) -> None:
        self.add(GOAL, GOAL)
        meta = os.path.join(self.root, "docs/devdocs/state/meta.json")
        with open(meta, "w", encoding="utf-8") as f:
            f.write('{"schema": "keel.requirement.v1", "branch": "feat/x"}')
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "x")
        self.assertEqual(self.add(GOAL), "F-3\n")

    def test_rm_referenced_refused(self) -> None:
        self.seed()
        self.assertIn("AC-1", self.keel("rm", "REQ-1", rc=1))
        self.keel("rm", "AC-1")
        self.keel("rm", "REQ-1")
        self.assertIn("不存在", self.keel("get", "REQ-1", rc=1))
        self.add({**GOAL, "why": "接着 F-1 做"})
        self.assertIn("F-2", self.keel("rm", "F-1", rc=1))

    def test_rm_mentioned_in_docs_refused(self) -> None:
        """手写正文里的引用也算，连同记录里的一次列全；代码、注释、生成区、历史档案不算。"""
        self.seed()
        adr = add_record(self.root, "adr", "some-way")
        files = {
            "02-system-design.md": "---\nrequirement: feat/x\n---\n# 设计\n\n```\nREQ-1\n```\n<!--\nREQ-1\n-->\n见 REQ-1、`REQ-1`。\n",
            "02-system-design-api.md": f"接口\r\n\r\n落在 REQ-1，依据 {adr}\r\n",
            "03-test-cases.md": "<!-- keel:generated begin cases -->\nREQ-1\n<!-- keel:generated end cases -->\n\n先测 REQ-1\n",
            "archive/index.md": "REQ-1\n"}
        for name, text in files.items():
            path = os.path.join(self.root, "docs/devdocs", name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        self.keel("render")
        with open(os.path.join(self.root, "docs/devdocs/03-test-cases.md"), encoding="utf-8") as f:
            line = f.read().split("先测")[0].count("\n") + 1
        before = self.tree()
        self.assertIn("REQ-1 被 AC-1、docs/devdocs/02-system-design-api.md:3、docs/devdocs/02-system-design.md:12、"
                      f"docs/devdocs/03-test-cases.md:{line} 引用", self.keel("rm", "REQ-1", rc=1))
        self.assertIn("docs/devdocs/02-system-design-api.md:3", self.keel("rm", adr, rc=1))
        self.assertEqual(self.tree(), before)
        self.keel("rm", "AC-1")

    def test_rm_takes_own_document(self) -> None:
        """自己的正文、详情不算引用方，随记录一起删；别的文档引用时一个都不删。"""
        adr = add_record(self.root, "adr", "some-way")
        bl = self.keel("backlog", "park", "--slug", "export-csv", "--note", "导出", "--by", "backlog").strip()
        design = os.path.join(self.root, "docs/devdocs/02-system-design.md")
        for rid, kind in ((adr, "adr"), (bl, "backlog-detail")):
            with self.subTest(rid=rid):
                rel = self.keel("doc", "new", kind, "--id", rid).strip()
                path = os.path.join(self.root, rel)
                with open(path, "a", encoding="utf-8") as f:
                    f.write(f"自己提到 {rid}\n")
                before = self.tree()
                self.assertIn("先提交", self.keel("rm", rid, rc=1))  # 还没跟踪
                git(self.root, "add", "-A")
                self.assertIn("先提交", self.keel("rm", rid, rc=1))  # 只暂存
                git(self.root, "commit", "-qm", "doc")
                with open(path, "a", encoding="utf-8") as f:
                    f.write("又改了一句\n")
                self.assertIn(rel, self.keel("rm", rid, rc=1))       # 有未提交改动
                git(self.root, "checkout", "--", rel)
                self.assertEqual(self.tree(), before)
                for flag in ("assume-unchanged", "skip-worktree"):  # git 看不出有改动
                    git(self.root, "update-index", "--" + flag, rel)
                    with open(path, "a", encoding="utf-8") as f:
                        f.write("git 看不到的一句\n")
                    hidden = self.tree()
                    self.assertIn("让 git 不看改动", self.keel("rm", rid, rc=1))
                    self.assertEqual(self.tree(), hidden)
                    git(self.root, "update-index", "--no-" + flag, rel)
                    git(self.root, "checkout", "--", rel)
                with open(design, "w", encoding="utf-8") as f:
                    f.write(f"见 {rid}\n")
                before = self.tree()
                self.assertIn(f"{rid} 被 docs/devdocs/02-system-design.md:1 引用", self.keel("rm", rid, rc=1))
                self.assertEqual(self.tree(), before)
                os.remove(design)
                self.assertEqual(self.keel("rm", rid), f"连同它的文档一起删除：{rel}\n")
                self.assertFalse(os.path.exists(path))
                self.assertEqual(run_keel(self.root, "check")[0], 0)
        self.assertEqual(self.keel("rm", add_record(self.root, "adr", "plain-one")), "")

    @unittest.skipIf(os.geteuid() == 0, "root 不受目录权限限制")
    def test_rm_failure_leaves_both(self) -> None:
        """正文或记录有一个删不掉时，两个都还在，且是正常报错。"""
        adr = add_record(self.root, "adr", "some-way")
        rel = self.keel("doc", "new", "adr", "--id", adr).strip()
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "doc")
        before = self.tree()
        for d in (os.path.dirname(rel), "docs/devdocs/records/adr"):
            with self.subTest(d=d):
                full = os.path.join(self.root, d)
                os.chmod(full, 0o555)
                try:
                    err = self.keel("rm", adr, rc=3)
                finally:
                    os.chmod(full, 0o755)
                self.assertIn("删不掉", err)
                self.assertNotIn("内部错误", err)
                self.assertEqual(self.tree(), before)
                self.assertEqual(run_keel(self.root, "check")[0], 0)

    def test_fixed_bug_needs_cause_and_regression(self) -> None:
        bug = add_record(self.root, "bug", "login-500")
        err = self.keel("set", bug, data={"status": "已修复"}, rc=1)
        self.assertIn("`root_cause`：status=已修复 时必填", err)
        self.assertIn("`regression`：status=已修复 时必填", err)
        self.keel("set", bug, data={"status": "已修复", "root_cause": "空指针", "regression": "tests/a.py::test_x"})
        self.keel("set", add_record(self.root, "bug", "wont-fix"), data={"status": "不修复"})
        self.assertIn("root_cause：文字，可空，status=已修复 时必填", self.keel("schema", "bug"))

    def test_req_type_rules(self) -> None:
        self.add(GOAL)
        func = {**NFR, "type": "功能"}
        err = self.add(func, rc=1)
        self.assertIn("`actor`", err)
        self.assertIn("`steps`", err)
        for f, v in (("actor", "新用户"), ("steps", [{"text": "x"}]), ("trigger", "x"), ("preconditions", "x")):
            self.assertIn(f"`{f}`", self.add({**NFR, f: v}, rc=1))
        self.add({**func, "actor": "新用户", "steps": [{"text": "提交"}]})

    def test_steps_keys_stable(self) -> None:
        self.seed()
        s1 = self.rec("REQ-1")["steps"][0]
        self.keel("set", "REQ-1", data={"steps": [{"text": "打开页面"}, s1, {"text": "完成"}]})
        self.assertEqual([s["key"] for s in self.rec("REQ-1")["steps"]], ["s2", "s1", "s3"])
        self.assertEqual(self.rec("AC-1")["at"], "s1")
        self.keel("set", "REQ-1", data={"steps": [s1]})
        self.keel("set", "REQ-1", data={"steps": [s1, {"text": "又一步"}]})
        self.assertEqual([s["key"] for s in self.rec("REQ-1")["steps"]], ["s1", "s4"])
        self.assertIn("AC-1", self.keel("set", "REQ-1", data={"steps": [{"text": "只剩新步骤"}]}, rc=1))
        self.assertIn("s9", self.keel("set", "REQ-1", data={"steps": [s1, {"key": "s9", "text": "x"}]}, rc=1))
        self.assertIn("重复", self.keel("set", "REQ-1", data={"steps": [s1, s1]}, rc=1))

    def test_at_must_be_step_of_own_req(self) -> None:
        self.seed()
        self.assertIn("`at`", self.add({**AC, "at": "s7"}, rc=1))
        func = {**NFR, "type": "功能", "actor": "新用户", "steps": [{"ref": "@s", "text": "提交"}]}
        self.assertIn("`at`", self.add(func, {**AC, "at": "@s"}, rc=1))

    def test_rule_name_must_exist(self) -> None:
        self.seed()
        self.assertIn("锁定时长", self.add({**AC, "response": "按规则「锁定时长」拒绝"}, rc=1))
        self.add({**AC, "response": "按规则「密码要求」拒绝"}, {**NFR, "non_goal": "不改 REQ-1 规则「密码要求」"})
        self.assertIn("没有规则", self.add({**NFR, "non_goal": "见 REQ-1 规则「没有」"}, rc=1))
        self.assertIn("没有规则", self.add({**NFR, "non_goal": "见规则「密码要求」"}, rc=1))
        err = self.keel("set", "REQ-1", data={"rules": [{"name": "改名了", "text": "x"}],
                                              "steps": [{"key": "s1", "text": "校验"}]}, rc=1)
        self.assertIn("AC-2", err)
        self.assertIn("REQ-2", err)

    def test_rule_table(self) -> None:
        self.add(GOAL)
        table = {"name": "锁定时长", "columns": ["连续失败", "锁定"], "rows": [["5 次", "10 分钟"]]}
        self.add({**NFR, "rules": [table]})
        for bad in ({**table, "rows": [["5 次"]]}, {"name": "空"}, "x", {**table, "text": "两种都写"}):
            self.assertIn("`rules[1]", self.add({**NFR, "rules": [bad]}, rc=1))
        self.assertIn("重复", self.add({**NFR, "rules": [table, table]}, rc=1))

    def test_text_ref_must_exist(self) -> None:
        self.assertIn("REQ-9", self.add({**GOAL, "why": "见 REQ-9 与 UTF-8"}, rc=1))
        self.add({**GOAL, "why": "见 `REQ-9` 与 UTF-8、SHA-256"})

    def test_url_in_text_is_not_a_ref(self) -> None:
        bl = {"slug": "from-tracker", "created_by_skill": "backlog"}
        self.add({"kind": "backlog", **bl, "note": "见 https://x.test/browse/REQ-123"})
        self.assertIn("REQ-123", self.add({"kind": "backlog", **bl, "note": "见 REQ-123"}, rc=1))

    def test_ac_sentence(self) -> None:
        for condition, subject, response, want in (
                (None, "支付接口", "对同样输入返回与重构前一致的结果", "支付接口应对同样输入返回与重构前一致的结果"),
                ("当邮箱已被注册时", "系统", "拒绝注册", "当邮箱已被注册时，系统应拒绝注册"),
                ("在 500 并发登录期间", "登录接口", "在 P95 300 毫秒内返回", "在 500 并发登录期间，登录接口应在 P95 300 毫秒内返回"),
                ("如果短信服务超过 3 秒无响应", "注册接口", "返回可重试的提示", "如果短信服务超过 3 秒无响应，注册接口应返回可重试的提示"),
                ("若具备短信通道", "系统", "提供验证码登录", "若具备短信通道，系统应提供验证码登录"),
                ("在账户锁定期间，当用户提交正确密码时", "系统", "拒绝登录并提示剩余锁定时间",
                 "在账户锁定期间，当用户提交正确密码时，系统应拒绝登录并提示剩余锁定时间")):
            self.assertEqual(schema.ac_sentence({"condition": condition, "subject": subject, "response": response}), want)

    def test_ac_rules(self) -> None:
        self.add(GOAL, NFR)
        for patch, field in (({"condition": "邮箱已注册"}, "condition"), ({"response": "应拒绝"}, "response"),
                             ({"response": ""}, "response"), ({"verify": None}, "verify"), ({"tier": "人工"}, "manual_reason")):
            self.assertIn(f"`{field}`", self.add({**AC, **patch}, rc=1))
        self.add({**AC, "condition": "", "tier": "人工", "manual_reason": "只能目测"})
        self.assertIsNone(self.rec("AC-1")["condition"])
        self.assertIn("系统应拒绝登录", self.keel("list", "ac"))

    def test_guard_list_excludes_superseded(self) -> None:
        new, old, plain = (f"ADR-{TODAY}-{s}" for s in ("new", "old", "plain"))
        self.assertEqual(self.add({**ADR, "slug": "new", "constrains": "不放 cookie"}, {**ADR, "slug": "plain"},
                                  {**ADR, "slug": "old", "constrains": "旧约束", "status": "已取代", "superseded_by": new}),
                         f"{new}\n{plain}\n{old}\n")
        out = self.keel("list", "adr", "--guard")
        self.assertIn("不放 cookie", out)
        self.assertNotIn(old, out)
        self.assertNotIn(plain, out)
        self.keel("list", "goal", "--guard", rc=2)
        self.assertIn("`superseded_by`", self.add({**ADR, "slug": "bad", "status": "已取代"}, rc=1))

    def test_project_record_cannot_ref_requirement_level(self) -> None:
        self.add(GOAL)
        for patch in ({"why": "因为 F-1"}, {"superseded_by": "F-1"}):
            self.assertIn("需求级", self.add({**ADR, "slug": "abc", **patch}, rc=1))
        park = {"kind": "backlog", "slug": "export-csv", "created_by_skill": "backlog", "note": "导出"}
        self.assertIn("需求级", self.add({**park, "related_ids": ["F-1"]}, rc=1))
        self.assertEqual(self.add(park, park), f"BL-{TODAY}-export-csv\nBL-{TODAY}-export-csv-2\n")

    def test_set(self) -> None:
        self.seed()
        self.keel("set", "F-1", data={"why": None, "priority": "P1"})
        self.assertEqual((self.rec("F-1")["why"], self.rec("F-1")["priority"]), (None, "P1"))
        for patch, field in (({"id": "F-2"}, "id"), ({"x": 1}, "x"), ({"title": ""}, "title")):
            self.assertIn(f"`{field}`", self.keel("set", "F-1", data=patch, rc=1))
        self.keel("set", "F-1", data={}, rc=2)
        self.keel("set", "F-9", data={"title": "x"}, rc=1)
        self.assertIn("编号格式", self.keel("set", "../x", data={"title": "x"}, rc=2))

    def test_list_filters_and_json(self) -> None:
        self.add(GOAL, {**GOAL, "priority": "P1"}, NFR, AC,
                 {"kind": "question", "refs": ["REQ-1"], "question": "排队吗？", "impact": "主流程", "owner": "产品"})
        self.assertEqual([r["id"] for r in json.loads(self.keel("list", "goal", "--priority", "P1", "--json"))], ["F-2"])
        self.assertIn("Q-1", self.keel("list", "question", "--refs", "REQ-1"))
        self.assertIn("已挂 0 天", self.keel("list", "question"))
        self.assertIn("P1", self.keel("list", "goal", "--priority", "P7", rc=2))
        self.keel("list", "goal", "--subject", "x", rc=2)
        self.assertIn("`answer`", self.keel("set", "Q-1", data={"status": "已确认"}, rc=1))

    def test_write_failure_rolls_back_batch(self) -> None:
        self.add(GOAL)
        blocked = os.path.join(self.root, "docs/devdocs/state/milestones")
        os.mkdir(blocked)
        os.chmod(blocked, 0o500)
        self.addCleanup(os.chmod, blocked, 0o700)
        if os.access(blocked, os.W_OK):
            self.skipTest("以 root 运行，目录权限不生效")
        err = self.add({**GOAL, "milestone": "@m"}, {"kind": "milestone", "ref": "@m", "goal": "能走通"}, rc=3)
        self.assertIn("未写入任何记录", err)
        self.assertIn("Permission denied", err)
        self.assertEqual([os.path.basename(p) for p in self.tree() if "/goals/" in p or "/milestones/" in p], ["F-1.json"])
        with open(os.path.join(self.root, ".keel/manifest.json"), encoding="utf-8") as f:
            self.assertNotIn("F-2.json", f.read())
        self.assertEqual(self.add(GOAL), "F-3\n")

    def test_rolled_back_reuse_keeps_tool_delete(self) -> None:
        """同一天删了再用同名新建，写入失败撤回后，原来那次删除仍算工具删的。"""
        adr = {**ADR, "slug": "abc"}
        self.add(adr)
        git(self.root, "add", "docs")
        git(self.root, "commit", "-qm", "adr")
        self.keel("rm", f"ADR-{TODAY}-abc")
        blocked = os.path.join(self.root, "docs/devdocs/records/bugs")
        os.mkdir(blocked, 0o500)
        self.addCleanup(os.chmod, blocked, 0o700)
        if os.access(blocked, os.W_OK):
            self.skipTest("以 root 运行，目录权限不生效")
        self.add(adr, {"kind": "bug", "slug": "boom", "title": "崩溃", "severity": "P1", "found_by": "手动测试", "status": "待修复"}, rc=3)
        self.assertEqual(run_keel(self.root, "check")[0], 0)

    def test_exploration_mode_is_writable_bool(self) -> None:
        self.assertFalse(schema.tool_owned("task", "exploration_mode"))
        task = {**schema.blank("task"), "id": "T-1"}
        self.assertIs(task["exploration_mode"], False)
        for value, bad in ((True, False), (False, False), ("true", True)):
            errs = schema.validate("task", {**task, "exploration_mode": value}, lambda r: None)
            self.assertEqual(any("exploration_mode" in e for e in errs), bad, value)
        add_card(self.root)
        self.keel("task", "set", "T-1", "--exploration-mode", "true")
        self.assertIn("T-1", self.keel("list", "task", "--exploration-mode", "true"))

    def test_surrounding_whitespace_refused(self) -> None:
        self.add(GOAL, NFR)
        for patch, field in (({"response": " 应拒绝"}, "response"), ({"subject": "系统\u3000"}, "subject")):
            self.assertIn(f"`{field}`：首尾有空白", self.add({**AC, **patch}, rc=1))

    def test_changing_ac_req_needs_at(self) -> None:
        self.seed()
        self.add({**NFR, "type": "功能", "actor": "新用户", "steps": [{"text": "登录"}]})
        self.assertIn("`at`", self.keel("set", "AC-1", data={"req": "REQ-2"}, rc=1))
        self.assertEqual(self.rec("AC-1")["req"], "REQ-1")
        self.keel("set", "AC-1", data={"req": "REQ-1"})
        self.keel("set", "AC-1", data={"req": "REQ-2", "at": "s1"})
        self.keel("set", "AC-1", data={"req": "REQ-1", "at": None})
        self.keel("set", "AC-1", data={"req": "REQ-2"})

    def test_target_id_accepts_branch_name(self) -> None:
        self.add(GOAL, {**ADR, "slug": "abc"})
        adr = f"ADR-{TODAY}-abc"
        bl = {"kind": "backlog", "slug": "later", "created_by_skill": "backlog", "note": "导出", "status": "reactivated",
              "target_flow": "feature"}
        self.add({**bl, "target_id": "fix/T-12"}, {**bl, "target_id": "fix/F-1"}, {**bl, "target_id": adr})
        self.keel("rm", "F-1")
        self.assertIn("BL-", self.keel("rm", adr, rc=1))
        self.assertIn("需求级", self.add({**bl, "target_id": "T-12"}, rc=1))

    def test_slug_must_be_string(self) -> None:
        for slug in (12345, None, ["abc"]):
            self.assertIn("第 1 条 `slug`：应为字符串", self.add({**ADR, "slug": slug}, rc=1))

    def test_symlinked_records_dir_refused(self) -> None:
        with tempfile.TemporaryDirectory() as out:
            records = os.path.join(self.root, "docs/devdocs/records")
            os.rename(records, os.path.join(out, "r"))
            os.symlink(os.path.join(out, "r"), records)
            self.assertIn("符号链接", self.add({**ADR, "slug": "abc"}, rc=3))
            self.assertEqual(os.listdir(os.path.join(out, "r")), ["meta.json"])


if __name__ == "__main__":
    unittest.main()
