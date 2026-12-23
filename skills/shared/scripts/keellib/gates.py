"""K1–K4、K6 判定、档位、命中记录与 check / gate / state accept 命令。"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import Counter, namedtuple
from typing import Any

from . import idscan, layout, store, tasks
from .common import dump, write_session
from .store import KeelError, Project

LINE_CAP = 500
SIZE_TARGET = 32 * 1024
SIZE_WARN = int(SIZE_TARGET * 0.8)
SIZE_BLOCK = int(SIZE_TARGET * 1.2)
DEVDOCS_PREFIX = "docs/devdocs/"
LEVEL_RANK = {"off": 0, "warn": 1, "block": 2}
DEFAULT_LEVELS = {"K1": "block", "K2": "block", "K3": "block", "K4": "block", "K6": "block"}
_CARRIER_RE = re.compile(r"docs/devdocs/04-dev-tasks[^/]*\.md|docs/devdocs/backlog\.md")
GATES_REL = store.STATE_REL + "/gates.json"
LOG_REL = ".keel/gate-log.jsonl"
FIX = {
    "K1": f"用 `keel task|backlog` 命令改，或人工确认。{store.HUMAN_ONLY} {store.ACCEPT_CMD}",
    "K2": store.RENDER_HINT,
    "K3": "超长内容移到 `audit/T-xxx/` 或 `backlog/<id>.md`，此处留链接",
    "K4": "历史内容走 sync 归档；活跃内容按 devdocs-layout「拆分形态」拆，主文件留索引；本文件只能改小",
    "K6": "路径先登记进 devdocs-layout 清单，或改放已登记路径；分册文件名要写进主文件并一起暂存",
}
Finding = namedtuple("Finding", "gate path line detail level", defaults=("block",))


def is_carrier(relpath: str) -> bool:
    return bool(_CARRIER_RE.fullmatch(relpath))


def line_too_long(line: str) -> bool:
    return len(line) > LINE_CAP


def check_k1k2(project: Project) -> list[Finding]:
    return [Finding("K1", v, None, "状态文件被非工具改动") if v.startswith(store.STATE_REL + "/")
            else Finding("K2", v, None, "生成区被手改") for v in store.integrity_violations(project)]


def check_k3(project: Project, relpath: str, text: str) -> list[Finding]:
    old = store.head_text(project, relpath)
    seen = Counter(old.splitlines() if old is not None else [])
    out = []
    for i, ln in enumerate(text.splitlines(), 1):
        if seen[ln] > 0:  # 与 HEAD 某行相同：未改动，按多重集合消耗
            seen[ln] -= 1
        elif line_too_long(ln):
            out.append(Finding("K3", relpath, i, f"新增或改动的行有 {len(ln)} 字符（上限 {LINE_CAP}）"))
    return out


def _blob_size(project: Project, ref: str, relpath: str) -> int | None:
    """ref（`HEAD`，或空串表示 index）里该路径的字节数；不存在为 None。"""
    out = store._git(project.root, "cat-file", "-s", f"{ref}:./{relpath}")
    return int(out) if out else None


def check_k4(project: Project, relpath: str, size: int) -> list[Finding]:
    if size <= SIZE_WARN:
        return []
    row = layout.match(layout.load_layout(), relpath[len(DEVDOCS_PREFIX):]) if relpath.startswith(DEVDOCS_PREFIX) else None
    old = _blob_size(project, "HEAD", relpath)
    grew = old is None or size > old
    blocking = size > SIZE_BLOCK and grew and (row is None or row.size_gate == "拦")  # 未登记路径按「拦」
    return [Finding("K4", relpath, None, f"文件 {size} 字节（目标 {SIZE_TARGET}，警告 {SIZE_WARN}，拦截 {SIZE_BLOCK}）",
                    "block" if blocking else "warn")]


def levels(project: Project) -> dict[str, str]:
    """K1–K4 档位表；每次检查只算一次（完整性扫描一次），不按发现条数重复。"""
    out = dict(DEFAULT_LEVELS)
    try:  # 手改过的 gates.json 不可信（可伪造 off 来静音自己的违规），退回默认档
        if not os.path.exists(os.path.join(project.root, GATES_REL)) or GATES_REL in store.integrity_violations(project):
            return out
        with open(os.path.join(project.root, GATES_REL), encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return out
    for gate in out:
        try:
            lv = cfg[gate]["level"]
        except (KeyError, TypeError):
            continue
        if lv in ("block", "warn", "off"):
            out[gate] = str(lv)
    return out


def log_hit(project: Project, gate: str, lv: str, result: str, client: str, tool: str, path: str, detail: str) -> None:
    """尽力记录：日志写不了只告警，⛔ 不得抛出——否则调用方的拦截会随 hook 出错一起放行。"""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "gate": gate, "level": lv, "result": result,
           "client": client, "tool": tool, "path": path, "detail": detail}
    try:
        project.check_links()
        os.makedirs(project.keel_dir, exist_ok=True)
        # O_NOFOLLOW：日志若是符号链接则拒绝，避免追加到项目外
        fd = os.open(os.path.join(project.root, LOG_REL), os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except (OSError, KeelError) as e:
        print(f"keel：门禁命中未能写入 {LOG_REL}（{e}），拦截照常生效", file=sys.stderr)


def apply_levels(project: Project, findings: list[Finding], client: str, tool: str) -> tuple[list[Finding], list[Finding]]:
    blocks: list[Finding] = []
    warns: list[Finding] = []
    lvs = levels(project) if findings else DEFAULT_LEVELS
    for f in findings:
        lv = min(lvs[f.gate], f.level, key=LEVEL_RANK.__getitem__)
        log_hit(project, f.gate, lv, "skip" if lv == "off" else lv, client, tool, f.path, f.detail)
        if lv == "block":
            blocks.append(f)
        elif lv == "warn":
            warns.append(f)
    return blocks, warns


def format_findings(findings: list[Finding]) -> str:
    return "\n".join(f"{f.gate} `{f.path}`{'' if f.line is None else f':{f.line}'}：{f.detail}；{FIX[f.gate]}"
                     for f in findings)


def _changed(project: Project) -> list[str]:
    """docs/devdocs 下与 HEAD 不同或未跟踪的文件（不限扩展名）；无 HEAD 时是全部文件。传目录 pathspec，避免文件多时超出参数长度上限。"""
    top = DEVDOCS_PREFIX.rstrip("/")
    if store._git(project.root, "rev-parse", "--verify", "HEAD") is None:
        base = os.path.join(project.root, top)
        return sorted(os.path.relpath(os.path.join(d, n), project.root) for d, _, ns in os.walk(base) for n in ns)
    out = store._git(project.root, "diff", "--name-only", "-z", "HEAD", "--", top) or b""
    new = store._git(project.root, "ls-files", "-z", "--others", "--exclude-standard", "--", top) or b""
    return sorted(n for n in (out + new).decode("utf-8", "replace").split("\0") if n)


def check_k6(project: Project, new_paths: list[str], staged: bool) -> list[Finding]:
    rows = layout.load_layout() if new_paths else []
    out = []
    for rel in new_paths:
        rel_dd = rel[len(DEVDOCS_PREFIX):]
        row = layout.match(rows, rel_dd)
        if row is None:
            if os.path.basename(rel).startswith("."):
                continue  # 未登记的点文件多是系统自动生成（.DS_Store 等），不拦；已登记的点文件照常走规则
            out.append(Finding("K6", rel, None, "未登记路径"))
        elif staged and row.parent:  # 读 index：工作区里补了索引但没暂存不算
            text = store.head_text(project, DEVDOCS_PREFIX + row.parent, ref="")
            if text is None or not layout.indexed(text, rel_dd):
                out.append(Finding("K6", rel, None, f"分册未进主文件索引（暂存的 {row.parent} 须含该文件名）"))
    return out


def _is_new(project: Project, rel: str) -> bool:
    return os.path.exists(os.path.join(project.root, rel)) \
        and store._git(project.root, "cat-file", "-e", f"HEAD:./{rel}") is None


def _staged_added(project: Project) -> set[str]:
    """index 里有、HEAD 里没有的路径（与工作区无关）。"""
    out = store._git(project.root, "diff", "--cached", "--name-only", "--diff-filter=A", "--no-renames", "-z") or b""
    return {p for p in out.decode("utf-8", "replace").split("\0") if p}


def run_check(project: Project, staged: bool, paths: list[str] | None, client: str = "cli", tool: str = "check") -> int:
    scope: set[str] | None = None
    if staged:
        out = store._git(project.root, "diff", "--cached", "--name-only", "-z") or b""
        scope = {p for p in out.decode("utf-8", "replace").split("\0") if p}
    elif paths:
        scope = {os.path.relpath(os.path.join(project.root, p), project.root) for p in paths}
    findings, _ = collect(project, scope, staged=staged)
    blocks, warns = apply_levels(project, findings, client, tool)
    if blocks or warns:
        print(format_findings(blocks + warns), file=sys.stderr)
    if staged and (ids := idscan.scan_added_lines(project)):
        print(idscan.format_warning(ids), file=sys.stderr)
    return 1 if blocks else 0


SKIP_K12 = "另一个 keel 进程正在写状态，本次跳过 K1/K2（K3/K4 照常检查）"


def collect(project: Project, scope: set[str] | None, skip_busy: bool = False,
            staged: bool = False) -> tuple[list[Finding], str]:
    """scope 为 None 时查全部与 HEAD 不同的载体文件和全部 K1/K2。返回（发现，附注）：
    K1/K2 在共享锁内读，避免看到别的会话写到一半的状态。1 秒内拿不到锁：skip_busy（仅 Post）跳过 K1/K2
    并在附注说明；check / pre-commit 抛 LockBusy（退出码 3），⛔ 不放行，否则占住锁就能绕过 K1/K2。"""
    files = sorted(scope) if scope is not None else _changed(project)
    findings: list[Finding] = []
    added = _staged_added(project) if staged else set()
    findings += check_k6(project, [f for f in files if f.startswith(DEVDOCS_PREFIX)
                                   and (f in added if staged else _is_new(project, f))], staged)
    for rel in files:
        k4 = rel.startswith(DEVDOCS_PREFIX) and rel.endswith(".md")
        if not (k4 or is_carrier(rel)):
            continue
        if staged:  # 读 index：部分暂存时工作区不代表将提交的内容
            blob = store._git(project.root, "show", f":./{rel}")
            if blob is None:
                continue
            data = blob
        else:
            try:
                with open(os.path.join(project.root, rel), "rb") as f:
                    data = f.read()
            except OSError:
                continue
        if is_carrier(rel):
            findings += check_k3(project, rel, data.decode("utf-8", "replace"))
        if k4:
            findings += check_k4(project, rel, len(data))
    if not project.guarded():
        return findings, ""
    try:
        with project.lock(timeout=1.0, shared=True):
            findings += [f for f in check_k1k2(project) if scope is None or f.path.split("#")[0] in scope]
    except store.LockBusy:
        if not skip_busy:
            raise
        return findings, SKIP_K12
    return findings, ""


def gate_set(project: Project, gate: str, lv: str, reason: str) -> None:
    if gate not in DEFAULT_LEVELS:
        raise KeelError(f"{gate} 不可调：只能是 K1–K4、K6（K5 不可调）", 2)
    if lv not in ("block", "warn", "off"):
        raise KeelError(f"档位 {lv!r} 不对：只能是 block|warn|off", 2)
    project.require_writable()
    old = levels(project)[gate]
    rank = {"off": 0, "warn": 1, "block": 2}
    if rank[lv] < rank[old]:  # 放宽门禁须人确认，抬高或同档不用
        cmd = f'`.keel/bin/keel gate set {gate} {lv} --reason "{reason}"`'
        if read_tty(f"将把 {gate} 由 {old} 放宽为 {lv}，原因：{reason}\n确认请输入 accept：", cmd) != "accept":
            raise KeelError("未输入 accept，档位未改动", 1)
    with write_session(project):
        try:
            with open(os.path.join(project.root, GATES_REL), encoding="utf-8") as f:
                cur: dict[str, Any] = json.load(f)
        except FileNotFoundError:
            cur = {}
        cur[gate] = {"level": lv, "reason": reason, "set_at": time.strftime("%Y-%m-%d")}
        store.write_atomic(project, GATES_REL, dump(cur))
        log_hit(project, gate, lv, "gate-set", "cli", "gate set", GATES_REL, reason)


def report(project: Project, since: str | None) -> str:
    hits: dict[str, list[tuple[str, str]]] = {}
    recs: list[Any] = []
    try:
        fd = os.open(os.path.join(project.root, LOG_REL), os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, encoding="utf-8", errors="replace") as f:
            for x in f:
                try:
                    recs.append(json.loads(x))
                except ValueError:
                    pass  # 坏行跳过
    except FileNotFoundError:
        pass
    except OSError as e:
        raise KeelError(f"打不开 {LOG_REL}：{e}", 3) from None
    for r in recs:
        try:
            if r["result"] in ("gate-set", "accept") or (since and r["ts"][:10] < since):
                continue
            hits.setdefault(r["gate"], []).append((r["path"], r["detail"]))
        except (KeyError, TypeError):
            continue
    # 未修好的同一条违规每次 Post 都会再记一行：标题数按 (path, detail) 去重，原始次数附后
    lines = [f"{g} {len(set(hs))}（共命中 {len(hs)} 次）  {' '.join(sorted({p for p, _ in hs}))}"
             for g, hs in sorted(hits.items())]
    cnt = Counter(t["derived_from"] for t in tasks.load_all(project)[0].values() if t.get("derived_from"))
    return "\n".join(lines + ["每卡派生数"] + [f"{k} {n}" for k, n in cnt.most_common(10)])


def read_tty(prompt: str, cmd: str = store.ACCEPT_CMD) -> str:
    try:
        fd = os.open("/dev/tty", os.O_RDWR)
    except OSError:
        raise KeelError(f"打不开 /dev/tty。{store.HUMAN_ONLY} {cmd}", 3) from None
    os.write(fd, prompt.encode())  # tty 不可 seek，不能用 "r+" 的 fdopen
    with open(fd, encoding="utf-8", errors="replace") as t:
        return t.readline().strip()


def _violations(project: Project) -> list[str]:
    try:
        return store.integrity_violations(project)
    except KeelError as e:  # manifest 损坏时仍允许人工重建
        return [str(e)]


def accept(project: Project) -> None:
    if not project.guarded():  # meta.json 被删时 require_writable 会要求 init，而 init 又要求先 accept
        project.require_writable()
    bad, snap = _violations(project), store._current_blobs(project)
    items = "\n".join("  " + b for b in bad) or "  （当前无违规项，将重建 manifest）"
    if read_tty(f"将把以下状态接受为当前基线：\n{items}\n确认请输入 accept：") != "accept":  # 提示期间不持锁
        raise KeelError("未输入 accept，状态未改动", 1)
    with project.lock():  # 持锁后重算，确认期间状态变了就作废
        if (_violations(project), store._current_blobs(project)) != (bad, snap):
            raise KeelError("确认期间状态又变了，请重新执行", 1)
        # 读不出的文件不登记：接受后仍判违规，须先把文件修好；手写的 backlog.md 不登记，免得被当成生成文件
        snap = {k: v for k, v in store._current_blobs(project).items() if v != store.UNREADABLE}
        try:
            man = project.manifest()
        except KeelError:
            man = {}
        if not store.backlog_guarded(project, man):
            snap.pop(store.BACKLOG_MD, None)
        project.save_manifest(snap)
        log_hit(project, "state", "-", "accept", "cli", "state accept", store.STATE_REL, ";".join(bad))
