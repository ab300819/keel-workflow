#!/usr/bin/env python3
"""Codex adapter：把 hook payload 翻成 `keel.py event`，再把结果翻回 Codex 的输出形状。
任何错误、乱码、非零退出都静默放行。只依赖标准库，不 import skills/ 下的代码。"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# KEEL_PY：覆盖 keel.py 路径，仅测试用
KEEL_PY = os.environ.get("KEEL_PY") or os.path.join(HERE, "..", "..", "skills", "shared", "scripts", "keel.py")
EVENTS = {"pre": "PreToolUse", "post": "PostToolUse", "session-start": "SessionStart"}
PATCH_RE = re.compile(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+?)\s*$", re.M)


def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


def run(event):
    payload = json.loads(sys.stdin.read() or "{}")
    root = payload.get("cwd") or os.getcwd()
    # 调用前提（接口契约）：pre / post 满足其一才调用主体；session-start 一律调用，说不说由主体定
    if event != "session-start" and not (
            os.path.isdir(os.path.join(root, "docs", "devdocs"))
            or os.path.isfile(os.path.join(root, "skills", "pipeline", "scripts", "health-lint.py"))):
        return
    cmd = [sys.executable, KEEL_PY, "--root", root, "event", event, "--client", "codex"]
    if event == "session-start":
        cmd += ["--skill-prefix", "keel:"]
    else:
        ti = payload.get("tool_input") or {}
        if payload.get("tool_name") == "Bash":
            c = ti.get("command") or ""
            # 数组用换行连接：与旧 hookio 一致，让 bash -lc 的脚本参数落在行首命令位置
            c = "\n".join(map(str, c)) if isinstance(c, list) else str(c)
            cmd += ["--kind", "shell", "--command=" + c]
        else:
            cmd += ["--kind", "edit"]
            for s in strings(ti):
                for m in PATCH_RE.findall(s):
                    cmd += ["--path=" + m]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if p.returncode != 0 or not p.stdout.strip():
        return
    res = json.loads(p.stdout)
    action, msg = res["action"], res["message"]
    name = EVENTS[event]
    if action == "block" and event == "pre":
        out = {"hookSpecificOutput": {"hookEventName": name, "permissionDecision": "deny", "permissionDecisionReason": msg}}
    elif action == "block" and event == "post":
        out = {"decision": "block", "reason": msg}
    else:
        out = {"hookSpecificOutput": {"hookEventName": name, "additionalContext": msg}}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    try:
        run(sys.argv[1])
    except Exception:
        pass
    sys.exit(0)
