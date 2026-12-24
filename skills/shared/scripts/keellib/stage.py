"""keel next：按台账算现在处在哪个阶段、建议做什么。只读。

判定次序的依据见 docs/superpowers/specs/2026-12-24-m5-auto-trigger-design.md §5。"""
from __future__ import annotations

import os
import re
from collections.abc import Iterable
from typing import Any, NamedTuple

from . import doc, records, req, store, tasks, trace
from .store import KeelError, Project

SHOWN = 5  # 每类最多列几个
DESIGN_MD = "docs/devdocs/02-system-design.md"
LIGHT = "简短契约（轻量入口）："  # 轻量入口的卡：不要 01、02、用例，也不用放行
BRIEF = "简短契约："              # 功能流程轻量模式的卡：不要 01、02
_KINDS = ("goal", "req", "ac", "case", "task", "question", "bug")
_EMPTY = re.compile(r"必填章节「(.+?)」还是空的")
_SETTLED = ("已完成", "已取消")


class Stage(NamedTuple):
    row: int          # 设计 5.1 的行号
    name: str
    facts: list[str]  # 命中这一行的依据
    advice: str


class Active(NamedTuple):
    title: str
    branch: str
    worktree: str | None


def _some(items: Iterable[str], sep: str = "、") -> str:
    xs = list(items)
    return sep.join(xs[:SHOWN]) + (f"，另有 {len(xs) - SHOWN} 个" if len(xs) > SHOWN else "")


def _fact(label: str, items: Iterable[str], sep: str = "、") -> list[str]:
    text = _some(items, sep)
    return [f"{label}：{text}"] if text else []


def _load(project: Project, kinds: tuple[str, ...]) -> trace.Recs:
    recs: trace.Recs = {}
    bad: list[str] = []
    for kind in kinds:
        recs[kind], errs = records.load(project, kind)
        bad += errs
    if bad:
        raise KeelError("有记录读不出，算不出阶段，先修好：" + "、".join(bad), 3)
    return recs


def _exists(project: Project, rel: str) -> bool:
    return os.path.isfile(os.path.join(project.root, rel))


def _report(project: Project, name: str) -> str:
    return ("已有 " if _exists(project, f"docs/devdocs/{name}.md") else "还没有 ") + name


def _empty_sections(project: Project, rel: str) -> list[str]:
    """标记被改坏的章节不算空，由 doc check 报。"""
    if not _exists(project, rel):
        return []
    return [m[1] for w in doc.check_text(project, rel, doc._read(project, rel))[1] if (m := _EMPTY.match(w))]


def _bug_only(card: dict[str, Any]) -> bool:
    return all(r.startswith("BUG-") for r in card.get("refs") or [])


def _starts(card: dict[str, Any], *leads: str) -> bool:
    return str(card.get("description")).startswith(leads)


def _needs_release(card: dict[str, Any]) -> bool:
    return card.get("status") == "待开发" and not (_bug_only(card) or card.get("derived_from") or _starts(card, LIGHT))


def _pending(recs: trace.Recs) -> dict[str, dict[str, Any]]:
    return {i: b for i, b in recs["bug"].items() if b.get("status") == "待修复"}


def _titled(recs: dict[str, dict[str, Any]], field: str = "title") -> list[str]:
    return [f"{i} {r.get(field)}" for i, r in recs.items()]


def active_requirements(project: Project) -> list[Active]:
    """别的本地分支上进行中的需求。从需求分支派生的子工作树分支也带着 meta.json，但登记的不是它自己，不算。"""
    out = store._git(project.root, "for-each-ref", "--format=%(refname)", "refs/heads") or b""
    cur = store.current_branch(project)
    names = [n for r in out.decode().split() if (n := r[len("refs/heads/"):]) != cur]
    trees = store.branch_worktrees(project)
    found = []
    for name, data in store.contents(project, {n: f"refs/heads/{n}:{store.STATE_META}" for n in names}).items():
        meta = req.parse_meta(data.decode("utf-8", "replace"))
        if meta.get("branch") == name and req._abandoned_log(project, name, "refs/heads/" + name) is None:
            found.append(Active(str(meta.get("title")), name, trees.get(name)))
    return found


def _outside(project: Project, meta: dict[str, Any] | None) -> Stage | None:
    """不在需求分支上，或没有进行中的需求。"""
    if meta is not None:
        if store.on_requirement_branch(project):
            why = req.abandoned_on_main(project, str(meta.get("branch")))
            return Stage(17, "已放弃", [], why) if why else None
        where = store.ledger_worktree(project)
        return Stage(4, "不在需求分支", [f"需求分支是 {meta.get('branch')}，" + (f"在 {where}" if where else "没有检出")],
                     "派活的话里写明本会话是执行者的 → dev-workflow（执行者模式）；其余回到需求分支去做")
    if store.head_text(project, store.STATE_META) is not None:
        return Stage(1, "收尾", [], "收尾的改动还没提交，先提交再合入主分支")
    mains = store.main_refs(project, store.main_branch(project))
    if mains and store._git(project.root, "log", "-1", "--diff-filter=D", "--format=%h", "HEAD", "--not", *mains,
                            "--", store.STATE_META):
        return Stage(2, "收尾", [], "这个分支的需求已收尾，还没合入主分支，先合入")
    return Stage(3, "还没开始需求", [], "现场列出了别的分支上进行中的需求时，问用户接着做哪个还是开始新的；没有就问用户做什么")


def _open_cards(project: Project, recs: trace.Recs, live: dict[str, dict[str, Any]]) -> Stage | None:
    """还有没了结的卡，或做完的卡引用的 BUG 没了结。"""
    left = {i: t for i, t in live.items() if t.get("status") != "已完成"}
    if left:
        if all(t.get("status") == "review_pending" for t in left.values()):
            return Stage(5, "开发", _fact("等审查的卡", left), "verify（清审）")
        if gate := [i for i, t in left.items() if _needs_release(t)]:
            return Stage(6, "开发", [*_fact("要放行的卡", gate), _report(project, "readiness-report")],
                         "对照 readiness-report 逐张核对：有没放行的，先对它们做 verify（开发就绪），别的卡开工没有都一样；都放行了才 dev-workflow")
        if all(_bug_only(t) for t in left.values()):
            return Stage(7, "开发", _fact("没了结的卡", left), "bugfix")
        return Stage(8, "开发", _fact("没了结的卡", left), "dev-workflow")
    used = {r for t in live.values() for r in t.get("refs") or []}
    if bugs := {i: b for i, b in _pending(recs).items() if i in used}:
        return Stage(9, "收尾", _fact("卡引用着、还没了结的缺陷", _titled(bugs), "；"),
                     "bugfix（核对并了结）；用户已定不修或以后再修的，按缺陷记录处置")
    return None


def _requirement(project: Project, meta: dict[str, Any], recs: trace.Recs) -> Stage:
    live = {i: t for i, t in recs["task"].items() if t.get("status") != "已取消"}
    if hit := _open_cards(project, recs, live):
        return hit
    has_01 = _exists(project, store.REQS_MD)
    if not has_01 and not recs["goal"]:
        return Stage(10, "收尾" if recs["task"] and not _pending(recs) else "还没写需求",
                     [f"标题：{meta.get('title')}", *_fact("已有的卡", [f"{i}（{t.get('status')}）" for i, t in recs["task"].items()]),
                      *_fact("待修复的缺陷", _titled(_pending(recs)), "；")],
                     "按标题、已有的卡和待修复的缺陷判断，分不清就问用户。普通需求 → requirements；只修缺陷，还有没处置的 → bugfix；"
                     "都已修好，或已定不修、以后再修（用户说过，或引用它的卡都已取消；没有卡引用的不能这样推）→ 收尾")

    by_ac = trace.users(recs, "task", "refs")
    dropped = set(trace.users(recs, "task", "refs", cancelled=True)) - set(by_ac)  # 引用它的卡都取消了：算处置过
    light = {ac for ac, ids in by_ac.items() if any(_starts(live[i], LIGHT) for i in ids)}
    brief = {ac for ac, ids in by_ac.items() if any(_starts(live[i], BRIEF) for i in ids)}
    needs_docs = not recs["ac"] or any(ac not in dropped | light | brief for ac in recs["ac"])
    gaps = trace.gaps_of(recs, cancelled=True)

    empty = _empty_sections(project, store.REQS_MD)
    lacks = [*(["没有目标"] if not recs["goal"] else []), *(["没有 01"] if needs_docs and not has_01 else []),
             *_fact("01 还是空的章节", empty),
             *(f for what in ("没有 REQ", "没有 AC", "确认步骤没有失败 AC") for f in _fact(what, gaps[what]))]
    if lacks:
        ask = "先问待确认的问题，" if _asked(recs) else ""
        return Stage(11, "需求澄清", lacks, f"{ask}继续澄清。requirements（初始或增量）")
    if needs_docs and not _exists(project, DESIGN_MD):
        return Stage(12, "需求澄清", ["没有 02"], "问用户需求谈定没有：没有就继续澄清；谈定了进入 system-design（设计）")
    if empty := _empty_sections(project, DESIGN_MD):
        return Stage(13, "系统设计", _fact("02 还是空的章节", empty), "问用户需求谈定没有：没有就继续澄清；谈定了继续 system-design（设计）")
    no_case = [ac for ac in gaps["没有用例"] if ac not in dropped | light]
    if no_case or gaps["没有任务卡"]:
        by_card = {ac in light | brief for ac in [*no_case, *gaps["没有任务卡"]]}  # 有简短契约的看卡，其余看 02
        look = "；".join((["先看 02 写到没有"] if False in by_card else []) + (["看卡上的简短契约"] if True in by_card else []))
        return Stage(14, "系统设计", [*_fact("没有用例", no_case), *_fact("没有任务卡", gaps["没有任务卡"])],
                     ("列出这些 AC，问用户它们的需求和设计谈定没有（" + look + "）：没有就继续澄清或改设计；谈定了 → " + ("verify（用例设计）" if no_case else "system-design（拆任务）")))
    if not live:
        return Stage(15, "收尾", ["没有一张已完成的卡"], "没有交付，不能收尾：问用户放弃（要留的暂缓项带回主分支）还是重新拆任务")
    facts = [_report(project, "verify-report"), *_fact("没有填实现位置", gaps["没有填实现位置"])]
    if any(_exists(project, f"docs/devdocs/05-refactor-{x}.md") for x in ("plan", "rewrite")) and not _exists(project, "docs/devdocs/05-refactor-report.md"):
        return Stage(16, "收尾", ["有重构方案，还没有 05-refactor-report", *facts], "refactor（验证与报告），写完再验收、收尾")
    if not _exists(project, "docs/devdocs/verify-report.md"):
        return Stage(16, "收尾", facts, "verify（运行与验收、文档对齐），通过后收尾")
    return Stage(16, "收尾", facts, "看 verify-report：有未解决的 P1，先按它的修复路由处理；没覆盖全部已完成的卡或过期了，重做 verify（运行与验收、文档对齐）；都满足就收尾")


def _asked(recs: trace.Recs) -> list[str]:
    return _titled({i: q for i, q in recs["question"].items() if q.get("status") == "待确认"}, "question")


def _decide(project: Project) -> tuple[Stage, dict[str, Any] | None, trace.Recs]:
    project.require_writable()
    meta = project.requirement()
    if (hit := _outside(project, meta)) or meta is None:
        assert hit is not None  # meta 为 None 时 _outside 一定命中
        return hit, meta, _load(project, ("question",)) if meta else {}
    recs = _load(project, _KINDS)
    return _requirement(project, meta, recs), meta, recs


def decide(project: Project) -> Stage:
    return _decide(project)[0]


def _headline(project: Project, st: Stage, meta: dict[str, Any] | None) -> str:
    branch = f"分支 {store.current_branch(project) or '（游离 HEAD）'}"
    return f"阶段：{st.name}（" + (f"需求「{meta.get('title')}」，" if meta else "") + branch + "）"


def headline(project: Project) -> str:
    st, meta, _ = _decide(project)
    return _headline(project, st, meta)


def lines(project: Project) -> list[str]:
    st, meta, recs = _decide(project)
    facts = list(st.facts)
    if st.row == 3:
        rest = _load(project, ("backlog", "bug"))
        parked = {i: b for i, b in rest["backlog"].items() if b.get("status") == "parked"}
        facts += [*_fact("别的分支上进行中的需求", [f"「{a.title}」，分支 {a.branch}" + (f"，在 {a.worktree}" if a.worktree else "，没有检出")
                                         for a in active_requirements(project)], "；"),
                  *_fact("暂缓项", _titled(parked, "note"), "；"), *_fact("待修复的缺陷", _titled(_pending(rest)), "；")]
    elif recs:
        facts += (tasks.progress_parts(project, SHOWN) if st.row in (5, 6, 7, 8) else []) + _fact("待确认的问题", _asked(recs), "；")
    return [_headline(project, st, meta), *(["现场：", *(f"- {f}" for f in facts)] if facts else []), "建议：" + st.advice]
