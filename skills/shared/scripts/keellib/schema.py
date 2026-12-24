"""记录的字段定义与校验（K5）。除读布局清单外无 I/O，查记录由调用方传入。"""
from __future__ import annotations

import copy
import re
from collections.abc import Callable, Collection, Iterator
from functools import lru_cache
from typing import Any, NamedTuple

from . import ids, layout

TASK_STATUSES = ("待开发", "进行中", "review_pending", "已完成", "已取消")
REVIEW_PROFILES = ("fast", "guarded", "audit", "move")
COMMIT_KINDS = ("test",)
EXT_REVIEW_STATES = ("EXT_REVIEWED", "EXT_UNRESOLVED", "EXT_BLOCKED")
EXT_REVIEW_FIX = "异种模型外审通过后填 EXT_REVIEWED；没审、没通过或没有可用的外审方，保持 review_pending"
BACKLOG_STATUSES = ("parked", "reactivated", "closed", "superseded")

TASK_ID = re.compile(r"T-\d+")
COMMIT_REF = re.compile(r"[^@\s]+@[0-9a-f]{7,40}")

# `keel task set` 的选项 -> 字段。这些字段带流程规则，通用的 `keel set` 不收
TASK_SET = {"profile": "review_profile", "depends": "depends_on", **{f: f for f in (
    "status", "layer", "ext_review_state", "skip_trace_reason", "exploration_mode",
    "profile_downgrade_reason", "record", "test_exempt_reason", "superseded_by", "cancel_reason")}}


def _err(field: str, problem: str, fix: str) -> str:
    return f"`{field}`：{problem}；{fix}"


def _enum(d: dict[str, Any], f: str, allowed: tuple[str, ...], errs: list[str], nullable: bool = False) -> None:
    v = d.get(f)
    if v is None and nullable:
        return
    if v not in allowed:
        errs.append(_err(f, f"取值 {v!r} 不合法", "改为 " + " / ".join(allowed)))


class Field(NamedTuple):
    type: str  # text | texts | bool | enum | ref | refs | rules | steps | date | tool；date 与 tool 只由工具写
    required: bool = False
    choices: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()  # 可引用的类型
    cap: int = 0                 # 每段文字的字数上限


TITLE, SHORT, LONG = 80, 200, 1000
_PRIORITIES = ("P0", "P1", "P2")
_ENVELOPE = {"schema": Field("tool", True), "id": Field("tool", True),
             "created_at": Field("date", True), "updated_at": Field("date", True)}

FIELDS: dict[str, dict[str, Field]] = {kind: {**_ENVELOPE, **fields} for kind, fields in {
    "goal": {
        "title": Field("text", True, cap=TITLE),
        "why": Field("text", cap=LONG),
        "priority": Field("enum", True, _PRIORITIES),
        "milestone": Field("ref", kinds=("milestone",)),
        "origin": Field("text", cap=SHORT),
    },
    "milestone": {
        "goal": Field("text", True, cap=SHORT),
        "acceptance": Field("enum", True, ("待验证", "已验证", "验证中发现问题")),
    },
    "req": {
        "goal": Field("ref", True, kinds=("goal",)),
        "type": Field("enum", True, ("功能", "非功能")),
        "title": Field("text", True, cap=TITLE),
        "non_goal": Field("text", cap=SHORT),
        "rules": Field("rules", cap=LONG),
        "actor": Field("text", cap=TITLE),
        "trigger": Field("text", cap=SHORT),
        "preconditions": Field("text", cap=SHORT),
        "steps": Field("steps", cap=SHORT),
    },
    "ac": {
        "req": Field("ref", True, kinds=("req",)),
        "at": Field("text", cap=TITLE),
        "condition": Field("text", cap=SHORT),
        "subject": Field("text", True, cap=TITLE),
        "response": Field("text", True, cap=SHORT),
        "verify": Field("text", True, cap=SHORT),
        "tier": Field("enum", choices=("可执行", "人工")),
        "manual_reason": Field("text", cap=SHORT),
    },
    "question": {
        "refs": Field("refs", kinds=("goal", "milestone", "req", "ac", "case")),
        "question": Field("text", True, cap=SHORT),
        "where": Field("text", cap=SHORT),
        "handling": Field("text", cap=SHORT),
        "impact": Field("text", True, cap=SHORT),
        "owner": Field("text", True, cap=TITLE),
        "status": Field("enum", True, ("待确认", "已确认", "不再需要")),
        "answer": Field("text", cap=SHORT),
    },
    "case": {
        "level": Field("enum", True, ("unit", "integration", "e2e")),
        "acs": Field("refs", True, kinds=("ac",)),
        "scenario": Field("text", True, cap=LONG),
        "input": Field("text", True, cap=LONG),
        "expected": Field("text", True, cap=LONG),
        "priority": Field("enum", True, _PRIORITIES),
        "impl": Field("text", cap=SHORT),
    },
    "task": {
        "title": Field("text", True, cap=TITLE),
        "status": Field("enum", True, TASK_STATUSES),
        "refs": Field("refs", True, kinds=("ac", "bug")),
        "cancel_reason": Field("text", cap=SHORT),
        "description": Field("text", True, cap=LONG),
        "files": Field("texts", cap=SHORT),
        "steps": Field("texts", cap=SHORT),
        "test_notes": Field("text", cap=LONG),
        "review_focus": Field("text", cap=LONG),
        "design_ref": Field("text", cap=SHORT),
        "derived_from": Field("ref", kinds=("task",)),
        "review_profile": Field("enum", True, REVIEW_PROFILES),
        "depends_on": Field("refs", kinds=("task",)),
        "layer": Field("text", cap=TITLE),
        "commits": Field("tool"),
        "batch": Field("tool"),
        "ext_review_state": Field("enum", choices=EXT_REVIEW_STATES),
        "skip_trace_reason": Field("text", cap=SHORT),
        "exploration_mode": Field("bool", True),
        "profile_downgrade_reason": Field("text", cap=SHORT),
        "record": Field("text", cap=SHORT),
        "test_exempt_reason": Field("text", cap=SHORT),
        "superseded_by": Field("ref", kinds=("task", "adr")),
    },
    "bug": {
        "title": Field("text", True, cap=TITLE),
        "found_by": Field("enum", True, ("手动测试", "用户反馈", "自动测试")),
        "requirement": Field("tool"),
        "severity": Field("enum", True, _PRIORITIES),
        "root_cause": Field("text", cap=LONG),
        "fix_commits": Field("tool"),
        "regression": Field("text", cap=SHORT),
        "status": Field("enum", True, ("待修复", "已修复", "不修复")),
    },
    "adr": {
        "title": Field("text", True, cap=TITLE),
        "why": Field("text", True, cap=LONG),
        "constrains": Field("text", cap=SHORT),
        "check": Field("text", cap=SHORT),
        "status": Field("enum", True, ("提议", "已采纳", "已废弃", "已取代")),
        "superseded_by": Field("ref", kinds=("adr",)),
        "body": Field("tool"),
    },
    "backlog": {
        "requirement": Field("tool"),
        "origin": Field("text", cap=SHORT),
        "status": Field("enum", True, BACKLOG_STATUSES),
        "created_by_skill": Field("text", True, cap=TITLE),
        "note": Field("text", True, cap=SHORT),
        "detail": Field("tool"),
        "related_ids": Field("refs", kinds=("bug", "adr", "backlog")),
        "target_flow": Field("text", cap=TITLE),
        "target_id": Field("text", cap=SHORT),
        "reason": Field("text", cap=SHORT),
        "superseded_by": Field("ref", kinds=("bug", "adr", "backlog")),
    },
}.items()}
FIELDS["log"] = {  # 没有编号和写入日期
    "schema": Field("tool", True),
    "title": Field("tool", True),
    "requirement": Field("tool", True),
    "result": Field("enum", True, ("已交付", "已放弃")),
    "summary": Field("text", True, cap=LONG),
    "modules": Field("texts", cap=TITLE),
    "risk": Field("text", cap=LONG),
    "closed_at": Field("date", True),
    "ledger_commit": Field("tool", True),
}
_LOG_INPUT = ("summary", "modules", "risk")  # 其余由工具填

_TARGET_KINDS = ("bug", "adr")  # target_id 写编号时只能是这两种；其余去向写需求分支名或 patterns/ 路径
_LIST_TYPES = ("texts", "refs", "rules", "steps")
_TEXT_TYPES = ("text", "texts", "rules", "steps")
# 新建时模型可以不给的初值；其余字段缺省为空
_DEFAULTS: dict[str, dict[str, Any]] = {
    "milestone": {"acceptance": "待验证"},
    "question": {"status": "待确认"},
    "task": {"status": "待开发", "review_profile": "fast", "commits": [], "exploration_mode": False},
    "bug": {"status": "待修复", "fix_commits": []},
    "backlog": {"status": "parked"},
}
# (字段, 取值, 该取值下必填的字段)
_NEEDS: dict[str, tuple[tuple[str, str, tuple[str, ...]], ...]] = {
    "req": (("type", "功能", ("actor", "steps")),),
    "ac": (("tier", "人工", ("manual_reason",)),),
    "question": (("status", "已确认", ("answer",)), ("status", "不再需要", ("answer",))),
    "task": (("status", "已取消", ("cancel_reason",)),),
    "bug": (("status", "已修复", ("root_cause", "regression")),),
    "adr": (("status", "已取代", ("superseded_by",)),),
    "backlog": (("status", "reactivated", ("target_flow", "target_id")), ("status", "closed", ("reason",)),
                ("status", "superseded", ("superseded_by",))),
    "log": (("result", "已交付", ("modules",)),),
}
_FUNCTIONAL_ONLY = ("actor", "trigger", "preconditions", "steps")
_AC_LEADS = ("当", "在", "如果", "若")
_STEP_KEY = re.compile(r"s[1-9][0-9]*")
_FULL_SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_RULE_REF = re.compile(r"(?:(?<![A-Za-z0-9_-])(REQ-[0-9]+)\s*)?规则「([^「」]*)」")


def tool_owned(kind: str, field: str) -> bool:
    spec = FIELDS[kind].get(field)
    return spec is not None and (spec.type in ("tool", "date") or (kind == "log" and field not in _LOG_INPUT))


def clean(kind: str, field: str, value: Any) -> Any:
    """空值只留一种写法：列表字段为 []，其余为 null；引用列表去重；target_id 里的经验文件只留 patterns/ 开头的写法。"""
    if value is None or value == "":
        spec = FIELDS[kind].get(field)
        return [] if spec is not None and spec.type in _LIST_TYPES else None
    if field == "target_id" and isinstance(value, str) and value.startswith("docs/devdocs/patterns/"):
        return value[len("docs/devdocs/"):]
    if FIELDS[kind].get(field, Field("tool")).type == "refs" and isinstance(value, list) and all(isinstance(x, str) for x in value):
        return list(dict.fromkeys(value))
    return value


def blank(kind: str) -> dict[str, Any]:
    rec = {f: clean(kind, f, None) for f in FIELDS[kind]}
    rec.update(copy.deepcopy(_DEFAULTS.get(kind, {})), schema=f"keel.{kind}.v1")
    return rec


def ac_sentence(ac: dict[str, Any]) -> str:
    condition = ac.get("condition")
    return (f"{condition}，" if condition else "") + f"{ac['subject']}应{ac['response']}"


@lru_cache(maxsize=1)
def _layout_rows() -> list[layout.LayoutRow]:
    return layout.load_layout()


def _requirement_level(rid: str) -> bool:
    k = ids.kind_of(rid)
    return k is not None and layout.lifetime_of(_layout_rows(), f"{k.rel_dir}/{rid}.json") == "需求"


def _strings(label: str, value: Any) -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield label, value
    elif isinstance(value, list):
        for n, x in enumerate(value, 1):
            yield from _strings(f"{label}[{n}]", x)
    elif isinstance(value, dict):
        for k, x in value.items():
            yield from _strings(f"{label}.{k}", x)


def _text_refs(field: str, s: str) -> list[str]:
    """target_id 可以是分支名，里面的 T-12 之类不是引用，整个值就是编号时才算；files、record 是路径，不算。"""
    if field in ("files", "record"):
        return []
    if field == "target_id":
        return [s] if ids.kind_of(s) else []
    return ids.find_refs(s)


_NOT_PROSE = ("files", "record", "at")  # 路径；at 由调用方按步骤名处理


def step_name_errors(kind: str, rec: dict[str, Any], names: Collection[str], steps: Collection[str]) -> list[str]:
    """文字里写了本组步骤的 @名字：步骤没有编号可换。names 一起匹配，免得把更长的名字认成步骤。"""
    return [_err(label, f"{m[0]} 是步骤", "步骤只能在 at 里引用；文字里写步骤内容")
            for f, spec in FIELDS[kind].items() if spec.type in _TEXT_TYPES and f not in (*_NOT_PROSE, "target_id")  # 它可以是分支名
            for label, s in _strings(f, rec.get(f)) for m in ids.find_names(s, {*names, *steps}) if m[0] in steps]


def replace_names(kind: str, field: str, value: Any, names: dict[str, str]) -> Any:
    """文字字段（含步骤、规则里的）中的 @名字 换成编号；哪些字段算正文与 _text_refs 一致。"""
    if FIELDS[kind][field].type not in _TEXT_TYPES or field in _NOT_PROSE:
        return value
    if field == "target_id":
        return names.get(value, value) if isinstance(value, str) else value

    def walk(v: Any) -> Any:
        if isinstance(v, str):
            return ids.replace_names(v, names)
        if isinstance(v, list):
            return [walk(x) for x in v]
        return {k: walk(x) for k, x in v.items()} if isinstance(v, dict) else v

    return walk(value)


def refs_in(kind: str, rec: dict[str, Any]) -> set[str]:
    """记录里引用到的全部编号，含正文里的；工具写的字段（分支名、提交）不算。"""
    return {rid for f, v in rec.items() if not tool_owned(kind, f) for _, s in _strings(f, v) for rid in _text_refs(f, s)}


def _check_text(label: str, s: Any, cap: int, errs: list[str]) -> None:
    if not isinstance(s, str):
        errs.append(_err(label, "应为字符串", "改为字符串"))
    elif not s.strip():
        errs.append(_err(label, "是空白", "补上内容，或删掉这一项"))
    elif s != s.strip():
        errs.append(_err(label, "首尾有空白", "去掉首尾空白"))
    elif any(c in s for c in ("\r", "\n", "<!--")):
        errs.append(_err(label, "含换行或 `<!--`，会破坏生成的表格与标记", "改为单行纯文本"))
    elif len(s) > cap:
        errs.append(_err(label, f"{len(s)} 字，超过上限 {cap}", "精简到上限内"))


def _check_keys(label: str, item: dict[str, Any], allowed: tuple[str, ...], errs: list[str]) -> None:
    for k in item:
        if k not in allowed:
            errs.append(_err(f"{label}.{k}", "不在字段定义内", "只能写 " + "、".join(allowed)))


def _check_steps(field: str, steps: list[Any], cap: int, errs: list[str]) -> None:
    seen: list[Any] = []
    for n, s in enumerate(steps, 1):
        label = f"{field}[{n}]"
        if not isinstance(s, dict):
            errs.append(_err(label, "应为对象", '写成 {"text": "…"}'))
            continue
        _check_keys(label, s, ("key", "text"), errs)
        _check_text(label + ".text", s.get("text"), cap, errs)
        key = s.get("key")
        if not (isinstance(key, str) and _STEP_KEY.fullmatch(key)):
            errs.append(_err(label + ".key", f"{key!r} 格式不对", "步骤键由工具分配，新步骤不要写 key"))
        elif key in seen:
            errs.append(_err(label + ".key", f"{key} 重复", "一个键只留一步，新步骤不要写 key"))
        seen.append(key)


def _check_rules(field: str, rules: list[Any], cap: int, errs: list[str]) -> None:
    seen: list[Any] = []
    for n, r in enumerate(rules, 1):
        label = f"{field}[{n}]"
        if not isinstance(r, dict):
            errs.append(_err(label, "应为对象", '写成 {"name": "…", "text": "…"}'))
            continue
        name = r.get("name")
        _check_text(label + ".name", name, TITLE, errs)
        if isinstance(name, str) and ("「" in name or "」" in name):
            errs.append(_err(label + ".name", "含「或」，正文没法引用", "换个名字"))
        if name in seen:
            errs.append(_err(label + ".name", f"「{name}」重复", "同一条 REQ 内规则名要唯一"))
        seen.append(name)
        if "text" in r:
            _check_keys(label, r, ("name", "text"), errs)
            _check_text(label + ".text", r["text"], cap, errs)
            continue
        _check_keys(label, r, ("name", "columns", "rows"), errs)
        cols, rows = r.get("columns"), r.get("rows")
        if not (isinstance(cols, list) and cols and isinstance(rows, list) and rows):
            errs.append(_err(label, "没有内容", "写 text，或 columns 加 rows"))
            continue
        for m, row in enumerate([cols, *rows]):
            where = f"{label}.rows[{m}]" if m else f"{label}.columns"
            if not isinstance(row, list) or len(row) != len(cols):
                errs.append(_err(where, f"应为 {len(cols)} 格的列表", "每行格数与 columns 一致"))
                continue
            for c, cell in enumerate(row, 1):
                _check_text(f"{where}[{c}]", cell, SHORT, errs)


def _check_ref(label: str, rid: Any, rec: dict[str, Any], own_project_level: bool, kinds: tuple[str, ...] | None,
               known: Callable[[str], dict[str, Any] | None], errs: list[str]) -> None:
    """kinds=None：正文里的编号，类型不限。"""
    k = ids.kind_of(rid) if isinstance(rid, str) else None
    if k is not None and own_project_level and _requirement_level(rid):
        errs.append(_err(label, f"{rid} 是需求级编号，收尾后就不存在，项目级记录不得引用", "去掉编号，要追溯来源写需求分支名"))
    elif kinds is not None and (k is None or k.kind not in kinds):
        errs.append(_err(label, f"{rid!r} 不能填在这里", "填已有的 " + " / ".join(ids.by_kind(x).prefix for x in kinds) + " 编号"))
    elif kinds is not None and rid == rec.get("id"):
        errs.append(_err(label, f"{rid} 是这条记录自己", "改为别的编号"))
    elif known(rid) is None:
        errs.append(_err(label, f"{rid} 不存在", "改为已有编号" + ("" if kinds is not None else "；不是引用就放进反引号")))


def _names(rec: dict[str, Any], field: str, key: str) -> list[Any]:
    items = rec.get(field)
    return [x.get(key) for x in items if isinstance(x, dict)] if isinstance(items, list) else []


def _check_rule_refs(kind: str, rec: dict[str, Any], label: str, s: str,
                     known: Callable[[str], dict[str, Any] | None], errs: list[str]) -> None:
    for m in _RULE_REF.finditer(ids.strip_code(s)):
        rid = m.group(1) or {"req": rec.get("id"), "ac": rec.get("req")}.get(kind)
        # 不带编号的写法只在 REQ 和它的 AC 里有「本 REQ」；编号不存在已由引用检查报过
        owner = known(rid) if isinstance(rid, str) else None
        if owner is not None and m.group(2) not in _names(owner, "rules", "name"):
            errs.append(_err(label, f"{rid} 没有规则「{m.group(2)}」", f"先在 {rid} 的 rules 里加上，或改对名字；别的 REQ 的规则写成 REQ-<N> 规则「名字」"))


def _check_ac(rec: dict[str, Any], known: Callable[[str], dict[str, Any] | None], errs: list[str]) -> None:
    condition, response, at = rec.get("condition"), rec.get("response"), rec.get("at")
    if isinstance(condition, str) and condition and not condition.startswith(_AC_LEADS):
        errs.append(_err("condition", "开头的引导词不对", "以 " + " / ".join(_AC_LEADS) + " 开头；始终成立就留空"))
    if isinstance(response, str) and response.startswith("应"):
        errs.append(_err("response", "不要以「应」开头，句子由工具拼上「应」", "去掉开头的「应」"))
    req = known(rec["req"]) if isinstance(rec.get("req"), str) else None
    if at and req is not None:
        keys = _names(req, "steps", "key")
        if at not in keys:
            errs.append(_err("at", f"{at!r} 不是 {req.get('id')} 的步骤键", f"可用：{'、'.join(map(str, keys)) or '无'}；针对整个流程就留空"))


def task_goals(task: dict[str, Any], known: Callable[[str], dict[str, Any] | None]) -> list[str]:
    """refs 里的 AC 经 REQ 推出的 F，去重。"""
    def up(rid: Any, field: str) -> Any:
        rec = known(rid) if isinstance(rid, str) else None
        return rec.get(field) if rec else None

    refs = task.get("refs")
    goals = [up(up(r, "req"), "goal") for r in (refs if isinstance(refs, list) else [])]
    return list(dict.fromkeys(g for g in goals if isinstance(g, str)))


def task_batch(task: dict[str, Any], known: Callable[[str], dict[str, Any] | None]) -> Any:
    """审查组：有 F 用 F 的编号，否则是本卡编号。"""
    return next(iter(task_goals(task, known)), task.get("id"))


def _check_task(rec: dict[str, Any], known: Callable[[str], dict[str, Any] | None], errs: list[str]) -> None:
    goals = task_goals(rec, known)
    if len(goals) > 1:
        errs.append(_err("refs", f"里面的 AC 分属 {'、'.join(goals)}", "一张卡最多关联一个 F，拆成几张卡"))
    elif rec.get("batch") != task_batch(rec, known):
        errs.append(_err("batch", f"应为 {task_batch(rec, known)}，现在是 {rec.get('batch')!r}",
                         f"用 `keel set {rec.get('id')}` 把 refs 原样再写一次，工具会重算"))
    ext = rec.get("ext_review_state")
    if rec.get("status") == "已完成" and ext != EXT_REVIEW_STATES[0] and (ext or rec.get("review_profile") == "audit"):
        errs.append(_err("ext_review_state", f"外部审查没有通过（{ext or '没填'}），不能已完成", EXT_REVIEW_FIX))
    commits = rec.get("commits")
    if not isinstance(commits, list):
        errs.append(_err("commits", "应为列表", "改为 {ref, note} 列表"))
        return
    for c in commits:
        c = c if isinstance(c, dict) else {}
        ref, note, kind = c.get("ref"), c.get("note"), c.get("kind")
        if not isinstance(ref, str) or not COMMIT_REF.fullmatch(ref):
            errs.append(_err("commits[].ref", f"{ref!r} 格式不对", "写成 <仓库>@<7-40位小写十六进制sha>"))
        if isinstance(note, str) and len(note) > SHORT:
            errs.append(_err("commits[].note", f"{len(note)} 字，超过上限 {SHORT}", "精简"))
        if kind is not None and kind not in COMMIT_KINDS:
            errs.append(_err("commits[].kind", f"{kind!r} 不是合法取值", "只能是 " + " / ".join(COMMIT_KINDS) + " 或省略"))


def validate(kind: str, rec: dict[str, Any], known: Callable[[str], dict[str, Any] | None]) -> list[str]:
    """known(编号) 返回该记录，不存在为 None；同一批里还没写入的记录也要能查到。"""
    fields = FIELDS[kind]
    errs = [_err(k, "不在字段定义内", f"删掉它或改正拼写，字段见 `keel schema {kind}`") for k in rec if k not in fields]
    if rec.get("schema") != f"keel.{kind}.v1":
        errs.append(_err("schema", f"应为 keel.{kind}.v1", "改回该值"))
    if kind == "log":
        project_level = True
        if not _FULL_SHA.fullmatch(str(rec.get("ledger_commit"))):
            errs.append(_err("ledger_commit", f"{rec.get('ledger_commit')!r} 不是完整的提交号", "由工具填写"))
    else:
        own = ids.kind_of(rec["id"]) if isinstance(rec.get("id"), str) else None
        if own is None or own.kind != kind:
            errs.append(_err("id", f"{rec.get('id')!r} 不是 {kind} 的编号", "编号由工具分配"))
        project_level = own is not None and _requirement_level(rec["id"]) is False
    for f, spec in fields.items():
        v = rec.get(f)
        if v is None or v == "" or (v == [] and spec.type in _LIST_TYPES):
            if spec.required:
                errs.append(_err(f, "必填且不能为空", "补上内容"))
        elif spec.type in _LIST_TYPES and not isinstance(v, list):
            errs.append(_err(f, "应为列表", "改为 JSON 数组"))
        elif spec.type == "date":
            if not (isinstance(v, str) and _ISO_DATE.fullmatch(v)):
                errs.append(_err(f, f"{v!r} 不是 YYYY-MM-DD", "日期由工具填写"))
        elif spec.type == "bool":
            if not isinstance(v, bool):
                errs.append(_err(f, "应为布尔值", "改为 true / false"))
        elif spec.type == "enum":
            _enum(rec, f, spec.choices, errs)
        elif spec.type in ("ref", "refs"):
            for x in v if spec.type == "refs" else [v]:
                _check_ref(f, x, rec, project_level, spec.kinds, known, errs)
        elif spec.type == "steps":
            _check_steps(f, v, spec.cap, errs)
        elif spec.type == "rules":
            _check_rules(f, v, spec.cap, errs)
        elif spec.type == "text":
            _check_text(f, v, spec.cap, errs)
        elif spec.type == "texts":
            for n, x in enumerate(v, 1):
                _check_text(f"{f}[{n}]", x, spec.cap, errs)
        if spec.type in _TEXT_TYPES:
            for label, s in _strings(f, v):
                for rid in _text_refs(f, s):
                    _check_ref(label, rid, rec, project_level, _TARGET_KINDS if f == "target_id" else None, known, errs)
                _check_rule_refs(kind, rec, label, s, known, errs)
    for f, value, needed in _NEEDS.get(kind, ()):
        if rec.get(f) == value:
            errs += [_err(x, f"{f}={value} 时必填", "补上内容") for x in needed if not rec.get(x)]
    if kind == "req" and rec.get("type") == "非功能":
        errs += [_err(x, "非功能需求不写这一项", "删掉它；使用者能完成的事有变化就改 type 为 功能") for x in _FUNCTIONAL_ONLY if rec.get(x)]
    if kind == "ac":
        _check_ac(rec, known, errs)
    if kind == "task":
        _check_task(rec, known, errs)
    return errs


_SHAPES = {"text": "文字", "texts": "文字列表", "bool": "true / false", "enum": "取值", "ref": "编号", "refs": "编号列表",
           "steps": '列表，每步 {"text"}；改已有步骤时带上原 key', "rules": '列表，每条 {"name", "text"} 或 {"name", "columns", "rows"}',
           "date": "工具填写", "tool": "工具填写"}


def _describe_field(kind: str, f: str, spec: Field) -> str:
    parts = [_SHAPES[spec.type] + (" " + " / ".join(spec.choices) if spec.choices else "")
             + (" " + " / ".join(ids.by_kind(k).prefix for k in spec.kinds) if spec.kinds else "")]
    if not tool_owned(kind, f):
        default = _DEFAULTS.get(kind, {}).get(f)
        parts.append("默认 false" if default is False else f"默认 {default}" if default else "必填" if spec.required else "可空")
        parts += [f"{on}={value} 时必填" for on, value, needed in _NEEDS.get(kind, ()) if f in needed]
        if kind == "req" and f in _FUNCTIONAL_ONLY:
            parts.append("只有功能需求能写")
        if kind == "task" and f in TASK_SET.values():
            parts.append("建卡后用 `keel task set` 改")
        if kind == "task" and f == "ext_review_state":
            parts.append("review_profile 为 guarded / audit 的卡已完成时必须是 EXT_REVIEWED")
        if spec.cap:
            parts.append(f"≤{spec.cap} 字")
        if f == "target_id":
            parts.append("需求分支名、已有的 BUG / ADR 编号，或已有的 patterns/<短名>.md")
        if kind == "ac" and f in ("at", "condition", "response"):
            parts.append({"at": "所属 REQ 的步骤键", "condition": "以 " + " / ".join(_AC_LEADS) + " 开头",
                          "response": "不以「应」开头"}[f])
    elif spec.type == "enum":
        parts.append("工具填写")
    return f"{f}：" + "，".join(parts)


def describe(kind: str) -> str:
    lines = [_describe_field(kind, f, spec) for f, spec in FIELDS[kind].items()]
    if ids.by_kind(kind).numbering == "dated":
        lines.append("slug：只在新建时给，必填，3–40 个小写字母、数字或连字符，用来组成编号")
    return "\n".join(lines)
