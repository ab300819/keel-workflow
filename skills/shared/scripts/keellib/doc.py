"""论述型 md：按固定骨架新建、检查标题与引用、把超限的章节拆到分册。"""
from __future__ import annotations

import os
import re
from collections.abc import Container
from datetime import date
from typing import Any, NamedTuple

from . import ids, layout, records, schema, store
from .common import write_session
from .store import KeelError, Project

TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates")
PREFIX = "docs/devdocs/"
UNCHECKED = ("archive/", "audit/")  # 历史档案；外审材料是工具和外部模型的产物


class Doc(NamedTuple):
    path: str               # docs/devdocs/ 下；寿命与分册查布局清单
    record: str = ""        # 附属于哪种记录
    field: str = ""         # 建好后把路径填进该记录的这个字段


# 类型 -> 位置，只列在这里；骨架是 templates/<类型>.md
DOCS = {
    "requirements": Doc("01-requirements.md"),
    "design": Doc("02-system-design.md"),
    "test-cases": Doc("03-test-cases.md"),
    "verify-report": Doc("verify-report.md"),
    "readiness-report": Doc("readiness-report.md"),
    "test-report": Doc("05-test-report.md"),
    "refactor-audit": Doc("05-refactor-audit.md"),
    "refactor-plan": Doc("05-refactor-plan.md"),
    "refactor-rewrite": Doc("05-refactor-rewrite.md"),
    "refactor-report": Doc("05-refactor-report.md"),
    "progress-report": Doc("00-progress-report.md"),
    "baseline": Doc("00-baseline.md"),
    "retrofit-report": Doc("00-retrofit-report.md"),
    "pattern": Doc("patterns/{slug}.md"),
    "adr": Doc("adr/{id}.md", "adr", "body"),
    "backlog-detail": Doc("backlog/{id}.md", "backlog", "detail"),
}

_FRONT = re.compile(r"\A---[ \t]*\r?\n.*?^---[ \t]*\r?\n", re.DOTALL | re.MULTILINE)
_SECTION = re.compile(r"^<!-- keel:section (.+?) (required|optional) -->[ \t]*\r?\n(?:[ \t]*\r?\n)*"
                      r"(#{1,6})[ \t].*?(?:\n|\Z)", re.MULTILINE)
_HEADING = re.compile(r"#{1,6}(?:\s|$)")
_INDEX = re.compile(r"^正文见 \[([^\]/\n]+\.md)\]\(\1\)。[ \t]*\r?$", re.MULTILINE)  # split 在主文件留下的索引行
_TOKEN = re.compile(r"\{(title|requirement|date|id)\}")


class Section(NamedTuple):
    name: str
    required: bool
    heading: str  # 整行，如 `## 3. 接口契约`
    start: int    # 标记行开头
    body: int     # 标题行之后
    end: int      # 下一个 keel 标记（章节或生成区）


def _sections(text: str) -> list[Section]:
    masked = ids.strip_code(text)  # 代码里的标记不算
    out = []
    for m in _SECTION.finditer(masked):
        stop = masked.find("<!-- keel:", m.end())  # 不看标题：正文里可以有任意级别的标题
        out.append(Section(m[1], m[2] == "required", text[m.start(3):m.end()].strip(), m.start(), m.end(),
                           len(text) if stop < 0 else stop))
    return out


def _is_empty(body: str, skeleton: str, name: str) -> bool:
    """只剩小标题、注释和骨架 name 章节自带的 <提示> 也算空。"""
    hints = [line for s in _sections(skeleton) if s.name == name
             for line in map(str.strip, skeleton[s.body:s.end].splitlines()) if line.startswith("<") and line.endswith(">")]
    for m in reversed(list(ids.COMMENT.finditer(ids.strip_code(body)))):  # 代码里的 <!-- 不是注释
        body = body[:m.start()] + body[m.end():]
    return all(not s or s in hints or _HEADING.match(s) for s in map(str.strip, body.splitlines()))


def _split_to(body: str) -> str | None:
    """章节已拆走时返回分册的文件名。"""
    m = _INDEX.search(ids.COMMENT.sub(ids.blank, ids.strip_code(body)))
    return m[1] if m else None


def _template(kind: str) -> str | None:
    try:
        with open(os.path.join(TEMPLATES, kind + ".md"), encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def _kind_at(rel_dd: str) -> str | None:
    if rel_dd.startswith("patterns/"):
        return "pattern"
    rid = os.path.basename(rel_dd)[:-3]
    own = ids.kind_of(rid)
    return next((kind for kind, d in DOCS.items() if d.path.replace("{id}", rid) == rel_dd
                 and (not d.record or (own is not None and own.kind == d.record))), None)


def _relpath(project: Project, relpath: str) -> str:
    return os.path.relpath(os.path.join(project.root, relpath), project.root)


def lifetime(rel: str) -> str | None:
    """rel 相对项目根；不归本模块检查的文件为 None。"""
    rel_dd = rel[len(PREFIX):]
    if not rel.startswith(PREFIX) or not rel.endswith(".md") or rel_dd.startswith(UNCHECKED):
        return None
    return layout.lifetime_of(schema._layout_rows(), rel_dd)


def _ref_problem(project: Project, rid: str, project_level: bool, index: Container[str] | None) -> str | None:
    if project_level and schema._requirement_level(rid):
        return f"{rid} 是需求级编号，收尾后就不存在，项目级文档不得引用；写需求分支名，历史字面量放进反引号"
    try:
        exists = records.find(project, rid) is not None
    except KeelError:
        exists = True  # 记录在但读不出，由 K1 和记录校验报
    k = ids.kind_of(rid)
    if index is not None and k is not None and f"{PREFIX}{k.rel_dir}/{rid}.json" in index:
        return None
    if not exists:
        return f"{rid} 不存在；改为已有编号，不是引用就放进反引号"
    return None if index is None else f"{rid} 的记录没有暂存；和本文件一起 git add"


def _prose(text: str) -> str:
    """手写正文，其余换成等长空白。开头的分支名可能形如编号；生成区来自已校验的记录。"""
    return store.GENERATED.sub(ids.blank, ids.strip_code(_FRONT.sub(ids.blank, text)))


def _read(project: Project, rel: str) -> str:
    try:
        with open(os.path.join(project.root, rel), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError as e:
        raise KeelError(f"{rel} 读不出：{e.strerror}", 3) from None


def _all(project: Project) -> list[str]:
    """工作区里全部论述文档。"""
    return sorted(rel for d, _, names in os.walk(project.devdocs) for n in names
                  if lifetime(rel := os.path.relpath(os.path.join(d, n), project.root)))


def ref_lines(text: str, rids: Container[str]) -> list[tuple[int, str]]:
    """手写正文里引用 rids 的地方：（行号，编号）。"""
    return sorted({(text.count("\n", 0, m.start()) + 1, m[0]) for m in ids.iter_refs(_prose(text)) if m[0] in rids})


def mentions(project: Project, rid: str) -> list[str]:
    """工作区的论述文档里引用 rid 的地方，`文件:行号`。"""
    return [f"{rel}:{n}" for rel in _all(project) if rid in (text := _read(project, rel)) for n, _ in ref_lines(text, (rid,))]


def own_path(rec: dict[str, Any]) -> str | None:
    """附属于这条记录的正文或详情；没有为 None。只看记录里登记的：迁移来的沿用旧文件名，不能按编号推。"""
    return next((rec[d.field] for d in DOCS.values() if d.field and rec.get(d.field)), None)


def _volume_gap(project: Project, volume: str, want: Section, skeleton: str, staged: bool) -> str | None:
    """拆到分册的章节空在哪里；有正文返回 None。staged：读暂存区里的分册。"""
    text = store.head_text(project, volume, ref="") if staged else \
        _read(project, volume) if os.path.lexists(os.path.join(project.root, volume)) else None
    if text is None:
        return "不存在"
    same = [s for s in _sections(text) if s[:3] == want[:3]]
    if not same:
        return "里没有这一节，标记与标题要和骨架一致"
    return "里只剩标题" if all(_is_empty(text[s.body:s.end], skeleton, want.name) for s in same) else None


def check_text(project: Project, rel: str, text: str, index: Container[str] | None = None) -> tuple[list[str], list[str]]:
    """（拦截、警告）。index：检查暂存内容时给暂存区的记录路径，引用的记录在不在以它为准。"""
    life = lifetime(rel)
    if life is None:
        return [], []
    blocks: list[str] = []
    warns: list[str] = []
    kind = _kind_at(rel[len(PREFIX):]) or ""
    skeleton = _template(kind) or ""
    have = _sections(text) if skeleton else []
    if kind == "pattern" and not have:
        skeleton = ""  # patterns/ 下也有自由格式的，一个标记都没有的不按骨架查
    for want in _sections(skeleton):
        if not want.required:
            continue
        same = [s for s in have if s[:3] == want[:3]]
        if len(same) != 1:
            blocks.append(f"必填章节「{want.name}」的标记或标题缺失、被改或重复；应恰好有一处相邻两行 "
                          f"`<!-- keel:section {want.name} required -->` 与 `{want.heading}`")
            continue
        body = text[same[0].body:same[0].end]
        if name := _split_to(body):
            volume = f"{os.path.dirname(rel)}/{name}"
            if gap := _volume_gap(project, volume, want, skeleton, index is not None):
                warns.append(f"必填章节「{want.name}」还是空的：正文拆到了 {volume}，它{gap}")
        elif _is_empty(body, skeleton, want.name):
            warns.append(f"必填章节「{want.name}」还是空的")
    blocks += [p for rid in ids.find_refs(_prose(text)) if (p := _ref_problem(project, rid, life == "项目", index))]
    return blocks, warns


def check(project: Project, relpath: str | None) -> tuple[list[str], list[str]]:
    """（拦截、警告），查工作区；relpath 为 None 时查全部论述文档。"""
    if relpath is None:
        rels = _all(project)
    else:
        rels = [_relpath(project, relpath)]
        if lifetime(rels[0]) is None:
            raise KeelError(f"{relpath} 不在检查范围：只查布局清单登记的 {PREFIX} 下的 md，archive/ 与 audit/ 除外", 2)
    blocks: list[str] = []
    warns: list[str] = []
    for rel in rels:
        found = check_text(project, rel, _read(project, rel))
        blocks += [f"{rel}：{p}" for p in found[0]]
        warns += [f"{rel}：{p}" for p in found[1]]
    return blocks, warns


def new(project: Project, kind: str, rid: str | None = None, slug: str | None = None) -> str:
    """按骨架新建，返回路径。附属于记录的类型要给 rid，建好后把路径填进该记录；pattern 要给短名。"""
    d, skeleton = DOCS.get(kind), _template(kind)
    if d is None or skeleton is None:
        have = " / ".join(k for k in DOCS if _template(k) is not None)
        raise KeelError(f"没有类型 {kind!r} 的骨架，可用：{have or '（还没有任何骨架）'}", 2)
    if bool(d.record) != (rid is not None):
        raise KeelError(f"{kind} 要用 --id 给出它属于哪条记录" if d.record else f"{kind} 不属于某条记录，不要给 --id", 2)
    if rid is not None and ((k := ids.kind_of(rid)) is None or k.kind != d.record):
        raise KeelError(f"--id {rid!r} 不对，应为 {ids.by_kind(d.record).prefix}-<日期>-<短名>", 2)
    if ("{slug}" in d.path) != (slug is not None):
        raise KeelError(f"{kind} 要用 --slug 给出文件短名" if slug is None else f"{kind} 的文件名是固定的，不要给 --slug", 2)
    if slug is not None:
        ids.check_slug(slug)
    rel = PREFIX + d.path.replace("{id}", rid or "").replace("{slug}", slug or "")
    with write_session(project, requirement=lifetime(rel) == "需求"):
        if os.path.lexists(os.path.join(project.root, rel)):
            raise KeelError(f"{rel} 已存在，未改动；直接编辑它的章节正文", 1)
        values: dict[str, Any] = {"date": date.today().isoformat()}
        if rid is not None:
            rec = records.must_find(project, rid)
            values.update(id=rid, title=rec.get("title") or rec.get("note"))
        elif lifetime(rel) == "需求":
            meta = project.requirement() or {}
            values.update(title=meta.get("title"), requirement=meta.get("branch"))
        else:
            values.update(title=slug or os.path.basename(store.main_checkout(project)))
        store.write_atomic(project, rel, _TOKEN.sub(lambda m: str(values[m[1]]), skeleton).encode("utf-8"), record=False)
        if rid is not None:
            try:
                records.set_tool_field(project, rid, d.field, rel)
            except Exception:
                os.remove(os.path.join(project.root, rel))  # 留着的话重跑会报已存在，记录里却没有路径
                raise
    return rel


def _volume(rel: str, slug: str) -> str:
    """分册路径。清单里分册名可以省掉主文件名末尾几段（03-test-cases.md 的分册是 03-test-unit.md）。"""
    main = rel[len(PREFIX):]
    parts = main[:-3].split("-")
    for n in range(len(parts), 0, -1):
        name = "-".join([*parts[:n], slug]) + ".md"
        row = layout.match(schema._layout_rows(), name)
        if row is not None and row.parent == main and not store.is_generated(PREFIX + name):
            return PREFIX + name
    raise KeelError(f"布局清单里没有 {main} 的分册 {slug!r}；换成 devdocs-layout.json 里 parent 为 {main} 的那几行登记的后缀，没有就先登记", 2)


def split(project: Project, relpath: str, section: str, slug: str) -> str:
    """把一个章节连同标记与标题原样搬进分册，主文件留标题与索引行；返回分册路径。"""
    rel = _relpath(project, relpath)
    life = lifetime(rel)
    if life is None:
        raise KeelError(f"{relpath} 不是布局清单里可拆分的论述文档", 2)
    volume = _volume(rel, slug)
    with write_session(project, requirement=life == "需求"):
        try:
            with open(os.path.join(project.root, rel), encoding="utf-8", newline="") as f:  # 保留原有换行
                text = f.read()
        except (OSError, UnicodeDecodeError) as e:
            raise KeelError(f"{rel} 读不出：{e}", 3) from None
        if os.path.lexists(os.path.join(project.root, volume)):
            raise KeelError(f"{volume} 已存在，未改动；换一个分册", 1)
        have = _sections(text)
        want = section.lstrip("#").strip()
        found = [s for s in have if want in (s.name, s.heading.lstrip("#").strip())]
        if len(found) != 1:
            raise KeelError(f"{rel} 里{'没有' if not found else '有多个'}章节 {section!r}，可用："
                            + ("、".join(s.name for s in have) or "无"), 2)
        s = found[0]
        if to := _split_to(text[s.body:s.end]):
            raise KeelError(f"章节「{s.name}」已经拆到 {to}，未改动；直接编辑那份分册", 1)
        if _is_empty(text[s.body:s.end], _template(_kind_at(rel[len(PREFIX):]) or "") or "", s.name):
            raise KeelError(f"章节「{s.name}」是空的，不用拆", 1)
        front = _FRONT.match(text)
        nl = "\r\n" if "\r\n" in text else "\n"
        name = os.path.basename(volume)
        store.write_atomic(project, volume, ((front[0] if front else "") + text[s.start:s.end]).encode("utf-8"), record=False)
        try:
            store.write_atomic(project, rel, f"{text[:s.body]}{nl}正文见 [{name}]({name})。{nl}{nl}{text[s.end:]}".encode(),
                               record=False)
        except Exception:
            os.remove(os.path.join(project.root, volume))  # 正文还在主文件里
            raise
    return volume
