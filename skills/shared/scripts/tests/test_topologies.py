"""三种拓扑各走完需求的一生：开始 → 建卡 → 登记提交 → 标完成 → 收尾 → 合并。只用命令行与 git。"""
import json
import os
import subprocess
import tempfile
import unittest

from helpers import CLEAN_ENV, LOG, add_card, add_record, git, make_project, new_requirements, run_keel
from keellib import gates, store
from keellib.store import Project

DD = "docs/devdocs"
BRANCH = "feat/signup"
CODE_BRANCH = "feat/api"


class TopologyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.tmp = os.path.realpath(self._t.name)
        self.main = make_project(os.path.join(self.tmp, "docs-repo"))
        self.wt = os.path.join(self.tmp, "wt")

    def write(self, root: str, rel: str, text: str) -> None:
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def save(self, root: str, *paths: str) -> str:
        git(root, "add", "--", *paths)
        git(root, "commit", "-qm", "c")
        return git(root, "rev-parse", "HEAD")

    def keel(self, root: str, *args: str, stdin: str = "") -> str:
        code, out, err = run_keel(root, *args, stdin=stdin)
        self.assertEqual(code, 0, err)
        return out.strip()

    def refused(self, root: str, *args: str, has: str) -> None:
        code, _, err = run_keel(root, *args, stdin="")
        self.assertNotEqual(code, 0)
        self.assertIn(has, err)

    def shim(self, checkout: str, target: str, *args: str) -> None:
        """目标 worktree 里没有垫片，借 checkout 的。"""
        self.assertFalse(os.path.exists(os.path.join(target, ".keel", "bin")))
        p = subprocess.run([os.path.join(checkout, ".keel/bin/keel"), "--root", target, *args],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 0, p.stderr)

    def code_repo(self, name: str) -> str:
        path = os.path.join(self.tmp, name)
        os.makedirs(path)
        git(path, "init", "-q", "-b", "main")
        git(path, "commit", "-q", "--allow-empty", "-m", "init")
        return path

    def setup_main(self, declaration: str, *init: str) -> None:
        self.write(self.main, "AGENTS.md", f"---\nworkspace:\n{declaration}---\n")
        self.keel(self.main, "init", "--main", "main", *init)
        self.save(self.main, "AGENTS.md", "docs")

    def start(self, *code: str) -> None:
        git(self.main, "worktree", "add", "-q", "-b", BRANCH, self.wt, "main")
        self.shim(self.main, self.wt, "req", "start", "--title", "邮箱注册登录", *code)
        self.save(self.wt, "docs")

    def develop(self, repo: str, base: str, code_wt: str) -> None:
        """在 repo 的子 worktree 里做卡，合回 base（检出在 code_wt），登记并标完成。"""
        new_requirements(self.wt)
        tid = add_card(self.wt, title="注册接口")
        self.save(self.wt, "docs")

        child = os.path.join(self.tmp, "child")
        git(code_wt, "worktree", "add", "-q", "-b", "card-1", child, base)
        self.write(child, "test_a.py", "assert f() == 1\n")
        t = self.save(child, "test_a.py")
        self.write(child, "a.py", "def f():\n    return 1\n")
        c = self.save(child, "a.py")
        self.shim(self.wt, child, "task", "precheck", "--test", t, "--code", c)

        self.keel(self.wt, "task", "commit", tid, f"{repo}@{t}", "--kind", "test", "--note", "测试")
        self.keel(self.wt, "task", "commit", tid, f"{repo}@{c}", "--note", "实现")
        self.write(self.wt, f"{DD}/audit/{tid}/mutation.txt", "改 a.py 返回值，test_a 变红\n")
        done = ("task", "set", tid, "--record", f"{DD}/audit/{tid}/", "--status")
        self.refused(self.wt, *done, "review_pending", has=f"的需求代码分支 {base} 上")
        git(code_wt, "merge", "-q", "--no-ff", "-m", "m", "card-1")
        git(code_wt, "worktree", "remove", child)
        self.keel(self.wt, *done, "review_pending")
        self.keel(self.wt, *done, "已完成")
        self.save(self.wt, "docs")

    def finish(self) -> None:
        """收尾、合入主分支、删 worktree；期间主分支有别的提交。"""
        adr = add_record(self.wt, "adr", "use-json")
        self.save(self.wt, "docs")
        self.write(self.main, "other.txt", "x")
        self.save(self.main, "other.txt")
        self.refused(self.wt, "req", "close", has="主分支还没合入当前分支")
        git(self.wt, "merge", "-q", "-m", "m", "main")
        self.keel(self.wt, "req", "close", stdin=json.dumps(LOG))
        git(self.wt, "commit", "-qm", "收尾")
        git(self.main, "merge", "-q", "-m", "m", BRANCH)
        files = store.head_blobs(Project(self.main), (DD,))
        self.assertEqual(gates.requirement_files(files), [])
        on_main = git(self.main, "ls-tree", "-r", "--name-only", "main").splitlines()
        for rel in (DD + "/01-requirements.md", DD + "/state/meta.json"):  # 不靠工具自己的分类
            self.assertNotIn(rel, on_main)
        self.assertIn(f"{DD}/records/adr/{adr}.json", files)
        git(self.main, "worktree", "remove", self.wt)  # 不加 --force
        self.assertFalse(os.path.exists(self.wt))

    def land_code(self, repo: str, code_wt: str) -> None:
        """代码没进代码仓的主分支时不能收尾；合进去并删掉代码 worktree。"""
        self.refused(self.wt, "req", "close", has="不在 api 的本地主分支 main 上")
        git(repo, "merge", "-q", "--no-ff", "-m", "m", CODE_BRANCH)
        git(repo, "worktree", "remove", code_wt)

    def test_inline(self) -> None:
        self.setup_main("  mode: inline\n")
        self.start()
        sibling = os.path.join(self.tmp, "sibling")
        git(self.main, "worktree", "add", "-q", "-b", "card-0", sibling, BRANCH)
        self.refused(sibling, "task", "set", "T-1", "--status", "进行中", has=f"台账在 {self.wt}")
        git(self.main, "worktree", "remove", sibling)
        self.develop("app", BRANCH, self.wt)
        self.finish()
        self.assertTrue(os.path.exists(os.path.join(self.main, "a.py")))

    def test_linked(self) -> None:
        api = self.code_repo("api")
        self.setup_main("  mode: linked\n  code_roots:\n    - name: api\n      path: ../api\n", "--code-main", "api=main")
        self.start("--code", "api=" + CODE_BRANCH)
        code_wt = os.path.join(self.tmp, "api-wt")
        git(api, "worktree", "add", "-q", "-b", CODE_BRANCH, code_wt, "main")
        self.develop("api", CODE_BRANCH, code_wt)
        self.land_code(api, code_wt)
        self.finish()
        self.assertTrue(os.path.exists(os.path.join(api, "a.py")))

    def test_shell(self) -> None:
        up = self.code_repo("upstream")
        git(self.main, "-c", "protocol.file.allow=always", "submodule", "add", "-q", "--name", "api", up, "api")
        git(self.main, "commit", "-qm", "挂子模块")
        self.setup_main("  mode: shell\n  code_roots: [api]\n", "--code-main", "api=main")
        base = git(self.main, "rev-parse", "HEAD")
        pointer = git(self.main, "rev-parse", "HEAD:api")
        self.start("--code", "api=" + CODE_BRANCH)
        self.assertEqual(os.listdir(os.path.join(self.wt, "api")), [])  # 子模块不初始化
        sub, code_wt = os.path.join(self.main, "api"), os.path.join(self.tmp, "api-wt")
        git(sub, "worktree", "add", "-q", "-b", CODE_BRANCH, code_wt, "main")
        self.develop("api", CODE_BRANCH, code_wt)
        self.land_code(sub, code_wt)
        self.finish()  # 外壳 worktree 不加 --force 就能删

        self.assertEqual(git(self.main, "log", "--format=%h", f"{base}..{BRANCH}", "--", "api"), "")  # 需求分支不带指针
        self.assertEqual(git(self.main, "rev-parse", "HEAD:api"), pointer)
        self.save(self.main, "api")  # 合入后单独一个提交更新指针
        self.assertEqual(git(self.main, "rev-parse", "HEAD:api"), git(sub, "rev-parse", "main"))
        self.assertEqual(git(self.main, "status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
