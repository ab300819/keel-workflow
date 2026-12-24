#!/usr/bin/env python3
"""Claude Code adapter：把 hook payload 翻成 `keel.py event`，再把结果翻回 Claude Code 的输出形状。
任何错误、乱码、非零退出都静默放行。只依赖标准库，不 import skills/ 下的代码。"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# KEEL_PY：覆盖 keel.py 路径，仅测试用
KEEL_PY = os.environ.get("KEEL_PY") or os.path.join(HERE, "..", "..", "skills", "shared", "scripts", "keel.py")
EVENTS = {"pre": "PreToolUse", "post": "PostToolUse", "session-start": "SessionStart"}


def run(event):
    payload = json.loads(sys.stdin.read() or "{}")
    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    # 调用前提（接口契约）：pre / post 满足其一才调用主体；session-start 一律调用，说不说由主体定
    if event != "session-start" and not (
            os.path.isdir(os.path.join(root, "docs", "devdocs"))
            or os.path.isfile(os.path.join(root, "skills", "pipeline", "scripts", "health-lint.py"))):
        return
    cmd = [sys.executable, KEEL_PY, "--root", root, "event", event, "--client", "claude"]
    if event == "session-start":
        cmd += ["--skill-prefix", "keel:"]
    else:
        ti = payload.get("tool_input") or {}
        if payload.get("tool_name") == "Bash":
            cmd += ["--kind", "shell", "--command=" + str(ti.get("command") or "")]
        else:
            cmd += ["--kind", "edit"]
            for k in ("file_path", "notebook_path"):
                if ti.get(k):
                    cmd += ["--path=" + str(ti[k])]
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
