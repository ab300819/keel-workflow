"""提交时的 keel 编号提醒：只提醒，不拦。"""
from __future__ import annotations

import re

from . import store
from .store import Project

ID_RE = re.compile(r"(?<![\w-])(F|REQ|AC|US|UT|IT|E2E|T|BUG|ADR|INS|CON)-\d+[a-z]?(?![\w-])")
WARN_TAIL = "（只提醒不拦；shell 外壳仓 Commit 2 带 T 编号属规定例外，可忽略）"
_HUNK = re.compile(r"^@@ -\S+ \+(\d+)")
_SCISSORS = "------------------------ >8 ------------------------"


def scan_added_lines(project: Project) -> list[str]:
    """暂存区新增行里的编号，返回 `path:line: <编号>`；docs/ 下与 *.md 不查。"""
    out = store._git(project.root, "-c", "core.quotepath=off", "diff", "--cached", "-U0",
                     "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/")
    hits: list[str] = []
    path, lineno, in_head = "", 0, False
    for ln in (out or b"").decode("utf-8", "replace").splitlines():
        if ln.startswith("diff --git "):
            path, in_head = "", True
        elif in_head and ln.startswith("+++ "):
            path = ln[4:].rstrip("\t")  # 路径含空格时 git 会在末尾补一个 tab
            if path.startswith('"') and path.endswith('"'):
                path = path[1:-1]
            path = path[2:] if path.startswith("b/") else ""
        elif (m := _HUNK.match(ln)) is not None:
            in_head = False
            lineno = int(m.group(1))
        elif ln.startswith("+") and path:
            if not (path.startswith("docs/") or path.endswith(".md")):
                hits += [f"{path}:{lineno}: {m2.group(0)}" for m2 in ID_RE.finditer(ln[1:])]
            lineno += 1
    return hits


def configured_comment_char(project: Project) -> str:
    out = store._git(project.root, "config", "core.commentChar")
    val = out.decode("utf-8", "replace").strip() if out else ""
    return "#" if val in ("", "auto") else val


def scan_message(text: str, comment_char: str = "#") -> list[str]:
    hits: list[str] = []
    for n, ln in enumerate(text.splitlines(), 1):
        if ln == f"{comment_char} {_SCISSORS}":  # git commit -v 的剪切线：其后是 diff，不是提交信息
            break
        if not ln.startswith(comment_char):
            hits += [f"提交信息第 {n} 行: {m.group(0)}" for m in ID_RE.finditer(ln)]
    return hits


def format_warning(hits: list[str]) -> str:
    return "keel：发现 keel 编号，代码与提交信息里不应带私有编号：\n" + "\n".join(hits) + "\n" + WARN_TAIL
