"""测试夹具：临时 keel 项目与 keel.py 调用。"""
import json
import os
import re
import subprocess
import sys
import tempfile
from typing import Any, Callable, Optional

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEL = os.path.join(SCRIPTS, "keel.py")
# 隔离 git hook 注入的 GIT_* 环境，避免夹具误操作外层仓库
CLEAN_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
CLEAN_ENV["GIT_CONFIG_GLOBAL"] = os.devnull
CLEAN_ENV["GIT_CONFIG_NOSYSTEM"] = "1"
_CONFIG = tempfile.TemporaryDirectory()  # 不碰用户自己的 ~/.config/keel
CLEAN_ENV["XDG_CONFIG_HOME"] = _CONFIG.name
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)


# 只有空生成区、没有章节的 01 / 03：供故意写坏标记的用例
EMPTY_REGIONS = "".join(f"<!-- keel:generated begin {n} -->\n<!-- keel:generated end {n} -->\n" for n in ("entries", "cases"))


def try_git(root: str, *args: str) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(["git", "-C", root, "-c", "user.email=t@t", "-c", "user.name=t", *args],
                          capture_output=True, text=True, env=CLEAN_ENV)


def git(root: str, *args: str) -> str:
    p = try_git(root, *args)
    p.check_returncode()
    return p.stdout.strip()


def add_record(root: str, kind: str, slug: str, **fields: object) -> str:
    """登记一条 BUG 或 ADR，返回编号。"""
    base = {"bug": {"severity": "P1", "found_by": "用户反馈"}, "adr": {"why": "原因", "status": "已采纳"}}[kind]
    code, out, err = run_keel(root, "add", kind, stdin=json.dumps({"slug": slug, "title": slug, **base, **fields}))
    assert code == 0, err
    return out.strip()


# F → REQ → AC，成组写入时卡用 @ac 引用
CHAIN = ({"kind": "goal", "ref": "@f", "title": "目标", "priority": "P0"},
         {"kind": "req", "ref": "@req", "goal": "@f", "type": "非功能", "title": "够快"},
         {"kind": "ac", "ref": "@ac", "req": "@req", "subject": "系统", "response": "很快返回", "verify": "压测"})
# 收尾时从标准输入给的功能日志
LOG = {"summary": "新增注册与登录", "modules": ["auth"], "risk": "旧会话要失效一次"}


def add_card(root: str, *, refs: Optional["list[str]"] = None, **fields: Any) -> str:
    """建一张卡，返回编号。不给 refs 时连同它引用的 F → REQ → AC 一起登记。"""
    card = {"kind": "task", "title": "x", "description": "做 x", "refs": refs or ["@ac"], **fields}
    code, out, err = run_keel(root, "add", stdin=json.dumps([*(() if refs else CHAIN), card]))
    assert code == 0, err
    return out.split()[-1]


def card_record(tid: str, refs: "list[str]", **fields: Any) -> "dict[str, Any]":
    """一张合法的卡（只引用 BUG 时），供直接写盘造场景。"""
    from keellib import schema
    return {**schema.blank("task"), "id": tid, "title": "任务" + tid[2:], "description": "做", "refs": refs, "batch": tid,
            "created_at": "2026-12-23", "updated_at": "2026-12-23", **fields}


def make_guarded(tmp: str) -> str:
    """已初始化并提交、装好钩子的项目，停在 main。"""
    root = make_project(tmp)
    for args in (("init", "--main", "main"), ("git-hook", "install")):
        code, _, err = run_keel(root, *args)
        assert code == 0, err
    git(root, "add", "docs")
    git(root, "commit", "-qm", "keel init")
    return root


def dangling_merge(root: str, conflict: bool) -> str:
    """main 与 feat/x 一删一引用同一条 ADR；停在 main，等着合并 feat/x。返回被删的编号。"""
    def commit(text: str) -> None:
        if conflict:
            with open(os.path.join(root, "app.txt"), "w", encoding="utf-8") as f:
                f.write(text)
        git(root, "add", "-A")
        git(root, "commit", "-qm", "c")

    old = add_record(root, "adr", "old-way")
    commit("base")
    git(root, "checkout", "-q", "-b", "feat/x")
    add_record(root, "adr", "older-way", status="已取代", superseded_by=old)
    commit("theirs")
    git(root, "checkout", "-q", "main")
    code, _, err = run_keel(root, "rm", old)
    assert code == 0, err
    commit("ours")
    return old


def make_project(tmp: str, git_repo: bool = True, commit: bool = True) -> str:
    root = os.path.realpath(tmp)
    os.makedirs(os.path.join(root, "docs", "devdocs"))
    with open(os.path.join(SCRIPTS, "templates", "baseline.md"), encoding="utf-8") as f:
        text = _fill(f.read().replace("{title}", "测试项目"))
    with open(os.path.join(root, "docs", "devdocs", "00-baseline.md"), "w", encoding="utf-8") as f:
        f.write(text)
    if git_repo:
        git(root, "init", "-q", "-b", "main")
        if commit:
            git(root, "add", "-A")
            git(root, "commit", "-qm", "init")
    return root


def start_requirement(root: str, branch: str = "feat/x") -> None:
    """在 make_project 的项目上：main 上 init 并提交，再开需求分支、写 state/meta.json 并提交。"""
    from keellib import store
    code, _, err = run_keel(root, "init", "--main", "main")
    assert code == 0, err
    git(root, "add", "docs")
    git(root, "commit", "-q", "--allow-empty", "-m", "keel init")
    git(root, "checkout", "-q", "-b", branch)
    meta = {"schema": "keel.requirement.v1", "title": "测试需求", "branch": branch, "code": {},
            "started_at": "2026-12-23", "counters": {}}
    p = store.Project.find(root)
    with p.lock():
        store.write_atomic(p, store.STATE_META, (json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode())
    git(root, "add", "docs")
    git(root, "commit", "-qm", "req start")


def _fill(text: str) -> str:
    """骨架里带提示的章节都填上「正文」。"""
    return re.sub(r"^<[^!>\n][^>\n]*>$", "正文", text, flags=re.M)


def new_doc(root: str, kind: str, *opts: str, run: "Optional[Callable[..., tuple[int, str, str]]]" = None) -> str:
    """用真骨架新建，带提示的章节都填上「正文」；返回全文。run：换一种调用 keel 的方式。"""
    code, out, err = (run or run_keel)(root, "doc", "new", kind, *opts)
    assert code == 0, err
    path = os.path.join(root, out.strip())
    with open(path, encoding="utf-8") as f:
        text = _fill(f.read())
    text = text.replace("### 7.2 本次不包含\n", "### 7.2 本次不包含\n正文\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return text


def new_requirements(root: str) -> str:
    return new_doc(root, "requirements")


def run_keel(root: str, *args: str, stdin: Optional[str] = None) -> "tuple[int, str, str]":
    p = subprocess.run([sys.executable, KEEL, "--root", root, *args], input=stdin,
                       capture_output=True, text=True, env=CLEAN_ENV)
    return p.returncode, p.stdout, p.stderr


if __name__ == "__main__":  # 供 adapters/*/test.* 的夹具建卡：helpers.py <项目根>
    add_card(sys.argv[1])
