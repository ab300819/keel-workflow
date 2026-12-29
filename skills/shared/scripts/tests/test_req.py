import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from unittest import mock

from helpers import (
    CHAIN,
    CLEAN_ENV,
    KEEL,
    LOG,
    add_card,
    add_record,
    git,
    make_project,
    new_doc,
    new_requirements,
    run_keel,
    start_requirement,
    try_git,
)
import keel  # noqa: E402  须在 helpers 把 scripts 加进 sys.path 之后
from keellib import gates, records, req, store
from keellib.common import dump
from keellib.req import restore_hint
from keellib.store import Project

GOAL = '{"title": "目标", "priority": "P0"}'
BUG = json.dumps({"slug": "login-500", "title": "登录报 500", "severity": "P1", "found_by": "用户反馈"})
CARD = '{"title": "x", "description": "做 x", "refs": ["AC-1"]}'
START = ("req", "start", "--title", "邮箱注册登录")
CLOSE = ("req", "close")
DD = "docs/devdocs"
META = "docs/devdocs/state/meta.json"


class ReqTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = os.path.realpath(self._t.name)
        self.root = make_project(os.path.join(self.tmp, "main"))
        self.assertEqual(run_keel(self.root, "init", "--main", "main")[0], 0)
        self.commit(self.root)

    def commit(self, root: str) -> None:
        git(root, "add", "docs")
        git(root, "commit", "-qm", "c")

    def worktree(self, name: str, start: str = "main") -> str:
        path = os.path.join(self.tmp, name)
        git(self.root, "worktree", "add", "-q", "-b", "feat/" + name, path, start)
        return path

    def ok(self, root: str, *args: str, stdin: "str | None" = None) -> str:
        code, out, err = run_keel(root, *args, stdin=stdin)
        self.assertEqual(code, 0, err)
        return out.strip()

    def refused(self, root: str, *args: str, code: int, has: str, stdin: "str | None" = None) -> None:
        rc, _, err = run_keel(root, *args, stdin=stdin)
        self.assertEqual(rc, code, err)
        self.assertIn(has, err)

    def meta(self, root: str) -> dict:
        with open(os.path.join(root, META), encoding="utf-8") as f:
            return json.load(f)

    def test_start_writes_meta_shim_and_hooks(self) -> None:
        wt = self.worktree("a")
        with open(os.path.join(wt, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write("---\nworkspace:\n  mode: shell\n  code_roots: [app, web]\n---\n")
        out = self.ok(wt, *START, "--code", "app=feat/signup", "--code", "web=feat/web")
        self.assertIn("先提交 docs/devdocs/state/meta.json 再开子 worktree", out)
        meta = self.meta(wt)
        self.assertRegex(meta.pop("started_at"), r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(meta, {"schema": "keel.requirement.v1", "title": "邮箱注册登录", "branch": "feat/a",
                                "code": {"app": "feat/signup", "web": "feat/web"}, "counters": {}})
        self.assertTrue(os.access(os.path.join(wt, ".keel/bin/keel"), os.X_OK))
        self.assertTrue(os.access(os.path.join(self.root, ".git/hooks/pre-commit"), os.X_OK))
        self.assertFalse(os.path.exists(os.path.join(wt, "docs/devdocs/01-requirements.md")))
        self.commit(wt)  # 装上的钩子放行工具自己写的内容

    def test_start_refusals(self) -> None:
        def refused(root: str, has: str) -> None:
            before = os.path.exists(os.path.join(root, META))
            self.refused(root, *START, code=1, has=has)
            self.assertEqual(os.path.exists(os.path.join(root, META)), before)

        refused(self.root, "当前在主分支 main 上")
        a = self.worktree("a")
        git(a, "checkout", "-q", "--detach")
        refused(a, "没有检出分支")
        git(a, "checkout", "-q", "feat/a")
        self.ok(a, *START)
        refused(a, "已经有进行中的需求")
        self.commit(a)
        refused(a, "已经有进行中的需求")  # 已提交后重跑，原因不变
        beyond = "主分支上没有的提交"
        refused(self.worktree("from-a", "feat/a"), beyond)
        plain = self.worktree("plain")
        git(plain, "commit", "-q", "--allow-empty", "-m", "c")
        refused(self.worktree("from-plain", "feat/plain"), beyond)

    def test_start_from_newer_remote_main(self) -> None:
        """本地 main 落后于 origin/main 时，从 origin/main 开的分支也算从主分支开出。"""
        git(self.root, "commit", "-q", "--allow-empty", "-m", "newer")
        git(self.root, "update-ref", "refs/remotes/origin/main", "main")
        git(self.root, "reset", "-q", "--hard", "HEAD~1")
        self.ok(self.worktree("a", "refs/remotes/origin/main"), *START)

    def test_tag_named_like_branch(self) -> None:
        """tag 与分支同名时 git 优先把短名解析成 tag，--short 也会改输出 heads/<名>：都不能影响判断。"""
        git(self.root, "tag", "main")
        self.refused(self.root, *START, code=1, has="当前在主分支 main 上")
        git(self.root, "commit", "-q", "--allow-empty", "-m", "newer")  # tag main 从此落后于分支 main
        a = self.worktree("a", "refs/heads/main")
        self.ok(a, *START)
        git(self.root, "tag", "feat/a")
        self.assertEqual(self.ok(a, "add", "goal", stdin=GOAL), "F-1")
        self.assertEqual(store.ledger_worktree(Project(a)), a)
        b = self.worktree("b", "refs/heads/main")
        git(b, "commit", "-q", "--allow-empty", "-m", "c")
        git(self.root, "tag", "-f", "main", "refs/heads/feat/b")  # tag 指向多出的提交，也不能当成主分支
        self.refused(b, *START, code=1, has="有 1 个主分支上没有的提交")

    def test_start_bad_input(self) -> None:
        wt = self.worktree("a")
        self.refused(wt, "req", "start", "--title", " ", code=1, has="title")
        for bad in ("app", "app=", "=feat/x", "app=a..b"):
            self.refused(wt, *START, "--code", bad, code=2, has="--code")
        self.refused(wt, *START, "--code", "app=x", "--code", "app=y", code=2, has="重复")
        self.assertFalse(os.path.exists(os.path.join(wt, META)))

    def test_code_names_checked_against_declaration(self) -> None:
        wt = self.worktree("a")
        args = (*START, "--code", "app=feat/a", "--code", "wbe=feat/a")
        self.refused(wt, *args, code=2, has="先在 AGENTS.md 声明")
        self.assertFalse(os.path.exists(os.path.join(wt, META)))
        for body, has in (("mode: linked\n  code_roots:\n    - name: app\n      path: ../app\n    - name: web\n      path: ../web",
                           "wbe；可用：app、web"),
                          ("mode: inline", "app、wbe；可用：无")):
            with open(os.path.join(wt, "AGENTS.md"), "w", encoding="utf-8") as f:
                f.write(f"---\nworkspace:\n  {body}\n---\n")
            self.refused(wt, *args, code=2, has=has)
            self.assertFalse(os.path.exists(os.path.join(wt, META)))
        with open(os.path.join(wt, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write("---\nworkspace:\n  mode: shell\n  code_roots: [app, web]\n---\n")
        self.ok(wt, *START, "--code", "app=feat/a")

    def test_branch_and_path_with_odd_chars(self) -> None:
        name = "feat/注册-a.b"
        wt = os.path.join(self.tmp, "带 空格 的目录")
        git(self.root, "worktree", "add", "-q", "-b", name, wt)
        self.ok(wt, *START)
        self.commit(wt)
        add_card(wt)
        with open(os.path.join(wt, "cfg.yml"), "w", encoding="utf-8") as f:
            f.write("a: 1\n")
        git(wt, "add", "cfg.yml")
        self.commit(wt)
        self.ok(wt, "task", "commit", "T-1", "app@" + git(wt, "rev-parse", "HEAD"), "--note", "n")
        self.ok(wt, "task", "set", "T-1", "--test-exempt-reason", "纯配置", "--status", "已完成")
        self.commit(wt)
        card = os.path.join(wt, "docs/devdocs/state/tasks/T-1.json")
        with open(card, "a", encoding="utf-8") as f:
            f.write(" ")
        git(wt, "add", "docs")
        p = try_git(wt, "commit", "-qm", "手改")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("K1", p.stderr)  # 钩子确实跑了，不是因路径找不到垫片而放行

    def test_hook_conflict_leaves_no_requirement(self) -> None:
        """钩子装不上时整次不写入，处理完可以原样重跑。"""
        wt = self.worktree("a")
        hooks = os.path.join(self.root, ".git/hooks")
        os.makedirs(hooks, exist_ok=True)
        for name in ("pre-commit", "pre-commit.keel-chained"):
            with open(os.path.join(hooks, name), "w") as f:
                f.write("#!/bin/sh\n")
        self.refused(wt, *START, code=3, has="人工合并")
        self.assertFalse(os.path.exists(os.path.join(wt, META)))
        os.remove(os.path.join(hooks, "pre-commit.keel-chained"))
        self.ok(wt, *START)

    def test_child_worktree_write_refused_with_path(self) -> None:
        a = self.worktree("a")
        self.ok(a, *START)
        add_card(a)
        self.ok(a, "add", "goal", stdin=GOAL)
        self.commit(a)
        child = self.worktree("a-child", "feat/a")
        for args, stdin in ((("add", "goal"), GOAL), (("set", "F-1"), '{"title": "改"}'), (("rm", "F-1"), None),
                            (("task", "add"), CARD), (("task", "set", "T-1", "--status", "进行中"), None),
                            (("task", "commit", "T-1", "app@abcdef1", "--note", "n"), None),
                            (("add",), f'[{{"kind": "bug", {BUG[1:]}, {{"kind": "goal", {GOAL[1:]}]')):
            with self.subTest(args=args):
                self.refused(child, *args, code=3, has=a, stdin=stdin)
        self.ok(child, "add", "bug", stdin=BUG)
        self.ok(child, "backlog", "park", "--slug", "later", "--note", "n", "--by", "dev-tasks")
        self.assertIn("T-1", self.ok(child, "task", "get", "T-1"))
        out = subprocess.run(["git", "-C", child, "status", "--porcelain", "--", store.STATE_REL], capture_output=True,
                             text=True, env=CLEAN_ENV, check=True).stdout
        self.assertEqual(out, "")  # 需求级记录一个没动

    def test_requirement_branch_not_checked_out(self) -> None:
        start_requirement(self.root)
        git(self.root, "checkout", "-q", "-b", "other")
        self.refused(self.root, "task", "add", code=3, has="feat/x 没有在任何工作树检出", stdin=CARD)

    def test_main_branch_write_refused(self) -> None:
        self.refused(self.root, "add", "goal", code=3, has="keel req start", stdin=GOAL)
        self.refused(self.root, "task", "add", code=3, has="keel req start", stdin=CARD)
        self.assertFalse(os.path.exists(os.path.join(self.root, "docs/devdocs/state")))
        self.ok(self.root, "add", "bug", stdin=BUG)
        self.ok(self.root, "backlog", "park", "--slug", "later", "--note", "n", "--by", "dev-tasks")

    def test_two_requirements_independent(self) -> None:
        for name in ("a", "b"):
            wt = self.worktree(name)
            self.ok(wt, *START)
            self.assertEqual(self.ok(wt, "add", "goal", stdin=GOAL), "F-1")

    def test_views_only_rendered_on_requirement_branch(self) -> None:
        a = self.worktree("a")
        self.ok(a, *START)
        md = "docs/devdocs/04-dev-tasks.md"
        add_card(a)
        self.commit(a)
        child = self.worktree("a-child", "feat/a")
        with open(os.path.join(child, md), encoding="utf-8") as f:
            good = f.read()
        self.assertIn("T-1", good)
        with open(os.path.join(child, md), "w", encoding="utf-8") as f:
            f.write(good.replace("T-1", "T-9"))
        self.refused(child, "render", code=3, has="git checkout HEAD -- " + md)
        git(child, "checkout", "HEAD", "--", md)
        self.ok(child, "render")
        with open(os.path.join(child, md), "w", encoding="utf-8") as f:
            f.write(good.replace("T-1", "T-9"))
        git(child, "commit", "-qam", "c", "--no-verify")  # 已提交的旧生成区（如旧版工具生成的）：写项目级记录不顺带重写它
        self.ok(child, "add", "bug", stdin=BUG)
        with open(os.path.join(child, md), encoding="utf-8") as f:
            self.assertIn("T-9", f.read())

    def test_state_accept_reaches_prompt_in_worktree(self) -> None:
        wt = self.worktree("a")
        self.ok(wt, *START)
        p = subprocess.run([sys.executable, KEEL, "--root", wt, "state", "accept"], capture_output=True,
                           text=True, env=CLEAN_ENV, start_new_session=True)
        self.assertEqual(p.returncode, 3)
        self.assertIn("打不开 /dev/tty", p.stderr)

    def test_main_checkout(self) -> None:
        wt = self.worktree("a")
        for root in (self.root, wt):
            self.assertEqual(store.main_checkout(Project(root)), self.root)
        outer = make_project(os.path.join(self.tmp, "outer"))
        git(outer, "-c", "protocol.file.allow=always", "submodule", "add", "-q", self.root, "docs-repo")
        sub = os.path.join(outer, "docs-repo")  # 子模块里 git 报的第一项是 .git/modules/ 下的目录
        self.assertEqual(store.main_checkout(Project(sub)), sub)

    # ---- 收尾 ----

    def write(self, root: str, rel: str, text: str) -> None:
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, root: str, rel: str) -> str:
        with open(os.path.join(root, DD, rel), encoding="utf-8") as f:
            return f.read()

    def save(self, root: str, *paths: str) -> str:
        git(root, "add", "--", *(paths or ("docs",)))
        git(root, "commit", "-qm", "c")
        return git(root, "rev-parse", "HEAD")

    def tree(self, root: str) -> "set[str]":
        base = os.path.join(root, DD)
        return {os.path.relpath(os.path.join(d, f), base) for d, _, fs in os.walk(base) for f in fs}

    def status(self, root: str) -> str:
        return git(root, "status", "--porcelain", "--untracked-files=all")

    def requirement(self, name: str = "a") -> str:
        """需求分支上有一张已完成的卡，已提交，可以收尾。"""
        wt = self.worktree(name)
        self.ok(wt, *START)
        add_card(wt, review_profile="fast")
        self.ok(wt, "task", "set", "T-1", "--test-exempt-reason", "夹具", "--status", "已完成")
        self.save(wt)
        return wt

    def close(self, root: str, stdin: str = json.dumps(LOG)) -> str:
        return self.ok(root, *CLOSE, stdin=stdin)

    def logs(self, root: str) -> "list[dict]":
        return json.loads(self.ok(root, "list", "log", "--json"))

    def restore(self, root: str) -> None:
        """照提示里的命令执行，从项目外的目录。"""
        cmd = shlex.split(restore_hint(Project(root)).split("`")[1])
        subprocess.run(cmd, cwd=self.tmp, env=CLEAN_ENV, check=True)

    def not_closed(self, root: str, *has: str, code: int = 1, stdin: str = json.dumps(LOG)) -> str:
        """拒绝且什么都没动。"""
        before = self.tree(root), self.status(root), git(root, "ls-files", "-s")
        rc, _, err = run_keel(root, *CLOSE, stdin=stdin)
        self.assertEqual(rc, code, err)
        for h in has:
            self.assertIn(h, err)
        self.assertEqual((self.tree(root), self.status(root), git(root, "ls-files", "-s")), before)
        return err

    def linked(self, name: str = "a") -> "tuple[str, str, str]":
        """linked 布局：(需求 worktree, 代码仓, 代码提交)。提交在代码分支 feat/api 上，没进代码仓的 main。"""
        api = os.path.join(self.tmp, "api")
        os.makedirs(api)
        git(api, "init", "-q", "-b", "main")
        git(api, "commit", "-q", "--allow-empty", "-m", "init")
        self.write(self.root, "AGENTS.md", f"---\nworkspace:\n  mode: linked\n  code_roots:\n    - name: api\n      path: {api}\n---\n")
        self.save(self.root, "AGENTS.md")
        wt = self.worktree(name)
        self.ok(wt, *START, "--code", "api=feat/api")
        git(api, "checkout", "-q", "-b", "feat/api")
        return wt, api, self.code_card(wt, api, "T-1")

    def code_card(self, wt: str, repo: str, tid: str, refs: "list[str] | None" = None) -> str:
        self.write(repo, tid + ".yml", "a: 1\n")
        sha = self.save(repo, tid + ".yml")
        add_card(wt, refs=refs, review_profile="fast")
        self.ok(wt, "task", "commit", tid, "api@" + sha, "--note", "n")
        self.ok(wt, "task", "set", tid, "--test-exempt-reason", "纯配置", "--status", "已完成")
        self.save(wt)
        return sha

    def test_close_each_precondition(self) -> None:
        wt, api, sha = self.linked()
        landed = f"T-1 的 {sha[:12]} 不在 api 的本地主分支 main 上"
        self.not_closed(wt, landed)
        new_requirements(wt)
        both = self.not_closed(wt, "工作区不干净", DD + "/01-requirements.md", landed)  # 同时缺两项，两条都列
        self.assertNotIn("主分支还没合入", both)
        os.remove(os.path.join(wt, DD, "01-requirements.md"))
        git(api, "checkout", "-q", "main")
        git(api, "merge", "-q", "--no-ff", "-m", "m", "feat/api")
        git(api, "tag", "main", "HEAD~1")  # 同名 tag 不能顶替分支

        self.write(wt, "app.txt", "x")  # 文档目录之外的未跟踪文件也算不干净
        self.not_closed(wt, "工作区不干净，先提交或撤掉：app.txt")
        os.remove(os.path.join(wt, "app.txt"))

        add_card(wt)
        self.save(wt)
        self.not_closed(wt, "还有卡没了结，做完或取消：T-2（待开发）")
        self.ok(wt, "task", "set", "T-2", "--status", "已取消", "--cancel-reason", "不做了")
        self.save(wt)

        git(self.root, "commit", "-q", "--allow-empty", "-m", "newer")
        git(self.root, "tag", "main", "HEAD~1")
        self.not_closed(wt, "主分支还没合入当前分支：先用 git merge 合入 refs/heads/main")
        git(wt, "merge", "-q", "-m", "m", "refs/heads/main")
        self.close(wt)

    def test_close_ledger_gaps(self) -> None:
        """每个 F 有 REQ、每条 REQ 有 AC、每条 AC 有直接引用它的卡（已取消的算），没有待确认的 Q。"""
        wt = self.requirement()
        goal, req, ac = CHAIN

        def add(record: "dict[str, str]", **fields: str) -> str:
            rid = self.ok(wt, "add", record["kind"], stdin=json.dumps({**record, **fields}))
            self.save(wt)
            return rid

        self.assertEqual(add(goal), "F-2")
        self.not_closed(wt, "这些 F 下没有 REQ：F-2")
        self.assertEqual(add(req, goal="F-2"), "REQ-2")
        self.assertNotIn("没有 REQ", self.not_closed(wt, "这些 REQ 下没有 AC：REQ-2"))
        self.assertEqual(add(ac, req="REQ-2"), "AC-2")
        self.assertNotIn("没有 AC", self.not_closed(wt, "没有卡直接引用这些 AC：AC-2"))
        add_card(wt, refs=["AC-2"])
        self.ok(wt, "task", "set", "T-2", "--status", "已取消", "--cancel-reason", "转 backlog")
        self.assertEqual(add({"kind": "question", "question": "排队吗？", "impact": "主流程", "owner": "产品"}), "Q-1")
        self.assertNotIn("AC-2", self.not_closed(wt, "还有待确认的问题：Q-1"))
        self.ok(wt, "set", "Q-1", stdin='{"status": "已确认", "answer": "不排"}')
        self.save(wt)
        self.close(wt)

    def test_close_unverified_milestone(self) -> None:
        """里程碑没经人工验证就不能收尾；已验证的放行，不要的解除引用后可以删。"""
        wt = self.requirement()

        def edit(*args: str, stdin: "str | None" = None) -> None:
            self.ok(wt, *args, stdin=stdin)
            self.save(wt)

        for goal in ("能续借", "能预约"):
            edit("add", "milestone", stdin=json.dumps({"goal": goal}))
        edit("set", "F-1", stdin='{"milestone": "M-2"}')
        self.not_closed(wt, "还有没验证的里程碑：M-1（待验证）、M-2（待验证）", "`.keel/bin/keel set M-N`", "`.keel/bin/keel rm M-N`")
        edit("set", "M-1", stdin='{"acceptance": "验证中发现问题"}')
        self.not_closed(wt, "M-1（验证中发现问题）、M-2（待验证）")
        edit("set", "M-1", stdin='{"acceptance": "已验证"}')
        self.assertNotIn("M-1", self.not_closed(wt, "还有没验证的里程碑：M-2（待验证）"))
        edit("set", "F-1", stdin='{"milestone": null}')
        edit("rm", "M-2")
        self.close(wt)

    def test_bug_only_no_log(self) -> None:
        """只修一个小缺陷：没有 F / REQ / AC，不写 01–03，也不要功能日志；没取消的卡引用的 BUG 要了结。"""
        wt = self.worktree("a")
        self.ok(wt, *START)
        bug, later = add_record(wt, "bug", "login-500"), add_record(wt, "bug", "typo")
        self.code_card(wt, wt, "T-1", refs=[bug])
        self.assertNotIn(later, self.not_closed(wt, f"{bug}（T-1）", stdin=""))
        self.ok(wt, "set", bug, stdin='{"status": "已修复", "root_cause": "空指针", "regression": "tests/a.py"}')
        self.save(wt)
        out = self.close(wt, stdin="")
        self.assertIn(later, out)  # 没有卡引用的待修复 BUG 不拦，提醒会留到主分支
        self.assertNotIn(bug, out)
        self.assertEqual(self.logs(wt), [])
        self.assertFalse(os.path.exists(os.path.join(wt, DD, "state")))
        self.restore(wt)
        self.not_closed(wt, "summary", stdin='{"risk": "无"}')
        self.close(wt)  # 不要求，给了照常校验并写入
        self.assertEqual(len(self.logs(wt)), 1)

    def test_close_requires_log(self) -> None:
        wt = self.requirement()
        head = git(wt, "rev-parse", "HEAD")
        err = self.not_closed(wt, "功能日志", stdin="")
        example = err[err.index(".keel/bin/keel"):]  # 照抄就能跑
        for bad, has in (({"summary": " "}, "summary"), ({"risk": "无"}, "modules"), ({**LOG, "title": "x"}, "`title`：由工具填写"),
                         ({**LOG, "nope": "x"}, "nope"), ({**LOG, "summary": "做完了 REQ-1"}, "REQ-1 是需求级编号")):
            self.not_closed(wt, has, stdin=json.dumps(bad))
        p = subprocess.run(["bash", "-c", example], cwd=wt, capture_output=True, text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.restore(wt)
        self.assertEqual((self.status(wt), self.logs(wt)), ("", []))
        self.close(wt)
        log, = self.logs(wt)
        self.assertRegex(log.pop("closed_at"), r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(log, {**LOG, "schema": "keel.log.v1", "title": "邮箱注册登录", "requirement": "feat/a",
                               "result": "已交付", "ledger_commit": head})
        self.assertIn(f"A  {DD}/records/log/{head[:12]}.json", self.status(wt))
        self.assertTrue(git(wt, "show", f"{head}:{META}"))

    def test_log_write_failure_changes_nothing(self) -> None:
        wt = self.requirement()
        records = os.path.join(wt, DD, "records")
        os.chmod(records, 0o555)
        try:
            self.not_closed(wt, "未做任何改动", code=3)
        finally:
            os.chmod(records, 0o755)
        self.close(wt)

    def test_log_protected_by_k1(self) -> None:
        wt = self.requirement()
        self.close(wt)
        git(wt, "commit", "-qm", "收尾")
        rel = f"{DD}/records/log/{git(wt, 'rev-parse', 'HEAD~1')[:12]}.json"
        with open(os.path.join(wt, rel), encoding="utf-8") as f:
            good = f.read()
        self.write(wt, rel, good.replace("注册", "登记"))
        self.refused(wt, "check", code=1, has="K1 `" + rel)
        bad = good.replace("旧会话要失效一次", "见 BUG-2026-12-23-gone")
        self.write(wt, rel, bad)
        git(wt, "add", "docs")
        self.refused(wt, "check", "--merge", code=1, has="BUG-2026-12-23-gone 不存在")  # 合并时和其他项目级记录一样校验
        self.write(wt, rel, good)
        git(wt, "add", "docs")
        self.ok(wt, "check", "--merge")

    def test_log_commands(self) -> None:
        """日志没有编号：只能列出，其余命令说明原因；它引用的记录不能删。"""
        wt = self.requirement()
        bug = add_record(wt, "bug", "login-500")
        self.save(wt)
        self.close(wt, stdin=json.dumps({**LOG, "risk": "留下 " + bug}))
        out = self.ok(wt, "list", "log", "--result", "已交付")
        for x in ("feat/a", "已交付", "邮箱注册登录", LOG["summary"], git(wt, "rev-parse", "HEAD")[:12]):
            self.assertIn(x, out)
        for cmd in ("get", "set", "rm", "add"):
            self.refused(wt, cmd, "log", code=2, has="功能日志没有编号", stdin="")
        self.assertIn("summary：文字，必填", self.ok(wt, "schema", "log"))
        self.refused(wt, "rm", bug, code=1, has="被功能日志引用的记录保留不删")
        self.ok(wt, "set", bug, stdin='{"severity": "P2"}')

    # ---- 放弃 ----

    def abandon(self, branch: str, *args: str, reason: str = "方案换了") -> str:
        return self.ok(self.root, "req", "abandon", branch, "--reason", reason, *args)

    def not_abandoned(self, *args: str, has: "tuple[str, ...]", code: int = 1, reason: str = "方案换了") -> str:
        before = self.tree(self.root), self.status(self.root), git(self.root, "ls-files", "-s")
        rc, _, err = run_keel(self.root, "req", "abandon", *args, "--reason", reason)
        self.assertEqual(rc, code, err)
        for h in has:
            self.assertIn(h, err)
        self.assertEqual((self.tree(self.root), self.status(self.root), git(self.root, "ls-files", "-s")), before)
        return err

    def fixed_bug(self, wt: str, slug: str, commit: str) -> str:
        """已修复、修复提交为 commit 的 BUG，由一张已完成的卡同步。"""
        bug = add_record(wt, "bug", slug)
        tid = add_card(wt, refs=[bug])
        self.ok(wt, "task", "commit", tid, commit, "--note", "n")
        self.ok(wt, "task", "set", tid, "--test-exempt-reason", "纯配置", "--status", "已完成")
        self.ok(wt, "set", bug, stdin='{"status": "已修复", "root_cause": "空指针", "regression": "tests/a.py"}')
        return bug

    def bug(self, bug: str) -> "tuple[str, list, str, str]":
        r = json.loads(self.ok(self.root, "get", bug))
        return r["status"], r["fix_commits"], r["root_cause"], r["regression"]

    def with_doc(self, wt: str, rid: str, kind: str) -> str:
        rel = self.ok(wt, "doc", "new", kind, "--id", rid)
        path = os.path.join(wt, rel)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.write(wt, rel, "\n".join("正文" if ln.startswith("<") and not ln.startswith("<!") else ln for ln in text.split("\n")))
        return rel

    def test_same_day_similar_branches(self) -> None:
        a = self.requirement("a-b")
        tip_a = git(a, "rev-parse", "HEAD")
        self.close(a)
        git(a, "commit", "-qm", "收尾")
        git(self.root, "merge", "-q", "-m", "m", "feat/a-b")
        b = self.requirement("a/b")
        tip_b = git(b, "rev-parse", "HEAD")
        self.abandon("feat/a/b")
        logs = {r["requirement"]: r for r in self.logs(self.root)}
        self.assertEqual({k: (r["result"], r["ledger_commit"]) for k, r in logs.items()},
                         {"feat/a-b": ("已交付", tip_a), "feat/a/b": ("已放弃", tip_b)})
        for r in logs.values():
            self.assertIn(r["requirement"], git(self.root, "show", f"{r['ledger_commit']}:{META}"))

    def test_abandon_keeps_selected(self) -> None:
        self.write(self.root, "app.txt", "1\n")
        base = self.save(self.root, "app.txt")
        old = add_record(self.root, "bug", "old-one")
        self.save(self.root)
        wt = self.worktree("a")
        self.ok(wt, *START)
        self.write(wt, "app.txt", "2\n")
        code = self.save(wt, "app.txt")
        unfixed, fixed = self.fixed_bug(wt, "unmerged", "app@" + code), self.fixed_bug(wt, "merged", "app@" + base)
        adr, dropped = add_record(wt, "adr", "use-json"), add_record(wt, "adr", "no-xml")
        later = self.ok(wt, "backlog", "park", "--slug", "later", "--note", "以后做", "--by", "dev-tasks")
        docs = [self.with_doc(wt, adr, "adr"), self.with_doc(wt, later, "backlog-detail")]
        self.save(wt)
        tip = git(wt, "rev-parse", "HEAD")
        self.write(self.root, "wip.txt", "没提交的\n")
        add_record(wt, "bug", "not-committed")

        out = self.abandon("feat/a", "--keep", unfixed, adr, "--keep", later)
        rows = {ln.split()[1]: ln for ln in out.splitlines() if ln.startswith("- ")}
        self.assertEqual({r for r in rows if "没带回" in rows[r]}, {fixed, dropped})
        self.assertNotIn(old, out)  # 主分支上本来就有的不算新增
        for has in ("没提交的台账改动", wt, "分支 feat/a 还在", "取不回来"):
            self.assertIn(has, out)
        self.assertRegex(out, f"改回待修复.*核对并了结(?s:.*)- {unfixed} app@")
        self.assertEqual(self.bug(unfixed), ("待修复", [], "空指针", "tests/a.py"))
        for rel in docs:
            self.assertEqual(self.read(self.root, rel[len(DD) + 1:]), self.read(wt, rel[len(DD) + 1:]))
        log, = self.logs(self.root)
        self.assertEqual((log["result"], log["summary"], log["title"], log["ledger_commit"], log["modules"]),
                         ("已放弃", "方案换了", "邮箱注册登录", tip, []))
        want = {f"{DD}/records/log/{tip[:12]}.json", f"{DD}/records/bugs/{unfixed}.json", f"{DD}/records/adr/{adr}.json",
                f"{DD}/records/backlog/{later}.json", *docs}
        self.assertEqual(set(self.status(self.root).splitlines()), {"A  " + p for p in want} | {"?? wip.txt"})
        self.assertEqual(git(self.root, "show", "HEAD:app.txt"), "1")
        git(self.root, "commit", "-qm", "放弃")  # 钩子放行
        self.assertTrue(git(self.root, "rev-parse", "--verify", "refs/heads/feat/a"))

        self.not_abandoned("feat/a", "--keep", fixed, has=("已经放弃过", "方案换了"), reason="别的原因")
        out = self.abandon("feat/a", "--keep", fixed, unfixed)  # 补带；已带回的再给一次也行
        self.assertEqual(self.bug(fixed), ("待修复", [], "空指针", "tests/a.py"))
        self.assertEqual(self.status(self.root).splitlines(), [f"A  {DD}/records/bugs/{fixed}.json", "?? wip.txt"])
        self.assertRegex(out, f"{adr}.*已在主分支")
        self.assertRegex(out, f"{dropped}.*没带回")

    def test_abandon_linked_code_repo(self) -> None:
        """代码在别的仓也一样：带回的 BUG 都改回待修复，不看提交在哪；没给 --keep 也写日志、列清单。"""
        wt, api, sha = self.linked()
        landed = "api@" + git(api, "rev-parse", "main")
        fixed, unfixed = self.fixed_bug(wt, "merged", landed), self.fixed_bug(wt, "unmerged", "api@" + sha)
        started = add_record(wt, "bug", "started")
        add_card(wt, refs=[started])
        self.ok(wt, "task", "commit", "T-4", landed, "--note", "n")
        self.ok(wt, "task", "set", "T-4", "--test-exempt-reason", "纯配置", "--status", "已完成")  # 登记了提交，还没了结
        self.save(wt)
        git(self.root, "worktree", "remove", "--force", wt)  # 分支没有检出也能放弃
        out = self.abandon("feat/a")
        self.assertRegex(out, f"{fixed} 没带回")
        self.assertNotIn("没提交的台账改动", out)
        self.assertEqual(len(self.logs(self.root)), 1)
        out = self.abandon("feat/a", "--keep", fixed, unfixed, started)
        self.assertRegex(out, f"{fixed}.*{landed}")
        self.assertIn("核对并了结", out)
        self.assertEqual([self.bug(b)[:2] for b in (fixed, unfixed, started)], [("待修复", [])] * 3)
        git(self.root, "commit", "-qm", "放弃")
        self.ok(self.root, "set", fixed, stdin='{"status": "已修复"}')  # 没有卡、没有提交也能了结
        self.assertEqual(self.bug(fixed), ("已修复", [], "空指针", "tests/a.py"))
        git(self.root, "commit", "-qam", "了结")

    def test_abandon_missing_dependency_lists_ids(self) -> None:
        """依赖的依赖、正文里提到的，一次列全。"""
        wt = self.requirement()
        deep = add_record(wt, "adr", "deep-one")
        mid = add_record(wt, "adr", "mid-one", why=f"接着 {deep} 定的")
        top = add_record(wt, "adr", "top-one", status="已取代", superseded_by=mid)
        cited = add_record(wt, "bug", "cited-one")
        rel = self.with_doc(wt, top, "adr")
        self.write(wt, rel, self.read(wt, rel[len(DD) + 1:]) + f"\n起因是 {cited}\n")
        self.save(wt)
        self.not_abandoned("feat/a", "--keep", top, has=("、".join(sorted((deep, mid, cited))),))
        self.abandon("feat/a", "--keep", top, mid, deep, cited)
        git(self.root, "commit", "-qm", "放弃")

    def test_abandon_conflicting_adr_refused(self) -> None:
        wt = self.requirement()
        adr, bug = add_record(wt, "adr", "use-json"), add_record(wt, "bug", "login-500")
        later = self.ok(wt, "backlog", "park", "--slug", "later", "--note", "以后做", "--by", "dev-tasks")
        rel = self.with_doc(wt, later, "backlog-detail")
        self.save(wt)
        self.assertEqual(add_record(self.root, "adr", "use-json", why="另一个原因"), adr)
        self.write(self.root, rel, "同名的别的内容\n")
        self.not_abandoned("feat/a", "--keep", adr, bug, later, has=(f"{DD}/records/adr/{adr}.json", rel, "换个短名"))

    def test_abandon_conflict_in_head_or_index_refused(self) -> None:
        """主分支上的同名内容可能只在暂存区或 HEAD 里，工作区看不出来。"""
        wt = self.requirement()
        later = self.ok(wt, "backlog", "park", "--slug", "later", "--note", "以后做", "--by", "dev-tasks")
        rel = self.with_doc(wt, later, "backlog-detail")
        self.save(wt)
        path = os.path.join(self.root, rel)
        with open(os.path.join(wt, rel), encoding="utf-8") as f:
            theirs = f.read()

        def refused() -> None:
            self.not_abandoned("feat/a", "--keep", later, has=(rel, "内容不同"))

        self.write(self.root, rel, "主分支上的\n")
        git(self.root, "add", rel)
        with self.subTest("暂存的是另一版，工作区和分支相同"):
            self.write(self.root, rel, theirs)
            refused()
        with self.subTest("已暂存，工作区已删"):
            os.remove(path)
            refused()
        with self.subTest("已提交，工作区已删"):
            git(self.root, "commit", "-qm", "c", "--no-verify")
            refused()

    def test_abandon_same_content_not_staged_refused(self) -> None:
        """内容和分支上相同，但用户没暂存，或暂存了删除：不替用户改暂存区，撤回也恢复不了。"""
        wt = self.requirement()
        adr = add_record(wt, "adr", "use-json")
        rel = self.with_doc(wt, adr, "adr")
        self.save(wt)
        self.write(self.root, rel, self.read(wt, rel[len(DD) + 1:]))
        with self.subTest("没跟踪"):
            self.not_abandoned("feat/a", "--keep", adr, has=(rel, "没有暂存"))
        git(self.root, "add", rel)
        git(self.root, "commit", "-qm", "c", "--no-verify")
        with self.subTest("已提交，又暂存了删除"):
            git(self.root, "rm", "-q", "--cached", rel)
            self.not_abandoned("feat/a", "--keep", adr, has=(rel, "没有暂存"))
            os.remove(os.path.join(self.root, rel))
            self.not_abandoned("feat/a", "--keep", adr, has=(rel,))
        with self.subTest("HEAD 里是另一版，暂存区和工作区恰好相同"):
            theirs = self.read(wt, rel[len(DD) + 1:])
            git(self.root, "reset", "-q", "--hard")
            self.write(self.root, rel, "主分支上的\n")
            git(self.root, "add", rel)
            git(self.root, "commit", "-qm", "c", "--no-verify")
            self.write(self.root, rel, theirs)
            git(self.root, "add", rel)
            self.not_abandoned("feat/a", "--keep", adr, has=(rel, "内容不同"))
            git(self.root, "commit", "-qm", "c", "--no-verify")
        with self.subTest("原样提交着，不用再写"):
            git(self.root, "reset", "-q", "--hard")
            self.abandon("feat/a", "--keep", adr)
            self.assertNotIn(rel, self.status(self.root))

    def test_abandon_after_branch_moved_on(self) -> None:
        """分支前进后补带仍是同一份日志；重用分支名、提交不相干时写新的。"""
        wt = self.requirement()
        self.abandon("feat/a")
        git(self.root, "commit", "-qm", "放弃")
        bug = add_record(wt, "bug", "login-500")
        self.save(wt)
        self.not_abandoned("feat/a", "--keep", bug, has=("方案换了",), reason="别的原因")
        self.assertIn("没有重写", self.abandon("feat/a", "--keep", bug))
        self.assertEqual(len(self.logs(self.root)), 1)
        git(self.root, "commit", "-qm", "补带")
        git(self.root, "worktree", "remove", "--force", wt)
        git(self.root, "branch", "-D", "feat/a")
        self.requirement("a")
        self.abandon("feat/a", reason="又换了")
        self.assertEqual(len(self.logs(self.root)), 2)

    def test_abandon_merged_branch_refused(self) -> None:
        wt = self.requirement()
        git(self.root, "update-ref", "refs/remotes/origin/main", git(wt, "rev-parse", "HEAD"))  # 平台上合并，本地还没取
        self.not_abandoned("feat/a", has=("已经合进主分支", "没有收尾"))
        add_record(wt, "bug", "login-500")
        self.save(wt)  # 合过之后分支又往前走
        self.not_abandoned("feat/a", has=("已经合进主分支", "没有收尾"))

    def test_abandon_dependency_uses_main_version(self) -> None:
        """引用的编号主分支上有就行，不往下查、不比内容；和分支上不同的提示一句。"""
        old = add_record(self.root, "adr", "old-one")
        self.save(self.root)
        wt = self.requirement()
        deep = add_record(wt, "adr", "deep-one")
        dep = add_record(wt, "adr", "dep-one", why=f"接着 {deep} 定的")
        rel = self.with_doc(wt, dep, "adr")
        same = add_record(wt, "adr", "same-one")
        top = add_record(wt, "adr", "top-one", why=f"接着 {dep}、{same}、{old} 定的")
        self.save(wt)
        self.abandon("feat/a", "--keep", dep, same, deep)
        git(self.root, "commit", "-qm", "带回")
        self.ok(self.root, "set", deep, stdin='{"why": "改了"}')
        self.save(self.root)
        out = self.abandon("feat/a", "--keep", top)
        self.assertNotIn("上不同", out)  # 间接引用的不查
        git(self.root, "reset", "-q", "--hard")
        self.write(self.root, rel, self.read(self.root, rel[len(DD) + 1:]) + "\n主分支上改过\n")
        self.ok(self.root, "set", old, stdin='{"why": "改了"}')
        self.save(self.root)
        out = self.abandon("feat/a", "--keep", top)
        for rid in (dep, old):
            self.assertIn(f"{rid} 用的是主分支上的版本，和 feat/a 上不同", out)
        self.assertNotIn(f"{same} 用的是", out)
        self.assertRegex(out, f"{dep} 已在主分支")
        git(self.root, "commit", "-qm", "补带")

    def test_abandon_doc_cites_record_gone_from_main(self) -> None:
        gone = add_record(self.root, "bug", "gone-one")
        self.save(self.root)
        wt = self.requirement()
        adr = add_record(wt, "adr", "use-json")
        rel = self.with_doc(wt, adr, "adr")
        self.write(wt, rel, self.read(wt, rel[len(DD) + 1:]) + f"\n起因是 {gone}\n")
        self.save(wt)
        self.ok(self.root, "rm", gone)
        self.save(self.root)
        self.not_abandoned("feat/a", "--keep", adr, has=(rel, f"{gone} 不存在"))

    def test_abandon_backlog_pattern_must_exist_on_main(self) -> None:
        """暂缓项的去向是经验文件时，主分支上要有；已经带回过的不再查，以后删掉经验不影响重跑。"""
        wt = self.requirement()
        bl = self.ok(wt, "backlog", "park", "--slug", "later", "--note", "以后做", "--by", "x").strip()
        self.write(wt, DD + "/patterns/retry.md", "先退避再重试\n")
        self.ok(wt, "backlog", "reactivate", bl, "--target-flow", "sync", "--target-id", "patterns/retry.md")
        self.save(wt)
        self.not_abandoned("feat/a", "--keep", bl, has=(bl, "patterns/retry.md 不存在", "取到主分支"))
        self.write(self.root, DD + "/patterns/retry.md", "先退避再重试\n")
        self.not_abandoned("feat/a", "--keep", bl, has=(bl, "patterns/retry.md", "git add", "原样重跑"))
        git(self.root, "add", DD + "/patterns/retry.md")
        self.assertRegex(self.abandon("feat/a", "--keep", bl), f"{bl} 带回")
        git(self.root, "commit", "-qm", "放弃")
        git(self.root, "rm", "-q", DD + "/patterns/retry.md")
        self.abandon("feat/a", "--keep", bl)

    def test_abandon_gives_no_unstage_command(self) -> None:
        """用户可能又暂存过新版本，照命令取消就找不回来了：只提醒先看清，列出这次写入的文件。"""
        wt = self.requirement()
        bug, adr = add_record(wt, "bug", "login-500"), add_record(wt, "adr", "use-json")
        self.with_doc(wt, adr, "adr")
        self.save(wt)
        had = self.tree(self.root)
        out = self.abandon("feat/a", "--keep", bug, adr)
        self.assertIn("git diff --cached", out)
        self.assertNotRegex(out, r"\breset\b|\brm\b")
        lines = out.splitlines()
        at = next(i for i, ln in enumerate(lines) if "git diff --cached" in ln)
        self.assertEqual({ln[len(DD) + 3:] for ln in lines[at + 1:] if ln.startswith("- docs/")}, self.tree(self.root) - had)

    def test_abandon_follows_document_path_in_record(self) -> None:
        """迁来的记录，正文不叫 <编号>.md：带回、比对都按记录里的路径。"""
        wt = self.requirement()
        adr, rel = add_record(wt, "adr", "use-json"), DD + "/adr/ADR-001-old-name.md"
        self.write(wt, rel, "旧正文\n")
        p = Project.find(wt)
        with p.lock():
            records.set_tool_field(p, adr, "body", rel)
        self.save(wt)
        self.abandon("feat/a", "--keep", adr)
        self.assertIn("A  " + rel, self.status(self.root).splitlines())

    def test_abandon_lists_changed_old_records(self) -> None:
        """改过的旧记录不带回，列出来；只改了正文的也算。"""
        bug, adr, same = add_record(self.root, "bug", "old-bug"), add_record(self.root, "adr", "old-adr"), \
            add_record(self.root, "adr", "untouched")
        rel = self.with_doc(self.root, adr, "adr")
        self.save(self.root)
        wt = self.requirement()
        self.assertNotIn("改过", self.abandon("feat/a"))
        git(self.root, "commit", "-qm", "放弃")
        self.ok(wt, "set", bug, stdin='{"severity": "P2"}')
        self.write(wt, rel, self.read(wt, rel[len(DD) + 1:]) + "\n补一句\n")
        self.save(wt)
        out = self.abandon("feat/a")
        self.assertIn("要保留的改动在主分支上重做", out)
        for rid in (bug, adr):
            self.assertIn(f"- {rid} ", out)
        self.assertNotIn(same, out)
        self.assertEqual(self.status(self.root), "")

    def test_abandon_refusals(self) -> None:
        wt = self.requirement()
        self.not_abandoned("feat/none", has=("本地没有分支 feat/none",))
        self.not_abandoned("main", has=("主分支",))
        self.not_abandoned("feat/a", "--keep", "BUG-2026-12-23-gone", has=("BUG-2026-12-23-gone 不是",))
        self.not_abandoned("feat/a", has=("summary",), reason=" ")
        self.refused(wt, "req", "abandon", "feat/a", "--reason", "x", code=1, has="只能在主分支 main 上")
        git(self.root, "branch", "plain")
        self.not_abandoned("plain", has=("没有 " + META,))
        git(self.root, "branch", "feat/a-child", "feat/a")
        self.not_abandoned("feat/a-child", has=("属于需求分支 feat/a",))
        lock = git(self.root, "rev-parse", "--path-format=absolute", "--git-path", "index.lock")
        with open(lock, "w"):
            pass
        rc, _, err = run_keel(self.root, "req", "abandon", "feat/a", "--reason", "x")
        os.remove(lock)
        self.assertEqual((rc, self.logs(self.root), self.status(self.root)), (3, [], ""), err)
        self.close(wt)
        git(wt, "commit", "-qm", "收尾")
        self.not_abandoned("feat/a", has=("已经收尾",))

    def test_close_needs_newer_remote_main(self) -> None:
        wt = self.requirement()
        git(self.root, "commit", "-q", "--allow-empty", "-m", "newer")
        git(self.root, "update-ref", "refs/remotes/origin/main", "main")
        git(self.root, "reset", "-q", "--hard", "HEAD~1")
        self.not_closed(wt, "合入 refs/remotes/origin/main")

    def test_close_code_main_branch(self) -> None:
        """代码仓的主分支名：先看项目配置，再按仓推断；只认本地分支。"""
        wt, api, _ = self.linked()
        git(api, "branch", "-m", "main", "trunk")
        self.not_closed(wt, "判断不出 api 的主分支")
        git(api, "update-ref", "refs/remotes/origin/trunk", "feat/api")
        git(api, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.not_closed(wt, "不在 api 的本地主分支 trunk 上")
        git(api, "branch", "-D", "trunk")
        self.not_closed(wt, "api 里没有本地主分支 trunk", "git fetch origin trunk:trunk")
        self.ok(wt, "init", "--code-main", "api=release")
        self.save(wt)
        git(api, "branch", "release", "feat/api")
        self.close(wt)

    def test_close_hidden_or_ignored_files_refused(self) -> None:
        """git 看不出改动的文件删了取不回来。"""
        wt = self.requirement()
        good = new_requirements(wt)
        self.save(wt)
        for flag in ("assume-unchanged", "skip-worktree"):
            git(wt, "update-index", "--" + flag, DD + "/01-requirements.md")
            self.write(wt, DD + "/01-requirements.md", good + "没提交的内容\n")
            self.not_closed(wt, "让 git 不看改动", "01-requirements.md")
            self.write(wt, DD + "/01-requirements.md", good)
            git(wt, "update-index", "--no-" + flag, DD + "/01-requirements.md")

    def test_close_ignored_files(self) -> None:
        """忽略的台账文件会混进下一个需求，拦；其余只列出来。"""
        wt = self.requirement()
        self.write(wt, ".gitignore", f"{DD}/state/tasks/T-2.json\n.batch-checkpoint.json\n*.log\n")
        self.save(wt, ".gitignore")
        add_card(wt)
        self.ok(wt, "task", "set", "T-2", "--status", "已取消", "--cancel-reason", "不做了")
        self.write(wt, DD + "/.batch-checkpoint.json", "{}\n")
        self.save(wt)
        err = self.not_closed(wt, "台账文件被 .gitignore 忽略", DD + "/state/tasks/T-2.json")
        self.assertNotIn(".batch-checkpoint.json", err)
        git(wt, "add", "-f", DD + "/state/tasks/T-2.json")
        self.save(wt)
        out = self.close(wt)
        self.assertIn(f"没有删（git 里取不回来）；不要的自己删掉，免得混进下一个需求：\n- {DD}/.batch-checkpoint.json", out)
        self.assertEqual(self.tree(wt) - {"00-baseline.md", "records/meta.json"},
                         {".batch-checkpoint.json", f"records/log/{git(wt, 'rev-parse', 'HEAD')[:12]}.json"})
        b = self.worktree("b")
        self.write(b, ".gitignore", DD + "/state/\n")
        git(b, "add", ".gitignore")
        git(self.root, "checkout", "-q", "--detach")
        git(b, "commit", "-qm", "c")
        git(b, "branch", "-f", "main")
        self.ok(b, *START)
        self.not_closed(b, "台账文件被 .gitignore 忽略", META)

    def test_close_nested_repo_refused(self) -> None:
        wt = self.requirement()
        nested = os.path.join(wt, DD, "audit", "F-1")
        os.makedirs(nested)
        git(nested, "init", "-q", "-b", "main")
        git(nested, "commit", "-q", "--allow-empty", "-m", "c")
        git(wt, "add", "docs")
        git(wt, "commit", "-qm", "c", "--no-verify")
        self.not_closed(wt, "嵌套的 git 仓", DD + "/audit/F-1")

    def test_close_during_git_operation(self) -> None:
        wt = self.requirement()
        git(wt, "branch", "other")
        git(wt, "checkout", "-q", "other")
        git(wt, "commit", "-q", "--allow-empty", "-m", "c")
        git(wt, "checkout", "-q", "feat/a")
        git(wt, "merge", "-q", "--no-ff", "--no-commit", "other")
        self.not_closed(wt, "有没做完的合并类操作（MERGE_HEAD）")
        git(wt, "merge", "--abort")
        git(wt, "update-ref", "--no-deref", "REBASE_HEAD", "HEAD")  # 解决过冲突的 rebase 会留下它
        self.close(wt)

    def test_stdin_closed_or_terminal(self) -> None:
        wt = self.worktree("a")
        self.ok(wt, *START)
        self.save(wt)

        def run(stdin: str, *args: str) -> "subprocess.CompletedProcess[str]":
            if stdin == "closed":
                return subprocess.run(["bash", "-c", '"$@" <&-', "x", sys.executable, KEEL, "--root", wt, *args],
                                      capture_output=True, text=True, env=CLEAN_ENV)
            master, slave = os.openpty()
            try:
                return subprocess.run([sys.executable, KEEL, "--root", wt, *args], stdin=slave, capture_output=True,
                                      text=True, env=CLEAN_ENV, timeout=60)
            finally:
                os.close(master)
                os.close(slave)
        for stdin in ("closed", "terminal"):
            with self.subTest(stdin=stdin):
                for args in (("add", "goal"), ("add",), ("set", "F-1")):
                    p = run(stdin, *args)
                    self.assertEqual(p.returncode, 2, p.stderr)
                    self.assertIn("标准输入是空的", p.stderr)
                p = run(stdin, *CLOSE)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.restore(wt)

    def test_init_code_main(self) -> None:
        self.refused(self.root, "init", "--code-main", "api=main", code=2, has="--code-main 要按 workspace 声明")
        wt, api, _ = self.linked()
        git(api, "branch", "-m", "main", "trunk")
        self.not_closed(wt, "keel init --code-main api=<分支>")
        for bad, has in (("wbe=main", "wbe；可用：api"), ("api", "格式不对"), ("api=a..b", "格式不对")):
            self.refused(wt, "init", "--code-main", bad, code=2, has=has)
        self.refused(wt, "init", "--code-main", "api=x", "--code-main", "api=y", code=2, has="重复")
        self.assertEqual(self.status(wt), "")
        p = Project(wt)
        with p.lock():
            store.write_atomic(p, store.RECORDS_META, dump({**p.config(), "code_main": {"web": "main", "api": "x"}}))
        self.ok(wt, "init", "--code-main", "api=trunk")
        self.assertEqual(p.config()["code_main"], {"web": "main", "api": "trunk"})  # 只更新给出的仓
        self.assertEqual(p.config()["main_branch"], "main")
        self.save(wt)
        self.not_closed(wt, "不在 api 的本地主分支 trunk 上")
        fresh = make_project(os.path.join(self.tmp, "fresh"))
        self.write(fresh, "AGENTS.md", "---\nworkspace:\n  mode: shell\n  code_roots: [app]\n---\n")
        self.ok(fresh, "init", "--main", "main", "--code-main", "app=release")
        self.assertEqual(Project(fresh).config()["code_main"], {"app": "release"})

    def test_init_adoption(self) -> None:
        """接管提交按代码仓登记，存完整 sha；登记过的不改。"""
        self.refused(self.root, "init", "--adoption", "api=HEAD", code=2, has="先在 AGENTS.md 声明")
        wt, api, sha = self.linked()
        first = git(api, "rev-parse", "main")
        doc_sha = git(self.root, "rev-parse", "main")
        for bad, has in (("wbe=" + sha, "wbe；可用：api"), ("api", "格式不对"), ("api=", "格式不对"),
                         ("api=" + doc_sha, "解析不到"), ("api=--all", "解析不到")):
            self.refused(wt, "init", "--adoption", bad, code=2, has=has)
        self.assertNotIn("commits 条目", run_keel(wt, "init", "--adoption", "api=0000000")[2])  # 那是完成门的提示
        self.refused(wt, "init", "--adoption", "api=main", "--adoption", "api=main", code=2, has="重复")
        self.assertEqual(Project(wt).config()["adoption"], {})
        self.ok(wt, "init", "--adoption", "api=" + first[:10])
        self.assertEqual(Project(wt).config()["adoption"], {"api": first})
        self.ok(wt, "init", "--adoption", "api=main")  # 同一个提交，重跑不报错
        self.refused(wt, "init", "--adoption", "api=" + sha, code=2, has="已经登记为 " + first)
        self.assertEqual(Project(wt).config()["adoption"], {"api": first})
        fresh = make_project(os.path.join(self.tmp, "fresh"))
        self.write(fresh, "AGENTS.md", "---\nworkspace:\n  mode: inline\n---\n")
        self.refused(fresh, "init", "--adoption", "app=HEAD", "--adoption", "web=HEAD", code=2, has="只登记一个")
        self.ok(fresh, "init", "--main", "main", "--adoption", "app=HEAD")
        self.assertEqual(Project(fresh).config()["adoption"], {"app": git(fresh, "rev-parse", "HEAD")})
        self.refused(fresh, "init", "--adoption", "web=HEAD", code=2, has="只登记一个")

    def test_init_adoption_checked_under_lock(self) -> None:
        """等锁时另一个进程先登记了：按锁内读到的配置判，不覆盖。"""
        wt, api, sha = self.linked()
        first = git(api, "rev-parse", "main")
        real = store.Project.lock

        @contextmanager
        def late(p: Project) -> "Iterator[None]":
            with real(p):
                store.init_records(p, None, {}, {"api": first})
            with real(p):
                yield

        with mock.patch.object(store.Project, "lock", late), mock.patch("sys.stderr"):
            self.assertEqual(keel.main(["--root", wt, "init", "--adoption", "api=" + sha]), 2)
        self.assertEqual(Project(wt).config()["adoption"], {"api": first})

    def test_close_wrong_place(self) -> None:
        self.not_closed(self.root, "没有进行中的需求", code=3)
        wt = self.requirement()
        self.not_closed(self.worktree("child", "feat/a"), wt, code=3)

    def test_close_deletes_by_lifetime(self) -> None:
        wt = self.worktree("a")
        self.ok(wt, *START)
        bug = self.ok(wt, "add", "bug", stdin=BUG)
        add_card(wt, refs=[bug])
        self.ok(wt, "task", "set", "T-1", "--status", "已取消", "--cancel-reason", "不做了")
        self.ok(wt, "backlog", "park", "--slug", "later", "--note", "n", "--by", "dev-tasks")
        gone = ["01-requirements.md", "02-system-design.md", "03-test-cases.md", "05-test-report.md",
                "audit/F-1/review.diff", "audit/F-1/注错 记录.md"]
        kept = ["audit/migration-v3-backlog.md", "adr/ADR-x.md", "未登记 的.md", "notes/n.txt"]
        for kind in ("requirements", "design", "test-cases", "test-report"):
            new_doc(wt, kind)
        for rel in [*gone[4:], *kept]:
            self.write(wt, f"{DD}/{rel}", "x\n")
        self.write(wt, DD + "/02-system-design.md", self.read(wt, "02-system-design.md") + "\n见 T-1\n")  # 随记录一起删，不算悬空
        self.ok(wt, "render")
        self.write(wt, ".gitignore", "*.log\n")
        self.write(wt, DD + "/audit/F-2/run.log", "被忽略的\n")
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "c", "--no-verify")  # 未登记路径平时提交不了
        head, before = git(wt, "rev-parse", "HEAD"), self.tree(wt)
        out = self.close(wt, stdin="")  # 引用 bug 的卡已取消：它还是待修复也不拦
        self.assertIn(bug, out)
        after = self.tree(wt)
        self.assertEqual(before - after, {*gone, "04-dev-tasks.md", "state/meta.json", "state/tasks/T-1.json"})
        self.assertLessEqual({*kept, "00-baseline.md", "records/meta.json", f"records/bugs/{bug}.json",
                              "audit/F-2/run.log"}, after)
        self.assertFalse(os.path.exists(os.path.join(wt, DD, "state")))
        self.assertFalse(os.path.exists(os.path.join(wt, DD, "audit/F-1")))
        for rel in ("未登记 的.md", "notes/n.txt", "audit/F-2/run.log"):
            self.assertIn(f"- {DD}/{rel}", out)
        self.assertNotIn("migration-v3-backlog", out)
        self.assertEqual(git(wt, "rev-parse", "HEAD"), head)  # 不提交
        self.assertTrue(all(ln.startswith("D ") for ln in git(wt, "status", "--porcelain").splitlines()))
        self.ok(wt, "check")
        git(wt, "commit", "-qm", "收尾")  # 钩子放行
        self.assertEqual(git(wt, "status", "--porcelain"), "")

    def test_close_then_restore_is_clean(self) -> None:
        wt = self.requirement()
        before = self.tree(wt)
        self.close(wt)
        self.restore(wt)
        self.assertEqual((self.tree(wt), self.status(wt)), (before, ""))
        self.ok(wt, "check")
        add_card(wt)
        os.remove(os.path.join(wt, DD, "state/tasks/T-1.json"))  # 还原后，手工删除照样拦
        self.refused(wt, "check", code=1, has="T-1.json")

    def test_close_interrupted_can_restore_and_retry(self) -> None:
        wt = self.requirement()
        self.write(wt, DD + "/audit/F-1/review.diff", "x\n")
        self.save(wt)
        locked = os.path.join(wt, DD, "state/tasks")
        os.chmod(locked, 0o555)
        try:
            rc, _, err = run_keel(wt, *CLOSE, stdin=json.dumps(LOG))
        finally:
            os.chmod(locked, 0o755)
        self.assertEqual(rc, 3, err)
        self.assertIn(f"删除 {DD}/state/tasks/T-1.json 失败", err)
        self.assertIn(DD + "/audit/F-1/review.diff", err)
        self.assertIn(restore_hint(Project(wt)), err)
        self.assertTrue(os.path.exists(os.path.join(wt, META)))
        self.assertEqual(store.integrity_violations(Project(wt)), [])
        self.restore(wt)
        self.assertEqual(self.status(wt), "")
        self.close(wt)

    def test_close_index_locked_changes_nothing(self) -> None:
        wt = self.requirement()
        lock = git(wt, "rev-parse", "--path-format=absolute", "--git-path", "index.lock")
        with open(lock, "w"):
            pass
        rc, _, err = run_keel(wt, *CLOSE, stdin=json.dumps(LOG))
        os.remove(lock)
        self.assertEqual(rc, 3)
        self.assertIn("未做任何改动", err)
        self.assertEqual(self.status(wt), "")

    def test_close_interrupted_before_delete_changes_nothing(self) -> None:
        """日志写完、暂存前后按了 Ctrl-C：撤回日志和暂存区，原样抛出，可以重跑。"""
        wt = self.requirement()
        before = self.tree(wt), git(wt, "ls-files", "-s")
        real = req._stage
        for staged in (False, True):
            def interrupted(*args: object, staged: bool = staged) -> None:
                if staged:
                    real(*args)  # type: ignore[arg-type]
                raise KeyboardInterrupt

            with self.subTest(staged=staged), mock.patch.object(req, "_stage", interrupted), \
                    mock.patch.object(keel, "_read_stdin", return_value=json.dumps(LOG).encode()):
                self.assertRaises(KeyboardInterrupt, keel.main, ["--root", wt, *CLOSE])
                self.assertEqual((self.tree(wt), git(wt, "ls-files", "-s"), self.status(wt)), (*before, ""))
        self.close(wt)

    def test_cancelled_card_in_code_repo(self) -> None:
        """代码在别的仓：撤掉后才能取消，取消后不要求它进主分支。"""
        wt, api, sha = self.linked()
        add_card(wt, refs=["AC-1"], review_profile="fast")
        self.ok(wt, "task", "set", "T-2", "--test-exempt-reason", "夹具", "--status", "已完成")
        cancel = ("task", "set", "T-1", "--status", "已取消", "--cancel-reason", "不做了")
        self.refused(wt, *cancel, code=1, has="它的提交还在分支上")
        git(api, "branch", "-f", "main", sha)  # 已经合进代码主分支：以主分支为准
        git(api, "revert", "--no-edit", sha)
        self.refused(wt, *cancel, code=1, has="它的提交还在分支上")
        git(api, "branch", "-f", "main", "feat/api")
        git(api, "revert", "--no-edit", "HEAD")
        git(api, "update-ref", "refs/remotes/origin/main", "HEAD")  # 远端又加了回来，本地主分支还没取
        self.refused(wt, *cancel, code=1, has="origin/main")
        git(api, "update-ref", "refs/remotes/origin/main", sha)  # 反过来：本地撤掉了，远端引用是旧的
        git(api, "reset", "-q", "--hard", sha)
        self.ok(wt, *cancel)
        self.save(wt)
        self.close(wt)

    def test_close_nothing_delivered(self) -> None:
        wt = self.worktree("a")
        self.ok(wt, *START)
        add_card(wt)
        self.ok(wt, "task", "set", "T-1", "--status", "已取消", "--cancel-reason", "转暂缓")
        self.save(wt)
        self.not_closed(wt, "没有一张已完成的卡", "req abandon")

    def test_cancelled_card_leaves_no_code(self) -> None:
        """不做了的卡，代码要撤掉或由别的卡接手。"""
        wt = self.worktree("a")
        self.ok(wt, *START)
        add_card(wt, review_profile="fast")
        add_card(wt, refs=["AC-1"], review_profile="fast")
        cancel = ("task", "set", "T-1", "--status", "已取消", "--cancel-reason", "不做了")

        def code(name: str) -> str:
            self.write(wt, name, "x = 1\n")
            self.save(wt, name)
            return git(wt, "rev-parse", "HEAD")

        def reg(tid: str, sha: str) -> tuple[str, ...]:
            return ("task", "commit", tid, f"app@{sha}", "--note", "n")

        first = code("a.py")
        self.ok(wt, *reg("T-1", first))
        self.refused(wt, *cancel, code=1, has="它的提交还在分支上")
        git(wt, "revert", "--no-edit", first)
        undo = git(wt, "rev-parse", "HEAD")
        git(wt, "revert", "--no-edit", undo)  # 撤销又被撤销：代码回来了
        self.refused(wt, *cancel, code=1, has="它的提交还在分支上")
        git(wt, "revert", "--no-edit", "HEAD")
        self.ok(wt, *cancel)
        later = code("b.py")  # 取消之后才合进来的
        self.ok(wt, "task", "set", "T-1", "--status", "待开发")
        self.ok(wt, *reg("T-1", later))
        self.refused(wt, *cancel, code=1, has=later)
        self.ok(wt, *reg("T-2", later))  # 由没完成的卡接手
        self.ok(wt, *cancel)
        self.ok(wt, "task", "set", "T-2", "--test-exempt-reason", "夹具", "--status", "已完成")
        self.save(wt)
        self.close(wt)

    def test_unreviewed_code_not_added_to_finished_card(self) -> None:
        wt = self.requirement()
        add_card(wt, refs=["AC-1"])
        git(wt, "checkout", "-q", "-b", "side")
        self.write(wt, "a.py", "x = 1\n")
        git(wt, "add", "a.py")
        git(wt, "commit", "-qm", "c")
        sha = git(wt, "rev-parse", "HEAD")
        git(wt, "checkout", "-q", "feat/a")
        self.ok(wt, "task", "commit", "T-2", f"app@{sha}", "--note", "n")
        self.ok(wt, "task", "set", "T-2", "--status", "已取消", "--cancel-reason", "不做了")  # 还没合进来
        git(wt, "merge", "-q", "side")
        self.save(wt)
        self.not_closed(wt, "T-2 不做了")
        for ref in (sha, sha[:12]):
            self.refused(wt, "task", "commit", "T-1", f"app@{ref}", "--note", "n", code=1, has="还没审查过")

    def test_abandoned_requirement_stays_abandoned(self) -> None:
        wt = self.requirement()
        self.assertNotIn("已放弃", self.ok(wt, "next"))
        self.ok(self.root, "req", "abandon", "feat/a", "--reason", "不做了")
        out = self.ok(wt, "next")  # 主分支检出里写了、还没提交
        self.assertIn("阶段：已放弃", out)
        self.assertIn("先提交", out)
        self.assertNotIn("git revert", out)
        git(self.root, "commit", "-qm", "放弃")
        git(self.root, "checkout", "-q", "--detach")
        self.assertIn("阶段：已放弃", self.ok(wt, "next"))  # 从主分支的提交里读
        self.not_closed(wt, "已经放弃")
        git(self.root, "checkout", "-q", "main")
        git(self.root, "update-ref", "refs/remotes/origin/main", "main")
        git(self.root, "revert", "--no-edit", "HEAD")  # 撤掉了还没推送：远端的旧记录不算
        self.assertNotIn("已放弃", self.ok(wt, "next"))
        git(self.root, "reset", "-q", "--hard", "HEAD~2")  # 别处放弃并推送了，本地还没拉
        self.assertIn("阶段：已放弃", self.ok(wt, "next"))

    def test_abandon_before_first_commit(self) -> None:
        wt = self.worktree("a")
        self.ok(wt, *START)
        self.refused(self.root, "req", "abandon", "feat/a", "--reason", "x", code=1, has="还没提交")

    def test_init_in_repo_without_commits(self) -> None:
        root = make_project(os.path.join(self.tmp, "fresh"), commit=False)
        self.ok(root, "init")
        self.assertEqual(Project(root).config()["main_branch"], "main")

    def test_close_inline_card(self) -> None:
        """代码与文档同仓：提交随需求分支合入，不要求已在主分支。"""
        wt = self.worktree("a")
        self.ok(wt, *START)
        self.code_card(wt, wt, "T-1")
        self.close(wt)

    def test_close_shell_submodule_pointer(self) -> None:
        """子模块指针变化不算不干净；暂存了会混进收尾提交，要拦。"""
        up = os.path.join(self.tmp, "up")
        os.makedirs(up)
        git(up, "init", "-q", "-b", "main")
        git(up, "commit", "-q", "--allow-empty", "-m", "init")
        git(self.root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", "--name", "api", up, "api")
        self.write(self.root, "AGENTS.md", "---\nworkspace:\n  mode: shell\n  code_roots: [api]\n---\n")
        self.save(self.root, "AGENTS.md")
        git(self.root, "checkout", "-q", "-b", "feat/a")  # 不开 worktree，直接在外壳主检出上做
        self.ok(self.root, *START, "--code", "api=feat/a")
        sub = os.path.join(self.root, "api")
        git(sub, "checkout", "-q", "-b", "feat/a")
        self.code_card(self.root, sub, "T-1")
        self.not_closed(self.root, "不在 api 的本地主分支 main 上")
        git(sub, "checkout", "-q", "main")
        git(sub, "merge", "-q", "--no-ff", "-m", "m", "feat/a")
        self.assertEqual(self.status(self.root), "M api")  # 未暂存的指针变化
        git(self.root, "add", "api")
        self.not_closed(self.root, "工作区不干净，先提交或撤掉：api")
        git(self.root, "restore", "--staged", "api")
        self.close(self.root)
        self.assertNotIn("api", git(self.root, "diff", "--cached", "--name-only").splitlines())

    def test_close_commit_and_merge(self) -> None:
        a, b = self.requirement("a"), self.requirement("b")
        adr = self.ok(a, "add", "adr", stdin='{"slug": "use-json", "title": "用 JSON", "why": "原因", "status": "已采纳"}')
        self.save(a)
        ledger = {f for f in self.tree(b) if f.startswith("state/") or f.startswith("04-")}
        blobs = git(b, "ls-files", "-s", DD + "/state", DD + "/04-dev-tasks.md")
        self.close(a)
        git(a, "commit", "-qm", "收尾")
        git(self.root, "merge", "-q", "-m", "m", "feat/a")
        log = f"records/log/{git(a, 'rev-parse', 'HEAD~1')[:12]}.json"
        self.assertEqual(self.tree(self.root), {"00-baseline.md", "records/meta.json", f"records/adr/{adr}.json", log})
        git(b, "merge", "-q", "-m", "m", "main")
        self.assertLessEqual(ledger, self.tree(b))
        self.assertEqual(git(b, "ls-files", "-s", DD + "/state", DD + "/04-dev-tasks.md"), blobs)
        self.close(b)
        git(b, "commit", "-qm", "收尾")
        git(self.root, "merge", "-q", "-m", "m", "feat/b")
        self.assertEqual(gates.requirement_files(store.head_blobs(Project(self.root), (DD,))), [])
        self.assertTrue(git(self.root, "show", "feat/a~1:" + META))  # 收尾前的提交能取回台账


if __name__ == "__main__":
    unittest.main()
