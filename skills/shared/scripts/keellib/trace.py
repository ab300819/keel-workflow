"""追溯缺口：直接查记录，只给数据和行。"""
from __future__ import annotations

from typing import Any

from .store import KeelError, Project

Recs = dict[str, dict[str, dict[str, Any]]]  # 类型 -> 编号 -> 记录
_KINDS = ("goal", "req", "ac", "case", "task")


def users(recs: Recs, kind: str, field: str, cancelled: bool = False) -> dict[str, list[str]]:
    """AC 编号 -> 引用它的用例或卡；cancelled=False 时已取消的卡不算。"""
    out: dict[str, list[str]] = {}
    for rid, rec in recs[kind].items():
        if cancelled or rec.get("status") != "已取消":
            for ac in rec.get(field) or []:
                out.setdefault(ac, []).append(rid)
    return out


def gaps_of(recs: Recs, cancelled: bool = False) -> dict[str, list[str]]:
    """缺口 -> 编号。cancelled=True 是收尾的口径：已取消的卡算处置过那条 AC。"""
    cases, cards = users(recs, "case", "acs"), users(recs, "task", "refs", cancelled)
    goals, reqs = {r.get("goal") for r in recs["req"].values()}, {a.get("req") for a in recs["ac"].values()}
    at = {(a.get("req"), a.get("at")) for a in recs["ac"].values()}
    done = {ac for t in recs["task"].values() if t.get("status") == "已完成" for ac in t.get("refs") or []}
    return {
        "没有 REQ": [i for i in recs["goal"] if i not in goals],
        "没有 AC": [i for i in recs["req"] if i not in reqs],
        # 用例方法规定的固定写法，只认这个开头；别的检查步骤由人核对
        "确认步骤没有失败 AC": [f"{i} {s['key']}" for i, r in recs["req"].items() for s in r.get("steps") or []
                       if s["text"].startswith("系统确认") and (i, s["key"]) not in at],
        "没有用例": [i for i, a in recs["ac"].items() if not a.get("tier") and i not in cases],
        "没有任务卡": [i for i in recs["ac"] if i not in cards],
        "没有填实现位置": [i for i, c in recs["case"].items() if not c.get("impl") and done.intersection(c.get("acs") or [])],
    }


def all_acs(recs: Recs, gaps: dict[str, list[str]]) -> dict[str, str]:
    """全部 AC 都缺的那几类 -> 概括的说法：逐条列会淹没别的缺口。只有一条时照列。"""
    total = {"没有用例": (sum(not a.get("tier") for a in recs["ac"].values()), "行为型 AC"), "没有任务卡": (len(recs["ac"]), " AC")}
    return {what: f"全部 {n} 条{name}" for what, (n, name) in total.items() if 1 < n == len(gaps.get(what, []))}


def _load(project: Project) -> Recs:
    from . import records  # 延迟导入：它经 common 依赖 render，render 又依赖本模块

    if project.requirement() is None:  # 没有台账可查，不能说成无缺口
        raise KeelError("当前没有进行中的需求，没有可查的追溯记录；到需求分支上执行", 3)
    recs, bad = {}, []
    for kind in _KINDS:
        recs[kind], errs = records.load(project, kind)
        bad += errs
    if bad:
        raise KeelError("有记录读不出，查不了缺口，先修好：" + "、".join(bad), 3)
    return recs


def gaps(project: Project) -> dict[str, list[str]]:
    return gaps_of(_load(project))


def lines(project: Project) -> list[str]:
    """每类有缺口的一行；没有缺口为空。"""
    recs = _load(project)
    found = gaps_of(recs)
    brief = all_acs(recs, found)
    return [f"{what}：{brief.get(what) or '、'.join(ids)}" for what, ids in found.items() if ids]
