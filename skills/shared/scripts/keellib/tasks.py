"""task 子命令的业务逻辑。"""
from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Callable
from datetime import date
from typing import Any

from . import donegate, records, schema, store
from .common import check_task_id, dump, write_session
from .store import KeelError, Project

TASKS_REL = store.STATE_REL + "/tasks"
SUPERSEDED_HELP = """⛔ 照它执行会复原已被删除的设计。请先读失效依据（ADR 或取代它的任务）确认当前决策，再决定：
   (a) 做新决策下的等价工作 → 用 system-design（拆任务）立新任务
   (b) 确实要复原旧行为 → 需先推翻该决策
   不提供跳过"""


def superseded_error(t: dict[str, Any]) -> str:
    return f"{t['id']} 已失效（{t['superseded_by']}）\n" + SUPERSEDED_HELP


def load_all(project: Project) -> tuple[dict[str, dict[str, Any]], list[str]]:
    return records.load(project, "task")


def goal_of(project: Project, t: dict[str, Any]) -> str | None:
    """卡所属的 F，由 refs 里的 AC 推出；只引用 BUG 时没有。"""
    return next(iter(schema.task_goals(t, lambda r: records.find(project, r))), None)


def _save(project: Project, task: dict[str, Any], cards: dict[str, dict[str, Any]], bugs: list[str]) -> None:
    """bugs：要跟着重算修复提交的 BUG。先写它们、最后写卡：中途失败时卡没变，原样重跑就能补齐。"""
    def known(r: str) -> dict[str, Any] | None:
        return cards.get(r) or records.find(project, r)

    task.update(batch=schema.task_batch(task, known), updated_at=date.today().isoformat())
    errs = schema.validate("task", task, known)
    if errs:
        raise KeelError(f"{task['id']} 校验失败，未写入：\n" + "\n".join(errs), 1)
    sync_fix_commits(project, bugs, cards)
    store.write_atomic(project, f"{TASKS_REL}/{task['id']}.json", dump(task))


def _csv(v: str) -> list[str]:
    return [x.strip() for x in v.split(",") if x.strip()]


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
    with write_session(project, requirement=True):
        tasks, _ = load_all(project)
        if tid not in tasks:
            raise KeelError(f"任务 {tid} 不存在", 1)
        t = tasks[tid]
        was = t["status"]
        fn(t)
        if check:
            check(tasks)
        _save(project, t, tasks, t["refs"] if "已完成" in (was, t["status"]) else [])


def sync_fix_commits(project: Project, refs: list[str], tasks: dict[str, dict[str, Any]]) -> None:
    """重算 refs 里各个 BUG 的修复提交：主分支上已有的（以前的需求留下的），加 tasks 里引用它的已完成的卡登记的。
    主分支引用一个都没有时读不到以前的，以记录里现有的为底。调用方须在 write_session 里。"""
    main = store.main_refs(project, store.main_branch(project))
    for rid in dict.fromkeys(refs):
        bug = records.find(project, rid) if rid.startswith("BUG-") else None
        if bug is None:  # 不是 BUG；或原来的引用本就悬空，这次正是来改掉它
            continue
        rel = f"{records._dir_rel(records._kind_of(rid))}/{rid}.json"
        before = [c for ref in main for c in json.loads(store.head_text(project, rel, ref) or "{}").get("fix_commits", [])
                  ] if main else bug["fix_commits"]
        now = [c["ref"] for i in sorted(tasks, key=_num_key) if tasks[i]["status"] == "已完成" and rid in tasks[i]["refs"]
               for c in tasks[i]["commits"]]
        want = list(dict.fromkeys([*before, *now]))
        if want != bug["fix_commits"]:
            records.set_tool_field(project, rid, "fix_commits", want)


GATE_FIELDS = {"profile", "ext_review_state", "exploration_mode", "test_exempt_reason", "record"}


def set_fields(project: Project, tid: str, opts: dict[str, str]) -> None:
    if rec := opts.get("record"):
        full = donegate.audit_path(project, rec)
        if full is None:
            raise KeelError(f"--record {rec!r} 不对，未写入：写成 docs/devdocs/audit/<id>/，从项目根算起", 1)
        # 04 的链接按前缀换算，只存一种写法
        opts = {**opts, "record": os.path.relpath(full, project.root) + ("/" if rec.endswith("/") else "")}
    def fn(t: dict[str, Any]) -> None:
        for k, v in opts.items():
            if k == "depends":
                t["depends_on"] = list(dict.fromkeys(_csv(v)))
            elif k == "exploration_mode":
                if v not in ("true", "false"):
                    raise KeelError("--exploration-mode 只能是 true 或 false", 2)
                t[k] = v == "true"
            else:
                t[schema.TASK_SET[k]] = v if v != "" else None
        if opts.get("status") == "进行中" and t.get("superseded_by"):
            raise KeelError(superseded_error(t), 1)
        # 做完之后改完成门看的字段，也要重新过门
        if (t["status"] in donegate.DONE_STATES if "status" in opts else t["status"] == "已完成" and opts.keys() & GATE_FIELDS):
            errs = donegate.check(project, t)
            if errs:
                raise KeelError("完成门未通过，未写入：\n" + "\n".join(errs), 1)
    def check(all_tasks: dict[str, dict[str, Any]]) -> None:
        cycles = find_cycles(all_tasks, start=tid) if "depends" in opts else []
        if cycles:
            raise KeelError("依赖成环，未写入：" + " → ".join(cycles[0]), 1)
        if opts.get("status") == CANCELLED:  # 接手的卡要还没审完，代码才会经过审查
            left = donegate.leftover(project, [all_tasks[tid]], [t for t in all_tasks.values() if t["status"] not in (CANCELLED, "已完成")])
            if left:
                raise KeelError("未取消：\n" + "\n".join(left), 1)
    _mutate(project, tid, fn, check)


def commit(project: Project, tid: str, ref: str, note: str, kind: str | None = None) -> None:
    entry = {"ref": ref, "note": note, **({"kind": kind} if kind else {})}

    def fn(t: dict[str, Any]) -> None:
        t["commits"].append(entry)
        full = donegate.resolver(project)
        if t["status"] == "已完成" and (new := full(ref)) and (
                by := [c["id"] for c in load_all(project)[0].values() if c["status"] == CANCELLED
                       and new in [full(x["ref"]) for x in c["commits"]]]):
            raise KeelError(f"{ref} 是已取消的 {'、'.join(by)} 留下的，还没审查过：先 task set {tid} --status 进行中，登记后重新审查", 1)
        if t["status"] == "已完成" and (errs := donegate.check(project, t)):
            raise KeelError("卡已完成，加上这个提交后完成门不通过，未登记：\n" + "\n".join(errs)
                            + f"\n要登记多个提交时，先 task set {tid} --status 进行中，登记齐后再转已完成", 1)
    _mutate(project, tid, fn)


def precheck(project: Project, tests: list[str], codes: list[str]) -> None:
    """执行者交卡前自查，提交在当前仓里找；不读台账，不写文件。"""
    def resolve(rev: str) -> str:
        p = donegate._git(project.root, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")
        if p.returncode != 0:
            raise KeelError(f"{rev} 在 {project.root} 里解析不到：核对提交，并在代码所在的仓里执行", 2)
        return p.stdout.strip()
    # shortcut: 单独的代码仓里读不到项目配置，主分支按仓推断；交卡后完成门按配置再查一次
    main = store.main_branch(project) if project.is_managed() else store._default_main(project)
    errs = donegate.precheck(project.root, [resolve(x) for x in tests], [resolve(x) for x in codes], main)
    if errs:
        raise KeelError("预检未通过：\n" + "\n".join(errs), 1)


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
        repo, _, sha = c["ref"].rpartition("@")
        span.setdefault(repo, [sha, sha])[1] = sha
    if not span:
        raise KeelError(f"任务 {tid} 没有登记提交", 1)
    return [f"{r} {first}^..{last}" for r, (first, last) in span.items()]


def review_members(tasks: dict[str, dict[str, Any]], batch: str) -> list[dict[str, Any]]:
    """审查组成员：同 batch、非 move（move 卡由 movecheck 判定），含已取消，按编号数值序。"""
    return sorted((t for t in tasks.values() if t.get("batch") == batch and t.get("review_profile") != "move"),
                  key=lambda t: _num_key(t["id"]))


def groups(project: Project, status: str | None) -> list[str]:
    """每个审查组一行（全是 move 卡的组也列，成员为空）：成员数与编号、状态计数、未提交卡、是否齐备（无待开发/进行中、没有未了结的修复卡，且至少一张 review_pending）。"""
    tasks, bad = load_all(project)
    if bad:
        raise KeelError("台账有无法识别的文件，审查组会缺卡：" + "、".join(bad), 1)
    out: list[str] = []
    repairs: dict[str, list[str]] = {}  # 只引用 BUG 的修复卡自成一组，沿 derived_from 往上的各组都要等它了结
    for t in sorted(tasks.values(), key=lambda t: _num_key(t["id"])):
        if t.get("status") in ("已完成", CANCELLED):
            continue
        cur, seen = t, {t["id"]}
        while all(r.startswith("BUG-") for r in cur["refs"]):
            src = tasks.get(cur.get("derived_from") or "")
            if src is None or src["id"] in seen:
                break
            seen.add(src["id"])
            repairs.setdefault(src["batch"], []).append(t["id"])
            cur = src
    for b in sorted({t["batch"] for t in tasks.values() if t.get("batch")}, key=lambda b: (len(b), b)):
        ms = review_members(tasks, b)
        sts = [t.get("status") for t in ms]
        if status and status not in sts:
            continue
        counts = " / ".join(f"{s} {sts.count(s)}" for s in schema.TASK_STATUSES if s in sts) or "—"
        open_ids = [t["id"] for t in ms if t.get("status") in schema.TASK_STATUSES[:2]]
        waiting = repairs.get(b, [])
        ready = not open_ids and not waiting and "review_pending" in sts
        wait = f" · 等修复卡 {'、'.join(waiting)}" if waiting else ""
        out.append(f"{b} · 成员 {len(ms)} [{', '.join(t['id'] for t in ms)}] · {counts} · 未提交 {'、'.join(open_ids) or '—'}{wait} · ready={str(ready).lower()}")
    return out


def group_diff(project: Project, batch: str) -> str:
    """审查组材料：组内各卡登记的提交，按 (仓目录, sha) 去重后逐个 git show。"""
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
            repo, _, sha = c["ref"].rpartition("@")
            r = donegate._repo_dir(project, repo, sha, decl)
            if isinstance(r, str):
                if t.get("status") == CANCELLED:
                    out.append(f"# 跳过 {c['ref']} {t['id']}：卡已取消，提交解析不到\n")
                    continue
                raise KeelError(f"{c['ref']} {r}。{donegate.STALE_SHA_RECOVERY}", 1)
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
READY_DEP_STATES = ("review_pending", "已完成")
CANCELLED = "已取消"
BATCH_CHECKPOINT = "docs/devdocs/.batch-checkpoint.json"


def _ready(t: dict[str, Any], tasks: dict[str, dict[str, Any]]) -> bool:
    return t.get("status") == "待开发" and all(
        (tasks.get(d) or {}).get("status") in READY_DEP_STATES for d in t.get("depends_on") or [])


def _checkpoint(project: Project, tasks: dict[str, dict[str, Any]]) -> str:
    try:
        with open(os.path.join(project.root, BATCH_CHECKPOINT), encoding="utf-8") as f:
            targets = parse_spec(str(json.load(f)["targets"]))
    except FileNotFoundError:
        return ""
    except (OSError, ValueError, KeyError, TypeError, KeelError):
        targets = []  # 读不出就只报有断点
    nums = {int(i[2:]) for i in targets}  # 断点里写 T-1，台账里可能是 T-001
    cards = {i: t for i, t in tasks.items() if int(i[2:]) in nums}
    if targets and nums == {int(i[2:]) for i in cards} and all(t.get("status") in ("已完成", CANCELLED) for t in cards.values()):
        return f"上一批的卡已做完，{BATCH_CHECKPOINT} 还在：只剩段末验收和收尾，它的授权不用于新的一批"
    return f"有批量断点 {BATCH_CHECKPOINT}"


def progress_parts(project: Project, limit: int) -> list[str]:
    """进行中、可开工、批量断点，每类最多列 limit 张；台账读不全时为空。"""
    if not project.is_managed():
        return []
    tasks, bad = load_all(project)
    if bad or not tasks:
        return []
    order = sorted(tasks.values(), key=lambda t: _num_key(t["id"]))

    def ids(label: str, xs: list[str]) -> str:
        return f"{label} " + "、".join(xs[:limit]) + (f"，另有 {len(xs) - limit} 张" if len(xs) > limit else "") if xs else ""

    parts = [ids(schema.TASK_STATUSES[1], [t["id"] for t in order if t.get("status") == schema.TASK_STATUSES[1]]),
             ids("可开工", [t["id"] for t in order if _ready(t, tasks)]),
             _checkpoint(project, tasks)]
    return [x for x in parts if x]


def progress_line(project: Project) -> str:
    """SessionStart 注入的一行进度；台账为唯一权威，读不全或无可报内容时返回空串。"""
    parts = progress_parts(project, 3)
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
    targets = [i for i in targets if tasks[i].get("status") not in (*READY_DEP_STATES, CANCELLED)]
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
            if tasks[d].get("status") == CANCELLED:
                raise KeelError(f"{n} 依赖的 {d} 已取消：用 task set {n} --depends 改掉依赖，或把 {n} 也取消", 1)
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
    if unknown := [c for c in cols or [] if c not in schema.FIELDS["task"]]:
        raise KeelError(f"--fields 里没有这些字段：{'、'.join(unknown)}；字段见 `keel schema task`", 2)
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
                elif tasks[d].get("status") == CANCELLED:
                    print(f"{t['id']} 依赖的 {d} 已取消，该卡不列出", file=sys.stderr)
            if not _ready(t, tasks):
                continue
        vals = [t.get(c) for c in cols] if cols else [t["id"], t.get("status"), t.get("title")]
        lines.append(" · ".join("" if v is None else str(v) for v in vals))
    lines.append(f"# 扫描 {len(tasks) + len(bad)} 个文件，无法识别 {len(bad)} 个：" + "、".join(bad))
    return lines
