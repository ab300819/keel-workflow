"""task 子命令的业务逻辑。"""
from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Callable
from typing import Any

from . import donegate, schema, store
from .common import check_task_id, dump, write_session
from .store import KeelError, Project

TASKS_REL = store.STATE_REL + "/tasks"
_ID_RE = re.compile(r"^T-(\d+)\.json$")
# CLI 选项 -> 字段；depends 与 exploration-mode 另行转换
SET_FIELDS = ("status", "profile", "depends", "milestone", "layer", "title", "batch", "due", "pending_reason",
              "ext_review_state", "skip_trace_reason", "exploration_mode", "profile_downgrade_reason", "record",
              "test_exempt_reason", "superseded_by")
SUPERSEDED_HELP = """⛔ 照它执行会复原已被删除的设计。请先读失效依据（ADR 或取代它的任务）确认当前决策，再决定：
   (a) 做新决策下的等价工作 → 用 system-design（拆任务）立新任务
   (b) 确实要复原旧行为 → 需先推翻该决策
   不提供跳过"""


def superseded_error(t: dict[str, Any]) -> str:
    return f"{t['id']} 已失效（{t['superseded_by']}）\n" + SUPERSEDED_HELP


def load_all(project: Project) -> tuple[dict[str, dict[str, Any]], list[str]]:
    tasks: dict[str, dict[str, Any]] = {}
    bad: list[str] = []
    d = os.path.join(project.root, TASKS_REL)
    for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not name.endswith(".json") or name.startswith("."):
            continue
        rel = TASKS_REL + "/" + name
        try:
            with open(os.path.join(d, name), encoding="utf-8") as f:
                t = json.load(f)
            if not isinstance(t, dict) or not isinstance(t.get("id"), str) or not schema.TASK_ID.fullmatch(t["id"]):
                raise ValueError
            if name != t["id"] + ".json":
                raise ValueError
            tasks[t["id"]] = t
        except (ValueError, OSError):
            bad.append(rel)
    return tasks, bad


def _check_milestone(project: Project, m: str | None) -> None:
    """里程碑的权威源是 01 §2.5 表；没登记就拒绝，避免任务带着无定义的 M 标签。"""
    if not m:
        return
    try:
        with open(os.path.join(project.devdocs, "01-requirements.md"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        text = ""
    if not re.search(rf"^\|\s*{re.escape(m)}\s*\|", text, re.M):
        raise KeelError(f"里程碑 {m} 未在 01-requirements.md §2.5 登记，未写入。"
                        "先用 /requirements 登记里程碑；不分段则不填 --milestone", 1)


def _save(project: Project, task: dict[str, Any], known: set[str]) -> None:
    errs = schema.validate_task(task, known)
    if errs:
        raise KeelError(f"{task['id']} 校验失败，未写入：\n" + "\n".join(errs), 1)
    store.write_atomic(project, f"{TASKS_REL}/{task['id']}.json", dump(task))


def _csv(v: str) -> list[str]:
    return [x.strip() for x in v.split(",") if x.strip()]


def add(project: Project, title: str, source: str, derived_from: str | None = None, profile: str | None = None,
        depends: str | None = None, milestone: str | None = None, layer: str | None = None,
        batch: str | None = None) -> str:
    _check_milestone(project, milestone)
    with write_session(project):
        tasks, _ = load_all(project)
        d = os.path.join(project.root, TASKS_REL)
        nums = [int(m.group(1)) for n in (os.listdir(d) if os.path.isdir(d) else []) if (m := _ID_RE.match(n))]
        tid = f"T-{max(nums, default=0) + 1}"
        extra: dict[str, Any] = {"derived_from": derived_from, "milestone": milestone, "layer": layer,
                                 "batch": batch or tid}
        if profile:
            extra["review_profile"] = profile
        if depends:
            extra["depends_on"] = list(dict.fromkeys(_csv(depends)))
        _save(project, schema.new_task(tid, title, source, **extra), set(tasks))
    return tid


def _num_key(i: str) -> tuple[int, str]:
    return (int(i[2:]), i)


def _succ(tasks: dict[str, dict[str, Any]], n: str) -> list[str]:
    return sorted({d for d in tasks[n].get("depends_on") or [] if d in tasks}, key=_num_key)


def _sccs(tasks: dict[str, dict[str, Any]]) -> list[list[str]]:
    """非平凡强连通分量（含自环），迭代版 Tarjan；成员与分量都按编号数值序。"""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on: set[str] = set()
    out: list[list[str]] = []
    for root in sorted(tasks, key=_num_key):
        if root in index:
            continue
        index[root] = low[root] = len(index)
        stack.append(root)
        on.add(root)
        work = [(root, iter(_succ(tasks, root)))]
        while work:
            v, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = len(index)
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(_succ(tasks, w))))
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        comp.append(w)
                        if w == v:
                            break
                    if len(comp) > 1 or v in _succ(tasks, v):
                        out.append(sorted(comp, key=_num_key))
    return sorted(out, key=lambda c: _num_key(c[0]))


def _cycle_through(tasks: dict[str, dict[str, Any]], start: str) -> list[str]:
    """经过 start 的最短环（首尾同号）；没有返回空表。BFS，非递归。"""
    prev: dict[str, str] = {}
    queue = [start]
    for n in queue:
        for d in _succ(tasks, n):
            if d == start:
                path = [n]
                while path[-1] != start:
                    path.append(prev[path[-1]])
                return [start] + path[-2::-1] + [start] if n != start else [start, start]
            if d not in prev:
                prev[d] = n
                queue.append(d)
    return []


def find_cycles(tasks: dict[str, dict[str, Any]], start: str | None = None) -> list[list[str]]:
    """依赖环（首尾同号）。start 给出：经过该卡的一条环；否则每个非平凡强连通分量一条代表环（不枚举全部环，指数级）。"""
    if start is not None:
        return [c] if start in tasks and (c := _cycle_through(tasks, start)) else []
    return [_cycle_through(tasks, scc[0]) for scc in _sccs(tasks)]


def cycle_report(tasks: dict[str, dict[str, Any]]) -> list[str]:
    """每个强连通分量一行：代表环 + 全部卷入的卡。"""
    return [" → ".join(_cycle_through(tasks, scc[0])) + " · 成员 " + "、".join(scc) for scc in _sccs(tasks)]


def _mutate(project: Project, tid: str, fn: Callable[[dict[str, Any]], None],
            check: Callable[[dict[str, dict[str, Any]]], None] | None = None) -> None:
    check_task_id(tid)
    with write_session(project):
        tasks, _ = load_all(project)
        if tid not in tasks:
            raise KeelError(f"任务 {tid} 不存在", 1)
        t = tasks[tid]
        fn(t)
        if check:
            check(tasks)
        _save(project, t, set(tasks))


def set_fields(project: Project, tid: str, opts: dict[str, str]) -> None:
    _check_milestone(project, opts.get("milestone"))
    def fn(t: dict[str, Any]) -> None:
        for k, v in opts.items():
            if k == "depends":
                t["depends_on"] = list(dict.fromkeys(_csv(v)))
            elif k == "profile":
                t["review_profile"] = v
            elif k == "exploration_mode":
                if v not in ("true", "false"):
                    raise KeelError("--exploration-mode 只能是 true 或 false", 2)
                t[k] = v == "true"
            else:
                t[k] = v if v != "" else None
        if opts.get("status") == "进行中" and t.get("superseded_by"):
            raise KeelError(superseded_error(t), 1)
        if "status" in opts and t["status"] in donegate.DONE_STATES:
            errs = donegate.check(project, t)
            if errs:
                raise KeelError("完成门未通过，未写入：\n" + "\n".join(errs), 1)
    def check(all_tasks: dict[str, dict[str, Any]]) -> None:
        cycles = find_cycles(all_tasks, start=tid) if "depends" in opts else []
        if cycles:
            raise KeelError("依赖成环，未写入：" + " → ".join(cycles[0]), 1)
    _mutate(project, tid, fn, check)


def commit(project: Project, tid: str, ref: str, note: str, kind: str | None = None, branch: str | None = None) -> None:
    integ = kind == donegate.INTEGRATION
    if integ != bool(branch):
        raise KeelError("--branch 只和 --kind integration 一起用，且必填", 2)
    entry = {"ref": ref, "note": note, **({"kind": kind} if kind else {}), **({"branch": branch} if branch else {})}
    repo = ref.rpartition("@")[0]

    def fn(t: dict[str, Any]) -> None:
        if integ:  # 同一个仓只保留一条合入点，再登记即替换
            t["commits"] = [c for c in t["commits"]
                            if not (c.get("kind") == donegate.INTEGRATION and c["ref"].rpartition("@")[0] == repo)]
        t["commits"].append(entry)
    _mutate(project, tid, fn)


def archive(project: Project, tid: str) -> None:
    _mutate(project, tid, lambda t: t.update(status="已归档"))


def get(project: Project, tid: str) -> str:
    check_task_id(tid)
    tasks, _ = load_all(project)
    if tid not in tasks:
        raise KeelError(f"任务 {tid} 不存在", 1)
    return dump(tasks[tid]).decode("utf-8").rstrip("\n")


def diff_ranges(project: Project, tid: str) -> list[str]:
    check_task_id(tid)
    tasks, _ = load_all(project)
    if tid not in tasks:
        raise KeelError(f"任务 {tid} 不存在", 1)
    span: dict[str, list[str]] = {}  # dict 保持仓库首次登记顺序
    for c in tasks[tid]["commits"]:
        if c.get("kind") == donegate.INTEGRATION:
            continue  # 合入点只是证据；算进范围会把同期合入的其他卡卷进审查
        repo, _, sha = c["ref"].rpartition("@")
        span.setdefault(repo, [sha, sha])[1] = sha
    if not span:
        raise KeelError(f"任务 {tid} 没有登记提交", 1)
    return [f"{r} {first}^..{last}" for r, (first, last) in span.items()]


def review_members(tasks: dict[str, dict[str, Any]], batch: str) -> list[dict[str, Any]]:
    """审查组成员：同 batch、非 move（move 卡由 movecheck 判定），含已归档，按编号数值序。"""
    return sorted((t for t in tasks.values() if t.get("batch") == batch and t.get("review_profile") != "move"),
                  key=lambda t: _num_key(t["id"]))


def groups(project: Project, status: str | None) -> list[str]:
    """每个审查组一行（全是 move 卡的组也列，成员为空）：成员数与编号、状态计数、未提交卡、是否齐备（无待开发/进行中且至少一张 review_pending）。"""
    tasks, bad = load_all(project)
    if bad:
        raise KeelError("台账有无法识别的文件，审查组会缺卡：" + "、".join(bad), 1)
    out: list[str] = []
    for b in sorted({t["batch"] for t in tasks.values() if t.get("batch")}, key=lambda b: (len(b), b)):
        ms = review_members(tasks, b)
        sts = [t.get("status") for t in ms]
        if status and status not in sts:
            continue
        counts = " / ".join(f"{s} {sts.count(s)}" for s in schema.TASK_STATUSES if s in sts) or "—"
        open_ids = [t["id"] for t in ms if t.get("status") in schema.TASK_STATUSES[:2]]
        ready = not open_ids and "review_pending" in sts
        out.append(f"{b} · 成员 {len(ms)} [{', '.join(t['id'] for t in ms)}] · {counts} · 未提交 {'、'.join(open_ids) or '—'} · ready={str(ready).lower()}")
    return out


def group_diff(project: Project, batch: str) -> str:
    """审查组材料：组内各卡登记的非 integration 提交，按 (仓目录, sha) 去重后逐个 git show。"""
    tasks, bad = load_all(project)
    if bad:
        raise KeelError("台账有无法识别的文件，审查材料会缺卡：" + "、".join(bad), 1)
    members = review_members(tasks, batch)
    if not members:
        raise KeelError(f"审查组 {batch} 没有任务", 1)
    decl = donegate.declaration(project)
    seen: set[tuple[str, str]] = set()
    out: list[str] = []
    for t in members:
        for c in t["commits"]:
            if c.get("kind") == donegate.INTEGRATION:
                continue
            repo, _, sha = c["ref"].rpartition("@")
            r = donegate._repo_dir(project, repo, sha, decl)
            if isinstance(r, str):
                raise KeelError(f"{c['ref']} {r}", 1)
            if r in seen:
                continue
            seen.add(r)
            p = donegate._git(r[0], "show", "--no-ext-diff", "--no-textconv", r[1])
            if p.returncode != 0:
                raise KeelError(f"git show {c['ref']} 失败：{p.stderr.strip()}", 1)
            out.append(f"### {repo}@{sha} {t['id']}\n{p.stdout}")
    if not out:
        raise KeelError(f"审查组 {batch} 没有登记提交", 1)
    return "\n".join(out)


# 依赖处于这些状态算解开。登记过提交的卡，完成门查过合入；免测且没登记提交的卡完成门不碰 git，不保证代码已合入
READY_DEP_STATES = ("review_pending", "已完成", "已归档")
BATCH_CHECKPOINT = "docs/devdocs/.batch-checkpoint.json"


def _ready(t: dict[str, Any], tasks: dict[str, dict[str, Any]]) -> bool:
    return t.get("status") == "待开发" and all(
        (tasks.get(d) or {}).get("status") in READY_DEP_STATES for d in t.get("depends_on") or [])


def progress_line(project: Project) -> str:
    """SessionStart 注入的一行进度；台账为唯一权威，读不全或无可报内容时返回空串。"""
    if not project.is_migrated():
        return ""
    tasks, bad = load_all(project)
    if bad or not tasks:
        return ""
    order = sorted(tasks.values(), key=lambda t: _num_key(t["id"]))

    def ids(label: str, xs: list[str]) -> str:
        return f"{label} " + "、".join(xs[:3]) + (f"，另有 {len(xs) - 3} 张" if len(xs) > 3 else "") if xs else ""

    parts = [ids(schema.TASK_STATUSES[1], [t["id"] for t in order if t.get("status") == schema.TASK_STATUSES[1]]),
             ids("可开工", [t["id"] for t in order if _ready(t, tasks)]),
             f"有批量断点 {BATCH_CHECKPOINT}" if os.path.exists(os.path.join(project.root, BATCH_CHECKPOINT)) else ""]
    parts = [x for x in parts if x]
    line = "keel 进度（台账现算，详情 .keel/bin/keel task list）：" + "；".join(parts) if parts else ""
    return line if len(line) <= 200 else line[:199] + "…"


def _load_complete(project: Project, what: str) -> dict[str, dict[str, Any]]:
    tasks, bad = load_all(project)
    if bad:
        raise KeelError(f"台账有无法识别的文件，{what}会缺卡：" + "、".join(bad), 1)
    return tasks


def cycle_lines(project: Project) -> list[str]:
    return cycle_report(_load_complete(project, "依赖环检查"))


def parse_spec(spec: str) -> list[str]:
    """`T-1~T-5,T-8` → 编号列表；只认 T 编号。"""
    out: list[str] = []
    for part in _csv(spec):
        m = re.fullmatch(r"T-(\d+)(?:~T-(\d+))?", part)
        if not m:
            raise KeelError(f"指定符 {part} 不是 T 编号：F/REQ 先换算成 T 编号（格式 T-1~T-5,T-8）", 2)
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        if hi < lo:
            raise KeelError(f"指定符 {part} 区间倒置", 2)
        out += [part] if m.group(2) is None else [f"T-{n}" for n in range(lo, hi + 1)]  # 单卡保留原写法，供精确匹配
    return out


def plan(project: Project, specs: list[str] | None) -> list[str]:
    """目标 ∪ 递归依赖中未解开的卡，按依赖拓扑排序（同层按编号序）；含环、失效卡或坏文件整体拒绝。"""
    tasks = _load_complete(project, "计划")
    key = _num_key
    open_states = (schema.TASK_STATUSES[0], schema.TASK_STATUSES[1])
    if specs:
        by_num: dict[int, list[str]] = {}
        for i in tasks:
            by_num.setdefault(int(i[2:]), []).append(i)
        targets = []
        for part in (p for spec in specs for p in _csv(spec)):
            for want in parse_spec(part):
                if "~" not in part and want in tasks:  # 单卡写法：原样 ID 精确命中优先；范围只按数值
                    targets.append(want)
                    continue
                hits = by_num.get(int(want[2:]), [])
                if not hits:
                    raise KeelError(f"{want} 不在台账", 1)
                if len(hits) > 1:
                    raise KeelError(f"指定符 {want} 有歧义，台账里有 {'、'.join(sorted(hits))}：请写完整编号", 2)
                targets += hits
        targets = list(dict.fromkeys(targets))
    else:
        targets = [i for i in sorted(tasks, key=key) if tasks[i].get("status") in open_states]
    targets = [i for i in targets if tasks[i].get("status") not in READY_DEP_STATES]
    queue: set[str] = set()
    stack = list(targets)
    while stack:
        n = stack.pop()
        if n in queue:
            continue
        queue.add(n)
        for d in tasks[n].get("depends_on") or []:
            if d not in tasks:
                raise KeelError(f"{n} 依赖的 {d} 不在台账", 1)
            if tasks[d].get("status") not in READY_DEP_STATES:
                stack.append(d)
    sub = {i: tasks[i] for i in queue}
    errs = ["依赖成环：" + ln for ln in cycle_report(sub)]
    errs += [superseded_error(tasks[i]) for i in sorted(queue, key=key) if tasks[i].get("superseded_by")]
    if errs:
        raise KeelError("\n".join(errs), 1)
    deps = {i: set(tasks[i].get("depends_on") or []) & queue for i in queue}
    indeg = {i: len(deps[i]) for i in queue}
    ordered: list[str] = []
    while indeg:
        n = min((i for i in indeg if indeg[i] == 0), key=key)
        ordered.append(n)
        del indeg[n]
        for i in indeg:
            if n in deps[i]:
                indeg[i] -= 1
    lines = []
    for i in ordered:
        mark = ["目标" if i in targets else "补入依赖"]
        if i not in targets and tasks[i].get("status") == schema.TASK_STATUSES[1]:
            mark.append("进行中依赖")
        lines.append(f"{i} · {tasks[i].get('status')} · " + " · ".join(mark))
    return lines + [f"# 共 {len(ordered)} 张"]


def list_lines(project: Project, status: str | None, fields: str | None, ready: bool = False) -> list[str]:
    tasks, bad = load_all(project)
    want = set(_csv(status)) if status else None
    cols = _csv(fields) if fields else None
    lines = []
    for t in sorted(tasks.values(), key=lambda t: _num_key(t["id"])):
        if want and t.get("status") not in want:
            continue
        if ready:
            if t.get("status") != "待开发":
                continue
            for d in t.get("depends_on") or []:
                if d not in tasks:
                    print(f"{t['id']} 依赖的 {d} 不在台账，该卡不列出", file=sys.stderr)
            if not _ready(t, tasks):
                continue
        vals = [t.get(c) for c in cols] if cols else [t["id"], t.get("status"), t.get("title")]
        lines.append(" · ".join("" if v is None else str(v) for v in vals))
    lines.append(f"# 扫描 {len(tasks) + len(bad)} 个文件，无法识别 {len(bad)} 个：" + "、".join(bad))
    return lines
