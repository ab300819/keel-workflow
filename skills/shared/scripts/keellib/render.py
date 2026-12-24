"""由记录生成视图：01、03 和验收、重构报告的生成区，整份 04，它们的分页，以及 .keel/views/ 下的项目级汇总。"""
from __future__ import annotations

import os
import re
import sys
import time
from collections import Counter
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

from . import ids, layout, schema, store, trace
from .store import KeelError, Project

Rec = dict[str, Any]
Recs = dict[str, dict[str, Rec]]            # 类型 -> 编号 -> 记录
Unit = tuple[Rec, list[Rec]]                # REQ 与归在它下面的条目；分页时不再往下拆
_KINDS = ("goal", "milestone", "req", "ac", "question", "case", "task", "bug")
VIEWS_REL = ".keel/views"
PLACEHOLDER = "（由工具生成）"  # 骨架里生成区的占位
KEPT = "生成内容被手改过，重新生成前的原文件存在 {}"

# 已转义的字符、成对的行内代码原样保留，落单的反引号和 HTML 标签开头要转义
_INLINE = re.compile(r"\\.|(`+)(?!`).+?(?<!`)\1(?!`)|`|<(?=[A-Za-z/!?])")


def _md(v: Any) -> str:
    """用户内容放进正文：单行，不会开出代码跨度、HTML 或 keel 标记。"""
    s = _INLINE.sub(lambda m: {"`": "\\`", "<": "&lt;"}.get(m[0], m[0]), " ".join(str(v).split()))
    return s.replace("<!--", "&lt;!--")


def _cell(v: Any) -> str:
    text = "、".join(map(_md, v)) if isinstance(v, list) else _md(v) if v else ""
    return re.sub(r"(\\*)\|", lambda m: m[1] * 2 + "\\|", text) or "—"  # 竖线前的反斜杠翻倍，否则会抵消转义


def _table(head: list[str], rows: list[list[Any]]) -> str:
    """列名和单元格里的 str、list 由这里转义；已拼好的 Markdown 用 _Raw 包起来。"""
    lines = [[_cell(c) for c in head], ["---"] * len(head), *([c if isinstance(c, _Raw) else _cell(c) for c in r] for r in rows)]
    return "\n".join(f"|{'|'.join(r)}|" if n == 1 else f"| {' | '.join(r)} |" for n, r in enumerate(lines))


class _Raw(str):
    pass


def _wrap(name: str, *parts: str) -> str:
    body = "\n\n".join(p for p in parts if p)
    return f"<!-- keel:generated begin {name} — 由 keel render 生成，勿手改 -->\n{body}\n<!-- keel:generated end {name} -->"


def _size(text: str) -> int:
    return len(text.encode("utf-8"))


# ---- 关系 ----

def _known(recs: Recs, rid: str) -> Rec | None:
    k = ids.kind_of(rid)
    return recs.get(k.kind, {}).get(rid) if k else None


def _uncovered(recs: Recs, gaps: dict[str, list[str]]) -> str:
    brief = trace.all_acs(recs, gaps)
    by_id: dict[str, list[str]] = {}
    for what, found in gaps.items():
        for rid in found if what not in brief else ():
            by_id.setdefault(rid, []).append(what)
    return "未覆盖：" + ("；".join([*(f"{text} {what}" for what, text in brief.items()),
                                 *(f"{rid} {'、'.join(whats)}" for rid, whats in by_id.items())]) or "无")


def _goal_status(cards: list[Rec]) -> str:
    """已取消的卡不参与：做了的都完成就是已完成，全取消了等于没有卡。"""
    left = [t.get("status") for t in cards if t.get("status") != "已取消"]
    return "待开发" if not left else "已完成" if set(left) == {"已完成"} else "进行中"


# ---- 分页 ----

def _paged(main: str, goal: Rec, units: list[Unit], page: Callable[[Rec, list[Unit]], str]) -> dict[str, str]:
    """一个 F 的各页：放不下就从下一条 REQ 起续页。"""
    def text(group: list[Unit]) -> str:
        return page(goal, group) + "\n"

    chunks: list[list[Unit]] = []
    for u in units:
        if chunks and _size(text([*chunks[-1], u])) <= layout.SIZE_TARGET:
            chunks[-1].append(u)
        else:
            chunks.append([u])
    return {f"{main[:-3]}-{goal['id']}{f'-{n}' if n > 1 else ''}.md": text(c) for n, c in enumerate(chunks, 1)}


def _index_line(goal: Rec, pages: dict[str, str], note: str = "") -> str:
    links = "、".join(f"[{n}]({n})" for n in map(os.path.basename, pages)) or "还没有内容"
    return f"- {goal['id']} {_md(goal.get('title'))}{note}：{links}"


def _view(main: str, recs: Recs, units: dict[str, list[Unit]], whole: str, page: Callable[[Rec, list[Unit]], str],
          split: Callable[[str], str], note: Callable[[str], str] = lambda g: "") -> dict[str, str]:
    """whole 不超目标就用它，否则按 F 拆页，主文件换成 split(索引)。只看生成的内容，同样的记录总得到同样的结果。"""
    if _size(whole) <= layout.SIZE_TARGET:
        return {main: whole}
    out = {main: ""}
    index = []
    for gid, goal in recs["goal"].items():
        pages = _paged(main, goal, units.get(gid, []), page)
        out.update(pages)
        index.append(_index_line(goal, pages, note(gid)))
    out[main] = split("\n".join(index) or "无")
    return out


# ---- 01 ----

def _ac_line(ac: Rec) -> str:
    tier = f"（{ac['tier']}{'：' + _md(ac['manual_reason']) if ac.get('manual_reason') else ''}）" if ac.get("tier") else ""
    return f"- **{ac['id']}** {_md(schema.ac_sentence(ac)).rstrip('。')}。验证：{_md(ac.get('verify'))}{tier}"


def _rule(r: Rec) -> str:
    head = f"**规则「{_md(r['name'])}」**："
    return head + _md(r["text"]) if "text" in r else head + "\n\n" + _table(r["columns"], r["rows"])


def _req_block(req: Rec, acs: list[Rec]) -> str:
    functional = req.get("type") == "功能"
    facts = [("执行者", req.get("actor"), functional), ("触发", req.get("trigger"), False),
             ("前置条件", req.get("preconditions"), False), ("不包含", req.get("non_goal"), functional)]
    steps = []
    for n, s in enumerate(req.get("steps") or [], 1):
        num = f"{n}. "
        steps += [num + _md(s["text"]), *(" " * len(num) + _ac_line(a) for a in acs if a.get("at") == s["key"])]
    return "\n\n".join(x for x in (
        f"### {req['id']} {_md(req.get('title'))}（{req.get('type')}，{req.get('goal')}）",
        "\n".join(f"- **{k}**：{_md(v) if v else '—'}" for k, v, always in facts if v or always),
        "\n".join(steps),
        "\n".join(_ac_line(a) for a in acs if not a.get("at")),
        *map(_rule, req.get("rules") or [])) if x)


def _requirements(recs: Recs) -> dict[str, str]:
    goal_cards: dict[str, list[Rec]] = {}
    for t in recs["task"].values():
        for g in schema.task_goals(t, lambda r: _known(recs, r)):
            goal_cards.setdefault(g, []).append(t)
    acs: dict[str, list[Rec]] = {}
    for a in recs["ac"].values():
        acs.setdefault(str(a.get("req")), []).append(a)
    units: dict[str, list[Unit]] = {}
    for r in recs["req"].values():
        units.setdefault(str(r.get("goal")), []).append((r, acs.get(r["id"], [])))
    cases, cards = trace.users(recs, "case", "acs"), trace.users(recs, "task", "refs")

    def rows(goal: str, group: list[Unit]) -> list[list[Any]]:
        return [[goal, r["id"], a.get("id"), cases.get(a.get("id", "")), cards.get(a.get("id", ""))]
                for r, own in group for a in own or [{}]] or [[goal, None, None, None, None]]

    def traced_table(found: list[list[Any]]) -> str:
        return "## 5. 追溯\n\n" + _table(["F", "REQ", "AC", "用例", "任务"], found)

    def page(goal: Rec, group: list[Unit]) -> str:
        return _wrap("entries", f"# {goal['id']} {_md(goal.get('title'))}", "## 3. 需求与验收标准",
                     *(_req_block(r, own) for r, own in group), traced_table(rows(goal["id"], group)))

    def main(reqs: str, traced: str) -> str:
        goals = [[g["id"], g.get("title"), g.get("why") or "待补", g.get("priority"), g.get("milestone"),
                  _goal_status(goal_cards.get(g["id"], []))] for g in recs["goal"].values()]
        stones = [[m["id"], m.get("goal"), m.get("acceptance")] for m in recs["milestone"].values()]
        asked = [[q["id"], q.get("status"), q.get("question"), q.get("refs"), q.get("where"), q.get("handling"),
                  q.get("impact"), q.get("owner"), q.get("answer")] for q in recs["question"].values()]
        return _wrap(
            "entries",
            "## 2. 目标清单", _table(["编号", "目标", "为什么做", "优先级", "里程碑", "状态"], goals) if goals else "无",
            "## 2.5 里程碑", _table(["里程碑", "目标", "验收"], stones) if stones else "无",
            "## 3. 需求与验收标准", reqs,
            "## 4. 待确认", _table(["编号", "状态", "问题", "涉及", "冲突或缺口", "没定之前", "影响", "负责人", "结论"], asked) if asked else "无",
            traced, _uncovered(recs, trace.gaps_of(recs)))

    whole = main("\n\n".join(_req_block(r, acs.get(r["id"], [])) for r in recs["req"].values()) or "无",
                 traced_table([row for g in recs["goal"] for row in rows(g, units.get(g, []))]) if recs["goal"] else "## 5. 追溯")
    return _view(store.REQS_MD, recs, units, whole, page, lambda index: main(index, "## 5. 追溯\n\n追溯表在各 F 的分页里。"))


# ---- 03、04 ----

def _by_goal(recs: Recs, kind: str, field: str) -> tuple[dict[str, list[Unit]], list[Rec]]:
    """按条目引用的第一条 AC 归到它的 REQ 与 F；推不出 F 的（只引用 BUG 的卡）单独返回。"""
    by_req: dict[str, list[Rec]] = {}
    rest = []
    for rec in recs[kind].values():
        ac = next((a for x in rec.get(field) or [] if (a := recs["ac"].get(x))), {})
        if ac.get("req") in recs["req"]:
            by_req.setdefault(ac["req"], []).append(rec)
        else:
            rest.append(rec)
    out: dict[str, list[Unit]] = {}
    for rid, req in recs["req"].items():
        if rid in by_req:
            out.setdefault(str(req.get("goal")), []).append((req, by_req[rid]))
    return out, rest


def _cases(recs: Recs) -> dict[str, str]:
    units, _ = _by_goal(recs, "case", "acs")

    def block(req: Rec, own: list[Rec]) -> str:
        return f"### {req['id']} {_md(req.get('title'))}（{req.get('goal')}）\n\n" + _table(
            ["编号", "层级", "AC", "场景", "输入", "预期", "优先级", "实现位置"],
            [[c["id"], c.get("level"), c.get("acs"), c.get("scenario"), c.get("input"), c.get("expected"),
              c.get("priority"), c.get("impl")] for c in own])

    def page(goal: Rec, group: list[Unit]) -> str:
        return _wrap("cases", f"# {goal['id']} {_md(goal.get('title'))}", *(block(*u) for u in group))

    def main(body: str) -> str:
        gaps = trace.gaps_of(recs)
        return _wrap("cases", "## 用例", body, _uncovered(recs, {k: gaps[k] for k in ("没有用例", "没有填实现位置")}))

    whole = main("\n\n".join(block(*u) for g in recs["goal"] for u in units.get(g, [])) or "无")
    return _view(store.CASES_MD, recs, units, whole, page, main)


def _code(path: str) -> str:
    return _md(path) if "`" in path or "<!--" in path else f"`{path}`"


def _record_link(record: str) -> _Raw:
    target = re.sub(r"[\s()<>|`\\]", lambda m: quote(m[0]), record.removeprefix("docs/devdocs/"))
    return _Raw(f"[记录]({target})")


def _card_table(recs: Recs, cards: list[Rec]) -> str:
    rows: list[list[Any]] = []
    for t in cards:
        goal = next(iter(schema.task_goals(t, lambda r: _known(recs, r))), "")
        title = f"⚠️ 已失效（{t['superseded_by']}） {t.get('title')}" if t.get("superseded_by") else t.get("title")
        rows.append([t["id"], title, t.get("status"), t.get("review_profile"), t.get("depends_on"),
                     recs["goal"].get(goal, {}).get("milestone"), _record_link(t["record"]) if t.get("record") else None])
    return _table(["编号", "标题", "状态", "profile", "依赖", "里程碑", "记录"], rows)


def _card_block(recs: Recs, t: Rec) -> str:
    accept = []
    for rid in t.get("refs") or []:
        rec = _known(recs, rid) or {"id": rid}
        accept.append("  " + (_ac_line(rec) if "response" in rec else f"- **{rid}** {_md(rec.get('title') or '')}".rstrip()))
    facts = [("描述", _md(t.get("description"))), ("验收标准", "\n" + "\n".join(accept)),
             ("涉及文件", "、".join(map(_code, t.get("files") or []))),
             *((name, _md(t[f])) for name, f in (("设计依据", "design_ref"), ("测试方法", "test_notes"), ("审查要点", "review_focus"),
                                                 ("派生自", "derived_from"), ("取消原因", "cancel_reason")) if t.get(f))]
    steps = "\n".join(f"{n}. {_md(s)}" for n, s in enumerate(t.get("steps") or [], 1))
    return "\n\n".join(x for x in (f"## {t['id']} {_md(t.get('title'))}", "\n".join(f"- **{k}**：{v}" for k, v in facts if v),
                                   "执行步骤：\n\n" + steps if steps else "") if x)


def _tasks(recs: Recs) -> dict[str, str]:
    if not recs["task"]:
        return {}
    units, loose = _by_goal(recs, "task", "refs")

    def body(cards: list[Rec]) -> list[str]:
        return [_card_table(recs, cards), *(_card_block(recs, t) for t in cards)] if cards else []

    def page(goal: Rec, group: list[Unit]) -> str:
        return _wrap("tasks", f"# {goal['id']} {_md(goal.get('title'))}", *body([t for _, own in group for t in own]))

    def note(gid: str) -> str:
        n = Counter(t.get("status") for _, own in units.get(gid, []) for t in own)
        return "（" + "、".join(f"{s} {n[s]}" for s in schema.TASK_STATUSES if n[s]) + "）" if n else ""

    return _view(store.TASKS_MD, recs, units, _wrap("tasks", "# 开发任务", *body(list(recs["task"].values()))) + "\n", page,
                 lambda index: _wrap("tasks", "# 开发任务", index, *body(loose)) + "\n", note)


# ---- 报告 ----

def _counts(recs: list[Rec], field: str, order: tuple[str, ...]) -> str:
    n = Counter(r.get(field) for r in recs)
    parts = "、".join(f"{v} {n[v]}" for v in order if n[v])
    return f"{len(recs)}（{parts}）" if parts else str(len(recs))


def _metrics(recs: Recs) -> str:
    """各报告共用；缺口与 keel trace、依赖环与 task list --cycles 是同一份计算。"""
    from . import tasks  # 延迟导入：它经 common 依赖本模块

    gaps = trace.gaps_of(recs)
    acs = list(recs["ac"].values())
    behavior = sum(not a.get("tier") for a in acs)
    covered = behavior - len(gaps["没有用例"])
    rows: list[list[Any]] = [
        ["AC", f"{len(acs)}（行为型 {behavior}、带档 {len(acs) - behavior}）"],
        ["有用例的行为型 AC", f"{covered}（{covered * 100 // behavior}%）" if behavior else None],
        ["用例", _counts(list(recs["case"].values()), "level", ("unit", "integration", "e2e"))],
        ["任务卡", _counts(list(recs["task"].values()), "status", schema.TASK_STATUSES)]]
    return _wrap("metrics", "## 台账数据", _table(["指标", "数量"], rows),
                 _uncovered(recs, gaps) if acs or any(gaps.values()) else "未覆盖：没有 AC 可查",
                 "依赖环：" + ("；".join(tasks.cycle_report(recs["task"])) or "无"))


# ---- 读写 ----

def _load(project: Project, kinds: tuple[str, ...]) -> Recs:
    from . import records  # 延迟导入：它经 common 依赖本模块

    recs, bad = {}, []
    for kind in kinds:
        recs[kind], errs = records.load(project, kind)
        bad += errs
    if bad:
        raise KeelError("有记录读不出，视图没有重新生成，修好后跑 `.keel/bin/keel render`：" + "、".join(bad), 3)
    return recs


def requirement_pages(project: Project) -> dict[str, str]:
    """相对路径 -> 生成内容：01、03 和报告是生成区（连标记），其余是整份文件。还没建的不生成，也不生成它们的分页。"""
    recs = _load(project, _KINDS)
    out: dict[str, str] = {}
    for main, build in ((store.REQS_MD, _requirements), (store.CASES_MD, _cases)):
        if os.path.lexists(os.path.join(project.root, main)):
            out.update(build(recs))
    for report in store.REPORTS:
        if os.path.lexists(os.path.join(project.root, report)):
            out[report] = _metrics(recs)
    return {**out, **_tasks(recs)}


def _read(project: Project, rel: str, newline: str | None = None) -> str | None:
    try:
        with open(os.path.join(project.root, rel), encoding="utf-8", newline=newline) as f:
            return f.read()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as e:
        raise KeelError(f"{rel} 读不出：{e}", 3) from None


def precheck(project: Project) -> None:
    """写状态前确认视图写得进去，避免状态写完才失败。"""
    if not store.on_requirement_branch(project):  # 需求级视图随需求走，别的分支上不碰
        return
    generated = store.generated_files(project)
    for rel in (*store.REGIONS, store.TASKS_MD, *generated):
        store.check_generated_links(project, rel)
    for rel, name in store.REGIONS.items():
        text = _read(project, rel)
        if text is not None and store.region_text(text, name) is None:
            raise store.marker_error(rel)
    for rel in generated:
        if not (_read(project, rel) or "").startswith("<!-- keel:generated begin "):
            raise KeelError(f"{rel} 整份由 keel 生成，现在这份不是 keel 写的；先把它移走，要保留的内容写进记录，再重新执行", 3)


def keep_overwritten(project: Project) -> list[str]:
    """重新生成会丢掉手改的内容：把这些文件原样存一份，返回副本路径。调用方须已持有 project.lock()。"""
    if not store.on_requirement_branch(project):
        return []
    out: list[str] = []
    for rel in sorted({v.split("#")[0] for v in store.integrity_violations(project) if not store.is_protected(v)}):
        if os.path.lexists(os.path.join(project.root, rel)):
            out.append(_save_copy(project, rel))
    return out


def _save_copy(project: Project, rel: str) -> str:
    with open(os.path.join(project.root, rel), "rb") as f:
        data = f.read()
    stem = f"{store.OVERWRITTEN_REL}/{time.strftime('%Y%m%d-%H%M%S')}"
    n = 1
    while os.path.lexists(os.path.join(project.root, dst := f"{stem}-{n}-{os.path.basename(rel)}")):
        n += 1
    store.write_atomic(project, dst, data, record=False)
    return dst


def _unregistered_text(project: Project, rel: str, region: str) -> bool:
    """manifest 和 HEAD 都没有这个生成区时，完整性检查没有基准，区里可能是手写的内容；骨架占位不算。"""
    if store.region_key(rel) in project.manifest() or store.GENERATED_MARK.sub("", region).strip() in ("", PLACEHOLDER):
        return False
    head = store.head_text(project, rel)
    return head is None or store.region_text(head, store.REGIONS[rel]) is None


def render_all(project: Project) -> None:
    """调用方须已持有 project.lock()。内容没变不重写。"""
    if not store.on_requirement_branch(project):
        return
    try:
        pages = requirement_pages(project)
    except KeelError as e:  # 状态已经写完，不能再报失败
        print(e, file=sys.stderr)
        return
    for rel, text in pages.items():
        name = store.REGIONS.get(rel)
        old = _read(project, rel, "" if name else None)
        new, key, region = text, rel, None
        if name:
            assert old is not None  # requirement_pages 只在文件存在时给出
            region, key = store.region_text(old, name), store.region_key(rel)
            if region is None:  # 刚由 doc new 建出、骨架里没有生成区：下一次写会话的 precheck 会拦
                continue
            new = old.replace(region, text.replace("\n", "\r\n") if "\r\n" in old else text)
        if new != old:
            if name and region and _unregistered_text(project, rel, region):
                print(KEPT.format(_save_copy(project, rel)), file=sys.stderr)
            store.write_atomic(project, rel, new.encode("utf-8"), record=False)
        if project.manifest().get(key) != store.blob_sha(text.encode("utf-8")):
            store.record_generated(project, key, text)
    for rel in store.generated_files(project):
        if rel not in pages:
            store.remove(project, rel)


_PROJECT_VIEWS = {
    "bugs": ("缺陷", "bug", ["编号", "标题", "状态", "严重程度", "发现方式", "需求分支", "根因", "修复提交", "回归测试"],
             ("id", "title", "status", "severity", "found_by", "requirement", "root_cause", "fix_commits", "regression")),
    "adr": ("架构决策", "adr", ["编号", "决定", "状态", "依据", "约束", "检查脚本", "取代它的"],
            ("id", "title", "status", "why", "constrains", "check", "superseded_by")),
    "backlog": ("暂缓项", "backlog", ["编号", "状态", "说明", "需求分支", "出处", "相关", "去向", "原因", "取代它的"],
                ("id", "status", "note", "requirement", "origin", "related_ids", "target_id", "reason", "superseded_by")),
    "log": ("功能日志", "log", ["日期", "标题", "结果", "内容", "模块", "风险", "需求分支", "台账提交"],
            ("closed_at", "title", "result", "summary", "modules", "risk", "requirement", "ledger_commit")),
}


def project_views(project: Project) -> None:
    """项目级汇总，不提交。调用方须已持有 project.lock()。"""
    recs = _load(project, tuple(kind for _, kind, _, _ in _PROJECT_VIEWS.values()))
    for name, (title, kind, head, fields) in _PROJECT_VIEWS.items():
        rows = [[r.get(f) for f in fields] for r in recs[kind].values()]
        text = _wrap(name, f"# {title}", _table(head, rows) if rows else "无") + "\n"
        store.write_atomic(project, f"{VIEWS_REL}/{name}.md", text.encode("utf-8"), record=False)
