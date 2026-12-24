"""客户端中立的事件入口：`keel.py event pre|post|session-start`，各端 adapter 只调用它。

adapter 调用前提：项目根存在 `docs/devdocs/` 或 `skills/pipeline/scripts/health-lint.py` 之一才调用。

输出：无话可说时为空，否则一行 JSON {"action": "allow"|"block", "message": "..."}；退出码恒为 0。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from typing import TypedDict

from . import gates, records, store, tasks
from .gates import Finding
from .install import HOOKS, git_path, install_shim
from .store import Project

class Result(TypedDict):
    action: str
    message: str

# 只能人执行：state accept 与把档位放宽到 warn|off。只认命令位置上的 keel / keel.py（可带环境变量赋值、python3/bash 前缀），
# grep、commit -m 里提到不算。shortcut: 变量拼接、eval、sh -c "…" 等混淆写法拦不住，靠 /dev/tty 与 pre-commit 兜底
_HUMAN_RE = re.compile(r"(?:^|[;&|`\n]|\$\()\s*(?:\w+=\S*\s+)*(?:(?:\S*/)?(?:python3?|bash|sh)\s+)?"
                       r"(?:\S*/)?keel(?:\.py)?\s+(?:--root\s+\S+\s+)?(state\s+accept|gate\s+set\s+\S+\s+(?:warn|off))\b")
SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # keel.py 所在目录
PLUGIN_DIR = os.path.abspath(os.path.join(SCRIPTS, "..", "..", ".."))
CHECKS = os.path.join(SCRIPTS, "checks")
LEGACY = ("docs/devdocs/00-context.md", ".claude/rules/devdocs-state.md")


def normalize(paths: list[str], root: str) -> list[str]:
    out: list[str] = []
    for p in paths:
        full = os.path.join(root, p)  # 上级目录取 realpath：消掉 ..、/tmp→/private/tmp 这类别名
        rel = os.path.relpath(os.path.join(os.path.realpath(os.path.dirname(full)), os.path.basename(full)), root)
        if rel not in out:
            out.append(rel)
    return out


def _key(path: str) -> str:
    """比较用：解开符号链接（含末级），并按大小写不敏感比较（macOS 默认文件系统 State/ 与 state/ 是同一目录）。"""
    return os.path.normcase(os.path.realpath(path)).casefold()


def _check(name: str, *args: str) -> str:
    """跑 checks/ 下的脚本；出错一律当作无话可说。"""
    try:
        p = subprocess.run(["bash", os.path.join(CHECKS, name), *args], capture_output=True, text=True,
                           timeout=10)
    except Exception:  # 含 subprocess.TimeoutExpired：卡住的检查不能拖住客户端
        return ""
    return p.stdout.strip() if p.returncode == 0 else ""


def _result(block: bool, *msgs: str) -> Result | None:
    msg = "\n".join(m for m in msgs if m)
    return {"action": "block" if block else "allow", "message": msg} if block or msg else None


def pre(project: Project, kind: str, paths: list[str], command: str, client: str) -> Result | None:
    if kind == "shell":  # shell 不按路径拦（Post 兜），只拦模型代人执行的命令；不可调档
        m = _HUMAN_RE.search(command)
        if m is None:
            return None
        cmd = ".keel/bin/keel " + " ".join(m.group(1).split()) + ("" if m.group(1).startswith("state") else ' --reason "<原因>"')
        gates.log_hit(project, "human", "block", "block", client, kind, "", m.group(0))
        return _result(True, f"{store.HUMAN_ONLY} `{cmd}`")
    findings: list[Finding] = []
    for rel in paths:
        key = _key(os.path.join(project.root, rel))
        if any(key == d or key.startswith(d + os.sep) for d in map(_key, (project.state_dir, project.records_dir, project.keel_dir))):
            findings.append(Finding("K1", rel, None, "状态文件只能由 keel 写"))
    blocks, warns = gates.apply_levels(project, findings, client, kind)
    if blocks:
        return _result(True, gates.format_findings(blocks))
    return _result(False, gates.format_findings(warns))


def post(root: str, project: Project | None, kind: str, paths: list[str], client: str) -> Result | None:
    block, msg = False, ""
    if project is not None:
        findings, note = gates.collect(project, None, skip_busy=True)
        blocks, warns = gates.apply_levels(project, findings, client, kind)
        block, msg = bool(blocks), "\n".join(x for x in (gates.format_findings(blocks + warns), note) if x)
    lint = _check("skill-flag-lint", root, *paths) if kind == "edit" else ""
    return _result(block, msg, _check("devdocs-drift", root), lint)


def _legacy_line(root: str) -> str:
    """旧版产物仍在时提示一行；不删文件，用户删掉后自然不再提示。"""
    left = [p for p in LEGACY if os.path.exists(os.path.join(root, p))]
    return "旧版文件已不维护，建议删除：" + "、".join(left) if left else ""


def _hook_line(project: Project) -> str:
    """新克隆的仓没有钩子，手改台账也能提交：提示补装。"""
    d = git_path(project, "hooks") if project.guarded() else None
    if d is None:
        return ""

    def has(name: str, mark: str) -> bool:
        try:
            with open(os.path.join(d, name), encoding="utf-8", errors="replace") as f:
                return mark in f.read()
        except OSError:
            return False

    missing = [name for name, mark, _ in HOOKS if not has(name, mark)]
    if missing:
        return "运行 .keel/bin/keel git-hook install 补装 " + "、".join(missing) + " 钩子"
    return ""


def _leak_line(project: Project) -> str:
    """平台上的合并和 --no-verify 不经过本地钩子：主分支上已有需求级文件时报出来源，不自动处理。"""
    if not store.on_main_branch(project):
        return ""
    leaked = gates.requirement_files(store.head_blobs(project, (gates.DEVDOCS_PREFIX,)))
    if not leaked:
        return ""
    try:
        branch = json.loads(store.head_text(project, store.STATE_META) or "{}").get("branch")
    except (ValueError, AttributeError):
        branch = None
    lines = [f"主分支上有 {len(leaked)} 个需求级文件，来自需求分支 {branch or '未知（没有可用的 state/meta.json）'}。"
             "告诉用户，由用户决定怎么处理："]
    for rel in leaked[:gates.K8_SHOWN]:
        commit = store._git(project.root, "log", "-1", "--format=%h", "--", rel) or b""
        lines.append(f"- {rel}（提交 {commit.decode().strip()}）")
    return "\n".join(lines + (["- …"] if len(leaked) > gates.K8_SHOWN else []))


def _records_line(project: Project) -> str:
    if not project.guarded():
        return ""
    with project.lock(timeout=1.0, shared=True):  # 不读别的会话写到一半的记录
        errs = records.validate_dir(project, store.RECORDS_REL, "worktree")
    return "\n".join(["项目级记录有问题，用 .keel/bin/keel set 或 rm 改好：", *errs]) if errs else ""


def session_start(root: str, project: Project | None, client: str) -> Result | None:
    shim = progress = legacy = ""
    checks: list[str] = []
    if project is not None:
        try:
            shim = install_shim(project, PLUGIN_DIR)
        except Exception as e:  # 垫片写不了不影响 layout 提示
            log_error(project, "session-start", e, client)
        try:
            progress = tasks.progress_line(project)
        except Exception as e:
            log_error(project, "session-start", e, client)
        legacy = _legacy_line(root)
        for line in (_hook_line, _leak_line, _records_line):
            try:
                checks.append(line(project))
            except Exception as e:
                log_error(project, "session-start", e, client)
    return _result(False, shim, progress, legacy, *checks, _check("devdocs-layout", root))


def main(root: str | None, event: str, kind: str, paths: list[str], command: str, client: str) -> int:
    """任何内部错误都静默放行，能写日志就记 hook-error。"""
    project: Project | None = None
    try:
        found = Project.find(root or os.getcwd())
        base = found.root
        project = found if os.path.isdir(found.devdocs) else None  # skill 库自身：只跑不依赖台账的检查
        rels = normalize(paths, base)
        if event == "pre":
            res = pre(project, kind, rels, command, client) if project is not None else None
        elif event == "post":
            res = post(base, project, kind, rels, client)
        else:
            res = session_start(base, project, client)
        if res:
            print(json.dumps(res, ensure_ascii=False))
    except Exception as e:  # 主体绝不能让客户端崩
        log_error(project, event, e, client)
    return 0


def log_error(project: Project | None, event: str, e: BaseException, client: str) -> None:
    try:
        if project is not None:
            gates.log_hit(project, "hook-error", "-", "hook-error", client, event, "", repr(e)[:200])
    except Exception:
        pass
