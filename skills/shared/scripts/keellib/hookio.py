"""hook 输入解析（Claude Code / Codex / OpenCode 三端形状）与 Pre/Post 判定。"""
from __future__ import annotations

import json
import os
import re
import sys
from typing import Any

from . import events
from .store import Project

_PATCH_RE = re.compile(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", re.M)
SHELL_TOOLS = ("Bash", "shell")


def _strings(payload: dict[str, Any]) -> list[str]:
    ti = payload.get("tool_input")
    vals = list(ti.values()) if isinstance(ti, dict) else [ti]
    return [x for v in vals for x in (v if isinstance(v, list) else [v]) if isinstance(x, str)]


def edited_paths(payload: dict[str, Any], root: str) -> list[str]:
    ti = payload.get("tool_input")
    ti = ti if isinstance(ti, dict) else {}
    raw = [ti[k] for k in ("file_path", "filePath", "path", "notebook_path") if isinstance(ti.get(k), str) and ti[k]][:1]
    if not raw:  # Codex apply_patch / OpenCode patchText：从补丁头取路径
        raw = [m for s in _strings(payload) for m in _PATCH_RE.findall(s)]
    return events.normalize(raw, root)


def client(payload: dict[str, Any]) -> str:
    return os.environ.get("KEEL_CLIENT") or ("codex" if payload.get("tool_name") in ("apply_patch", "shell") else "claude")


def _out(event: str, **kw: str) -> str:
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, **kw}}, ensure_ascii=False)


def _deny(reason: str) -> str:
    return _out("PreToolUse", permissionDecision="deny", permissionDecisionReason=reason)


def pre(project: Project, payload: dict[str, Any]) -> str:
    """旧 hooks/ 用（Task 7 删）：判定交给 events，再包回 Claude Code 形状。"""
    tool = str(payload.get("tool_name") or "")
    if tool in SHELL_TOOLS:
        res = events.pre(project, "shell", [], "\n".join(_strings(payload)), client(payload))
    else:
        res = events.pre(project, "edit", edited_paths(payload, project.root), "", client(payload))
    if res is None:
        return ""
    return _deny(res["message"]) if res["action"] == "block" else _out("PreToolUse", additionalContext=res["message"])


def post(project: Project, payload: dict[str, Any]) -> str:
    block, msg = events.post_gates(project, str(payload.get("tool_name") or ""), client(payload))
    if block:
        return json.dumps({"decision": "block", "reason": msg}, ensure_ascii=False)
    return _out("PostToolUse", additionalContext=msg) if msg else ""


def main(root: str | None, event: str) -> int:
    """hook 入口：任何内部错误都静默放行（第 1、3 层兜底），能写日志就记 hook-error。"""
    project = None
    try:
        project = Project.find(root or os.getcwd())
        payload = json.loads(sys.stdin.read() or "{}")
        if event == "paths":
            out = "\n".join(edited_paths(payload, project.root))
        else:
            out = pre(project, payload) if event == "pre" else post(project, payload)
        if out:
            print(out)
    except Exception as e:  # hook 层绝不能让客户端崩
        log_error(project, event, e)
    return 0


def log_error(project: Project | None, event: str, e: BaseException) -> None:
    events.log_error(project, event, e, client({}))
