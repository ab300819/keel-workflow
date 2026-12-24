"""通用记录命令 add / set / rm / get / list：由 ids 的登记表和 schema 的字段表驱动。"""
from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Callable
from datetime import date
from typing import Any

from . import ids, layout, schema, store
from .common import dump, write_session
from .store import KeelError, Project

_REF_NAME = re.compile(r"@[\w-]+")
# list 默认显示的列；ac 的句子、question 的天数另算
_COLUMNS = {
    "goal": ("priority", "milestone", "title"), "milestone": ("acceptance", "goal"), "req": ("goal", "type", "title"),
    "ac": ("req", "at"), "question": ("status", "question"), "case": ("level", "acs", "scenario"),
    "task": ("status", "title"), "bug": ("status", "severity", "title"), "adr": ("status", "title"),
    "backlog": ("status", "note"), "log": ("closed_at", "result", "requirement", "title", "summary"),
}


def _dir_rel(k: ids.Kind) -> str:
    return "docs/devdocs/" + k.rel_dir


def _path(project: Project, k: ids.Kind, rid: str) -> str:
    return os.path.join(project.root, _dir_rel(k), rid + ".json")


def _read(path: str, rid: str) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return _loads(f.read(), rid)


def _loads(text: str, rid: str) -> dict[str, Any]:
    """内容不是对象、或 id（功能日志是台账提交）与文件名不符时抛 ValueError。"""
    rec = json.loads(text)
    if not isinstance(rec, dict) or _name(rec) != rid:
        raise ValueError(f"id 应为 {rid}")
    return rec


def _name(rec: dict[str, Any]) -> Any:
    return rec["id"] if "id" in rec else log_name(str(rec.get("ledger_commit")))


def log_name(ledger_commit: str) -> str:
    return ledger_commit[:12]


def _stems(project: Project, k: ids.Kind) -> list[str]:
    d = os.path.join(project.root, _dir_rel(k))
    return [n[:-5] for n in (os.listdir(d) if os.path.isdir(d) else []) if n.endswith(".json") and not n.startswith(".")]


def load(project: Project, kind: str) -> tuple[dict[str, dict[str, Any]], list[str]]:
    k = ids.by_kind(kind)
    found: dict[str, dict[str, Any]] = {}
    bad: list[str] = []
    for rid in sorted(_stems(project, k), key=lambda s: (len(s), s) if k.numbering == "seq" else (0, s)):
        try:
            if k is not ids.LOG and ids.kind_of(rid) != k:
                raise ValueError
            found[rid] = _read(_path(project, k, rid), rid)
        except (ValueError, OSError):
            bad.append(f"{_dir_rel(k)}/{rid}.json")
    if k is ids.LOG:  # 文件名是提交号，没有先后
        found = dict(sorted(found.items(), key=lambda x: str(x[1].get("closed_at"))))
    return found, bad


def find(project: Project, rid: str) -> dict[str, Any] | None:
    k = ids.kind_of(rid)
    if k is None:
        return None
    try:
        return _read(_path(project, k, rid), rid)
    except FileNotFoundError:
        return None
    except (ValueError, OSError) as e:
        raise KeelError(f"{_dir_rel(k)}/{rid}.json 读不出：{e}", 3) from None


def _kind_of(rid: str) -> ids.Kind:
    k = ids.kind_of(rid)
    if k is None:
        raise KeelError(f"编号格式不对：{rid!r}，应为 " + "、".join(
            x.prefix + ("-<数字>" if x.numbering == "seq" else "-<日期>-<短名>") for x in ids.KINDS), 2)
    return k


def _in_state(k: ids.Kind) -> bool:
    return k.rel_dir.startswith("state/")


def must_find(project: Project, rid: str) -> dict[str, Any]:
    _kind_of(rid)
    rec = find(project, rid)
    if rec is None:
        raise KeelError(f"{rid} 不存在", 1)
    return rec


def _parse(data: bytes) -> Any:
    if not data.strip():
        raise KeelError("标准输入是空的，应为 JSON", 2)
    try:
        return json.loads(data)
    except ValueError as e:
        raise KeelError(f"标准输入不是合法 JSON：{e}", 2) from None


def parse_items(data: bytes, kind: str | None) -> list[dict[str, Any]]:
    raw = _parse(data)
    items = [raw] if isinstance(raw, dict) else raw
    if not isinstance(items, list) or not items:
        raise KeelError("标准输入应为一个 JSON 对象，或非空的对象数组", 2)
    for n, item in enumerate(items, 1):
        if not isinstance(item, dict):
            raise KeelError(f"第 {n} 条应为 JSON 对象，未写入任何记录", 2)
        if kind and item.setdefault("kind", kind) != kind:
            raise KeelError(f"第 {n} 条 `kind`：{item['kind']!r} 与命令里的 {kind} 不一致；混合写入时命令里不写类型", 2)
    return items


def parse_patch(data: bytes) -> dict[str, Any]:
    patch = _parse(data)
    if not isinstance(patch, dict) or not patch:
        raise KeelError("标准输入应为 JSON 对象，至少给一个要改的字段", 2)
    return patch


def _save(project: Project, meta: dict[str, Any], counters: dict[str, int], recs: list[dict[str, Any]]) -> None:
    """先全部序列化再落盘；计数器最先写，中途崩溃只会跳号，不会重号。"""
    files = [(f"{_dir_rel(_kind_of(r['id']))}/{r['id']}.json", dump(r)) for r in recs]
    if counters != meta.get("counters", {}):
        files.insert(0, (store.STATE_META, dump({**meta, "counters": counters})))
    for rel, data in files:
        store.write_atomic(project, rel, data)


def _save_new(project: Project, meta: dict[str, Any], counters: dict[str, int], recs: list[dict[str, Any]]) -> None:
    """中途写失败就撤回本批已写的记录，免得留下悬空引用；计数器不退，只跳号。"""
    before = project.manifest()
    try:
        _save(project, meta, counters, recs)
    except Exception as e:
        left = store.withdraw(project, [f"{_dir_rel(_kind_of(r['id']))}/{r['id']}.json" for r in recs], before)
        state = "这些记录没能撤回：" + "、".join(left) if left else "未写入任何记录"
        raise KeelError(f"写入失败，{state}。原因：{e}", 3) from e


def _next(counters: dict[str, int], key: str, used: list[int]) -> int:
    """计数器意外落后时（如合并时取错一边）以现有编号为下限，⛔ 不覆盖已有记录。"""
    counters[key] = max([counters.get(key, 0), *used]) + 1
    return counters[key]


def _assign_step_keys(rid: str, steps: Any, old: list[str], counters: dict[str, int]) -> tuple[Any, list[str]]:
    """不带 key 的是新步骤，分配新键；形状不对的原样留给 schema.validate 报。"""
    if not isinstance(steps, list):
        return steps, []
    out: list[Any] = []
    errs: list[str] = []
    for n, s in enumerate(steps, 1):
        if isinstance(s, dict) and s.get("key") is None:
            s = {**s, "key": f"s{_next(counters, rid + '/s', [int(k[1:]) for k in old])}"}
        elif isinstance(s, dict) and s["key"] not in old:
            errs.append(f"`steps[{n}].key`：{s['key']!r} 不是已有的步骤键；步骤键由工具分配，新步骤不要写 key")
        out.append(s)
    return out, errs


def _tool_field_errors(kind: str, given: dict[str, Any]) -> list[str]:
    return [f"`{f}`：由工具填写；删掉它" for f in given if schema.tool_owned(kind, f)]


def _new_card_errors(given: dict[str, Any]) -> list[str]:
    """完成门和路径检查都在 `keel task set` 里，建卡不能绕过去。"""
    skipped = [f for f in ("status", "record") if given.get(f) not in (None, "", schema.blank("task")[f])]
    return [f"`{f}`：建卡时不能给；建好后用 `keel task set` 写" for f in skipped]


def _pattern_errors(project: Project, target: Any) -> list[str]:
    """target_id 写成 patterns/ 路径时文件要在。只在写入时查：以后删掉经验文件，不该让旧记录变得不合法。"""
    if not (isinstance(target, str) and target.startswith("patterns/")):
        return []
    if layout.match(layout.load_layout(), target) and os.path.isfile(os.path.join(project.devdocs, target)):
        return []
    return [f"`target_id`：docs/devdocs/{target} 不存在；先写好这份经验，路径形如 patterns/<短名>.md"]


def _fail(errs: list[str]) -> None:
    if errs:
        raise KeelError("校验失败，未写入任何记录：\n" + "\n".join(errs), 1)


def add(project: Project, items: list[dict[str, Any]], presets: list[dict[str, Any]] | None = None) -> list[str]:
    given = [item.get("kind") for item in items]
    with write_session(project, requirement=any(_in_state(k) for k in ids.KINDS if k.kind in given)):
        recs, meta, counters = prepare(project, items, presets)
        _save_new(project, meta, counters, list(recs.values()))
    return list(recs)


def prepare(project: Project, items: list[dict[str, Any]], presets: list[dict[str, Any]] | None = None,
            ) -> tuple[dict[str, dict[str, Any]], dict[str, Any], dict[str, int]]:
    """分配编号并整组校验，不写盘。返回（编号 -> 记录，与 items 同序；需求元数据；新的计数器）。
    presets 只给迁移用：与 items 逐条对应，是平时由工具填、不许输入的字段；给了 created_at 就用它组成编号。"""
    today = date.today().isoformat()
    meta = project.requirement() or {}
    # 没提交的 state/ 会跟着切回主分支，那里登记的不属于这个需求；子 worktree 里登记的仍属于它
    source = None if store.on_main_branch(project) else meta.get("branch")
    counters: dict[str, int] = dict(meta.get("counters", {}))
    taken = {k.kind: set(_stems(project, k)) for k in ids.KINDS}
    names: dict[str, str] = {}                   # @名字 -> 编号
    step_names: dict[str, tuple[str, str]] = {}  # @名字 -> (REQ 编号, 步骤键)
    recs: dict[str, dict[str, Any]] = {}
    at: dict[str, str] = {}
    errs: list[str] = []

    def named(where: str, item: dict[str, Any]) -> str | None:
        """取出并检查 ref；同一批里名字不能重复。"""
        name = item.pop("ref", None)
        if name is None:
            return None
        if not isinstance(name, str) or not _REF_NAME.fullmatch(name):
            errs.append(f"{where}：{name!r} 格式不对；写成 @名字")
        elif name in names or name in step_names:
            errs.append(f"{where}：{name} 重复；同一批里每个名字只用一次")
        else:
            return name
        return None

    for n, raw in enumerate(items, 1):
        item, kind = dict(raw), raw.get("kind")
        preset = presets[n - 1] if presets else {}
        item.pop("kind", None)
        try:
            if not isinstance(kind, str):
                raise KeelError("没写类型，可用：" + " / ".join(k.kind for k in ids.KINDS))
            k = ids.by_kind(kind)
            if k is ids.LOG:
                raise KeelError(ids.LOG_READONLY)
        except KeelError as e:
            errs.append(f"第 {n} 条 `kind`：{e}")
            continue
        if k.numbering == "seq":
            used = [int(s.rpartition("-")[2]) for s in taken[kind] if ids.kind_of(s) == k]
            rid = f"{k.prefix}-{_next(counters, k.prefix, used)}"
        else:
            slug = item.pop("slug", "")
            try:
                if not isinstance(slug, str):
                    raise KeelError(f"应为字符串，现在是 {slug!r}")
                rid = ids.dated_id(k.prefix, preset.get("created_at", today), slug, taken[kind])
            except KeelError as e:
                errs.append(f"第 {n} 条 `slug`：{e}")
                continue
        taken[kind].add(rid)
        at[rid] = f"第 {n} 条（{kind}）"
        if name := named(f"第 {n} 条 `ref`", item):
            names[name] = rid
        errs += [f"{at[rid]} {e}" for e in _tool_field_errors(kind, item)]
        if kind == "task":
            errs += [f"{at[rid]} {e}" for e in _new_card_errors(item)]
        if kind == "req" and isinstance(item.get("steps"), list):
            steps = [dict(s) if isinstance(s, dict) else s for s in item["steps"]]
            refs = [named(f"第 {n} 条 `steps[{i}].ref`", s) if isinstance(s, dict) else None
                    for i, s in enumerate(steps, 1)]
            item["steps"], step_errs = _assign_step_keys(rid, steps, [], counters)
            errs += [f"{at[rid]} {e}" for e in step_errs]
            for i, name in enumerate(refs):
                if name and name in step_names:
                    errs.append(f"第 {n} 条 `steps[{i + 1}].ref`：{name} 重复；同一批里每个名字只用一次")
                elif name:
                    step_names[name] = (rid, item["steps"][i]["key"])
        rec = schema.blank(kind)
        rec.update({f: schema.clean(kind, f, v) for f, v in item.items()})
        rec.update(id=rid, created_at=today, updated_at=today)
        if "requirement" in schema.FIELDS[kind]:
            rec["requirement"] = source
        rec.update(preset)
        recs[rid] = rec
    _fail(errs)

    for rid, rec in recs.items():
        kind = _kind_of(rid).kind
        errs += [f"{at[rid]} {e}" for e in schema.step_name_errors(kind, rec, names, step_names)]
        for f, spec in schema.FIELDS[kind].items():
            if spec.type == "ref" and isinstance(rec[f], str):
                rec[f] = names.get(rec[f], rec[f])
            elif spec.type == "refs" and isinstance(rec[f], list):
                rec[f] = [names.get(x, x) if isinstance(x, str) else x for x in rec[f]]
            else:
                rec[f] = schema.replace_names(kind, f, rec[f], names)
        if kind == "ac" and isinstance(rec["at"], str):
            owner, key = step_names.get(rec["at"], (None, None))
            if key and owner == rec["req"]:
                rec["at"] = key  # 别的 REQ 的步骤名不替换，由校验报出

    def known(r: str) -> dict[str, Any] | None:
        return recs.get(r) or find(project, r)

    cards = {rid: rec for rid, rec in recs.items() if _kind_of(rid).kind == "task"}
    for rec in cards.values():
        rec["batch"] = schema.task_batch(rec, known)
    for rid, rec in recs.items():
        errs += [f"{at[rid]} {e}" for e in schema.validate(_kind_of(rid).kind, rec, known)]
        errs += [f"{at[rid]} {e}" for e in _pattern_errors(project, rec.get("target_id"))]
    _fail(errs)
    if cards:  # 已有的卡依赖不到新卡，环只可能在这一批里
        from . import tasks  # 延迟导入：它依赖本模块
        _fail(["依赖成环：" + ln for ln in tasks.cycle_report(cards)])
    return recs, meta, counters


def _load_index(project: Project, k: ids.Kind, files: dict[str, bytes]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    found: dict[str, dict[str, Any]] = {}
    bad: list[str] = []
    for rel, data in files.items():
        d, name = os.path.split(rel)
        if d != _dir_rel(k) or not name.endswith(".json") or name.startswith("."):
            continue
        rid = name[:-5]
        try:
            if k is not ids.LOG and ids.kind_of(rid) != k:
                raise ValueError
            found[rid] = _loads(data.decode("utf-8"), rid)
        except ValueError:
            bad.append(rel)
    return found, bad


def validate_dir(project: Project, top: str, source: str) -> list[str]:
    """重查 top（state/ 或 records/ 的路径）下全部记录的字段与引用：两边各自合法的改动，git 能干净合出悬空引用；
    成组写入中途被强杀也会留下。source："index"（提交与合并用）或 "worktree"（会话启动用）。"""
    tops = (top,) if top == store.RECORDS_REL else store.PROTECTED  # 需求级记录可以引用项目级的，反过来不行
    files = store.index_files(project, tops) if source == "index" else {}
    recs: dict[str, dict[str, Any]] = {}
    own: list[tuple[str, str]] = []  # (类型, 编号)
    errs: list[str] = []
    for k in (*ids.KINDS, ids.LOG):
        if not _dir_rel(k).startswith(tops):
            continue
        found, bad = _load_index(project, k, files) if source == "index" else load(project, k.kind)
        recs.update(found)
        if _dir_rel(k).startswith(top):
            own += [(k.kind, rid) for rid in found]
            errs += [f"{rel}：读不出，或编号与文件名不符" for rel in bad]
    for kind, rid in own:
        who = f"{_dir_rel(ids.LOG)}/{rid}.json" if kind == "log" else rid
        errs += [f"{who} {e}" for e in schema.validate(kind, recs[rid], recs.get)]
    return errs


def referrers(project: Project, rid: str) -> list[str]:
    """引用了 rid 的记录，含正文里提到的；功能日志给路径。有记录读不出时拒绝回答，免得漏报。"""
    out: list[str] = []
    for k in (*ids.KINDS, ids.LOG):
        found, bad = load(project, k.kind)
        if bad:
            raise KeelError("有记录读不出，无法确认引用关系，先修好：" + "、".join(bad), 3)
        out += [f"{_dir_rel(k)}/{r}.json" if k is ids.LOG else r
                for r, rec in found.items() if r != rid and rid in schema.refs_in(k.kind, rec)]
    return out


def update(project: Project, rid: str, patch: dict[str, Any], *, parked_only: bool = False) -> None:
    """parked_only：暂缓项已迁出时什么都不许改；否则只拦改状态，留出修悬空引用的路。"""
    kind = _kind_of(rid).kind
    with write_session(project, requirement=_in_state(_kind_of(rid))):
        old = must_find(project, rid)
        meta = project.requirement() or {}
        counters: dict[str, int] = dict(meta.get("counters", {}))
        errs = _tool_field_errors(kind, patch)
        if kind == "task":
            errs += [f"`{f}`：流程字段，用 `keel task set {rid}` 改" for f in patch if f in schema.TASK_SET.values()]
        rec = {**old, **{f: schema.clean(kind, f, v) for f, v in patch.items()}}
        if kind == "backlog" and old.get("status") != "parked" and (parked_only or rec.get("status") != old.get("status")):
            raise KeelError(f"{rid} 当前为 {old.get('status')}，只能从 parked 迁出", 1)
        if kind == "req" and "steps" in patch:
            rec["steps"], step_errs = _assign_step_keys(rid, rec["steps"], [s["key"] for s in old["steps"]], counters)
            errs += step_errs
        if kind == "ac" and rec["req"] != old["req"] and old["at"] and "at" not in patch:
            errs.append("`at`：原来的步骤键属于 " + old["req"] + "；改 req 时一起给 at，针对整个流程就写 null")
        rec["updated_at"] = date.today().isoformat()

        def known(r: str) -> dict[str, Any] | None:
            return rec if r == rid else find(project, r)

        if kind == "task":
            rec["batch"] = schema.task_batch(rec, known)
        errs += schema.validate(kind, rec, known)
        if "target_id" in patch:
            errs += _pattern_errors(project, rec["target_id"])
        others = {r: must_find(project, r) for r in referrers(project, rid) if ids.kind_of(r)}  # 功能日志只要求编号存在
        moved: dict[str, dict[str, Any]] = {}
        parent = {"req": "goal", "ac": "req"}.get(kind)
        if parent and rec[parent] != old[parent]:  # 换了 F：引用它的卡跟着换审查组
            for tid, card in load(project, "task")[0].items():
                if (batch := schema.task_batch(card, known)) != card.get("batch") or len(schema.task_goals(card, known)) > 1:
                    moved[tid] = {**card, "batch": batch, "updated_at": rec["updated_at"]}
        for other, orec in {**others, **moved}.items():  # 删步骤、改规则名会让引用方失效；只报这次改动造成的
            okind = _kind_of(other).kind
            before = schema.validate(okind, must_find(project, other), lambda r: find(project, r))
            errs += [f"会让 {other} 失效 {e}" for e in schema.validate(okind, orec, known) if e not in before]
        _fail(errs)
        if kind == "task" and rec["status"] == "已完成":
            from . import tasks  # 延迟导入：它依赖本模块
            # 先写 BUG、最后写卡：中途失败时卡上还是旧引用，原样重跑能把新旧两边都算到
            tasks.sync_fix_commits(project, [*old["refs"], *rec["refs"]], {**tasks.load_all(project)[0], rid: rec})
        _save(project, meta, counters, [rec, *moved.values()])


def set_tool_field(project: Project, rid: str, field: str, value: Any) -> None:
    """工具填写的字段。调用方须在 write_session 里。"""
    rec = {**must_find(project, rid), field: value, "updated_at": date.today().isoformat()}
    store.write_atomic(project, f"{_dir_rel(_kind_of(rid))}/{rid}.json", dump(rec))


def remove(project: Project, rid: str) -> str | None:
    """删除记录；它自己的正文或详情随之删除，返回该文件的路径。"""
    k = _kind_of(rid)
    if k.kind == "task":
        raise KeelError(f"任务卡不删：不做了用 `keel task set {rid} --status 已取消 --cancel-reason \"<原因>\"`", 2)
    from . import doc  # 延迟导入：它依赖本模块
    with write_session(project, requirement=_in_state(k)):
        own = doc.own_path(must_find(project, rid))
        if own in [doc.own_path(r) for x in doc.DOCS.values() if x.field for i, r in load(project, x.record)[0].items() if i != rid]:
            own = None  # 一份旧文件拆成的几条记录共用正文，留给还在的；ADR 和暂缓项之间也会共用
        users = referrers(project, rid) + [m for m in doc.mentions(project, rid) if m.rpartition(":")[0] != own]
        if logs := [u for u in users if u.startswith(_dir_rel(ids.LOG) + "/")]:
            raise KeelError(f"{rid} 被 {'、'.join(logs)} 引用，未删除；被功能日志引用的记录保留不删", 1)
        if users:
            raise KeelError(f"{rid} 被 {'、'.join(users)} 引用，未删除；先改掉或删掉引用方", 1)
        rel = f"{_dir_rel(k)}/{rid}.json"
        path = os.path.join(project.root, own) if own else ""
        if own is None or not os.path.lexists(path):
            _delete(rid, lambda: store.remove(project, rel))
            return None
        if store._git(project.root, "status", "--porcelain", "--ignored", "--", own) != b"":
            raise KeelError(f"{own} 有没提交的内容，删了找不回来，未删除；先提交再重跑", 1)
        if store.hidden_files(project, own):
            raise KeelError(f"{own} 让 git 不看改动，删了可能取不回来，未删除；{store.UNHIDE}", 1)
        try:
            with open(path, "rb") as f:
                text = f.read()
        except OSError as e:
            raise KeelError(f"{own} 读不出，未删除：{e.strerror}", 3) from None
        _delete(rid, lambda: os.remove(path))
        try:
            _delete(rid, lambda: store.remove(project, rel))
        except KeelError:
            store.write_atomic(project, own, text, record=False)
            raise
        return own


def _delete(rid: str, fn: Callable[[], None]) -> None:
    try:
        fn()
    except OSError as e:
        raise KeelError(f"{rid} 删不掉，未删除：{e.filename} {e.strerror}", 3) from None


def get(project: Project, rid: str) -> str:
    return dump(must_find(project, rid)).decode("utf-8").rstrip("\n")


def _matches(rec: dict[str, Any], filters: dict[str, str]) -> bool:
    def shown(v: Any) -> Any:
        return str(v).lower() if isinstance(v, bool) else v

    return all(want in v if isinstance(v := rec.get(f), list) else shown(v) == want for f, want in filters.items())


def _line(kind: str, rec: dict[str, Any], guard: bool) -> str:
    cols = ("title", "constrains") if guard else _COLUMNS[kind]
    vals = [_name(rec), *("、".join(map(str, v)) if isinstance(v := rec.get(c), list) else v for c in cols)]
    if kind == "ac":
        vals.append(schema.ac_sentence(rec))
    elif kind == "question" and rec.get("status") == "待确认":
        vals.append(f"已挂 {(date.today() - date.fromisoformat(rec['created_at'])).days} 天")
    return " · ".join("" if v is None else str(v) for v in vals)


def scan_line(found: dict[str, dict[str, Any]], bad: list[str]) -> str:
    return f"# 扫描 {len(found) + len(bad)} 个文件，无法识别 {len(bad)} 个：" + "、".join(bad)


def list_lines(project: Project, kind: str, filters: dict[str, str], as_json: bool, guard: bool = False) -> list[str]:
    if guard and kind != "adr":
        raise KeelError("--guard 只用于 `keel list adr`", 2)
    for f, want in filters.items():
        spec = schema.FIELDS[kind].get(f)
        if spec is None:
            raise KeelError(f"{kind} 没有字段 {f}，字段见 `keel schema {kind}`", 2)
        if spec.choices and want not in spec.choices:
            raise KeelError(f"`{f}` 没有取值 {want!r}，可用：" + " / ".join(spec.choices), 2)
    found, bad = load(project, kind)
    recs = [r for r in found.values() if _matches(r, filters)
            and (not guard or (r.get("status") == "已采纳" and r.get("constrains")))]
    tail = scan_line(found, bad)
    if as_json:
        if bad:
            print(tail, file=sys.stderr)
        return [json.dumps(recs, ensure_ascii=False, indent=2, sort_keys=True)]
    return [_line(kind, r, guard) for r in recs] + [tail]
