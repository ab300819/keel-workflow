#!/usr/bin/env python3
"""agy adapter：把 agy hook payload 翻成 `keel.py event`，再把结果翻回 agy 的输出形状。
agy 对未知键会作废整份输出：只输出约定形状或 {}。任何错误一律输出 {} 并 exit 0。只依赖标准库。"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# KEEL_PY：覆盖 keel.py 路径，仅测试用
KEEL_PY = os.environ.get("KEEL_PY") or os.path.join(
    os.environ.get("PLUGIN_ROOT") or HERE, "skills", "shared", "scripts", "keel.py")


def run(event):
    payload = json.loads(sys.stdin.read() or "{}")
    root = payload.get("cwd")
    if not root:  # agy 的进程 cwd 是插件目录，不能当项目根
        return {}
    # 调用前提（接口契约）：pre / post 满足其一才调用主体；session-start 一律调用，说不说由主体定
    if event != "session-start" and not (
            os.path.isdir(os.path.join(root, "docs", "devdocs"))
            or os.path.isfile(os.path.join(root, "skills", "pipeline", "scripts", "health-lint.py"))):
        return {}
    cmd = [sys.executable, KEEL_PY, "--root", root, "event", event, "--client", "agy"]
    if event != "session-start":
        tc = payload.get("toolCall") or {}
        args = tc.get("args") or {}
        if tc.get("name") == "run_command":
            cmd += ["--kind", "shell", "--command=" + str(args.get("CommandLine") or "")]
        else:
            cmd += ["--kind", "edit"]
            if args.get("Path"):
                cmd += ["--path=" + str(args["Path"])]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if p.returncode != 0 or not p.stdout.strip():
        return {}
    res = json.loads(p.stdout)
    action, msg = res["action"], res["message"]
    if event == "pre":
        return {"decision": "deny", "reason": msg} if action == "block" else {}
    if event == "post":
        r = payload.get("result")
        return {"overwriteResult": (r if isinstance(r, str) else "") + "\n\n" + msg} if msg else {}
    return {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]} if msg else {}


if __name__ == "__main__":
    try:
        out = run(sys.argv[1])
    except Exception:
        out = {}
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)
