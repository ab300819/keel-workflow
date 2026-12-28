"""旧项目一次性迁移到 state/ 与 records/。旧格式的写法只有本模块认识。

分两步：先把项目级内容写进 records/ 并删掉旧文件，合入主分支；再开需求分支，从迁移前的提交迁入没做完的部分。
每步都是 draft（抽取成草稿）→ 模型补齐 → apply（整份校验后写入）。拿不准的留空或写进报告，不猜。
"""
from __future__ import annotations

import json
import os
import re
import shlex
from collections.abc import Callable, Container, Iterable, Iterator
from contextlib import contextmanager
from datetime import date
from functools import partial
from typing import Any, NamedTuple

from . import doc, donegate, gates, ids, install, layout, records, req, schema, store, tasks
from .common import dump, write_session
from .install import PLUGIN_DIR
from .store import KeelError, Project

DRAFT = ".keel/migration-draft.json"
APPLIED = ".keel/migration-draft.applied.json"
REPORT = ".keel/migration-report.md"
REUSE = f"撤回写入之后要再用，把 {APPLIED} 改名为 {DRAFT}，再 `keel migrate --apply`"
CONVERTED = ".keel/migrated/"  # 旧 01–03 换过编号的副本，供搬正文
OLD_REPORT = "00-retrofit-report.md"
STAGES = {"项目级": "records/", "进行中的需求": "state/"}  # 草稿的 stage -> 收哪个目录的记录
HISTORY = ("archive/", "audit/migration-v3")  # 历史档案：不改写
GUIDE = "步骤见 retrofit 的 version-migration.md"

# 旧前缀 -> 新类型
PREFIXES = {"F": "goal", "FR": "req", "US": "req", "REQ": "req", "NFR": "req", "CON": "req", "M": "milestone", "AC": "ac",
            "Q": "question", "UT": "case", "IT": "case", "E2E": "case", "TC": "case", "T": "task", "TASK": "task", "BUG": "bug",
            "ADR": "adr", "INS": "backlog"}
_ID = "(?:{})-(?:[A-Z]{{1,6}}-)?[0-9]+(?:\\.[0-9]+)*[a-z]?(?:#[0-9]+)?".format("|".join(sorted(PREFIXES, key=len, reverse=True)))
_END = r"(?![A-Za-z0-9_-]|\.[0-9])"
_OLD = re.compile(rf"(?<![A-Za-z0-9_-]){_ID}{_END}")
_RANGE = re.compile(rf"(?<![A-Za-z0-9_-])([A-Z0-9]+-)([0-9]+)\s*[~～]\s*(?:\1)?([0-9]+){_END}")
# 首位像编号的，比 _ID 宽：没抽到的要写进报告，不能无声丢掉
_LIKE = re.compile(r"[*`~\[]*(?P<id>(?:(?P<known>(?i:{}))[-_ #]{{0,2}}|(?P<other>[A-Z][A-Z0-9]{{1,9}})-)[0-9](?:[A-Za-z0-9_.#-]*[A-Za-z0-9])?)".format(
    "|".join(sorted(PREFIXES, key=len, reverse=True))))

# 相对 docs/devdocs/ 的路径 -> 那里定义哪些类型
_HOMES = (
    (re.compile(r"01-[^/]*\.md|requirements/.+\.md"), ("goal", "milestone", "req", "ac", "question")),
    (re.compile(r"03-[^/]*\.md"), ("case",)),
    (re.compile(r"04-[^/]*\.md"), ("task",)),
    (re.compile(r"0[0-9]-bugfix-log[^/]*\.md|bugs/.+\.md"), ("bug",)),
    (re.compile(r"02[a-z]?-[^/]*\.md|adr/.+\.md"), ("adr",)),
    (re.compile(r"0[0-9]-insights[^/]*\.md|insights/.+\.md|backlog\.md|backlog/.+\.md"), ("backlog",)),
)
_ONE_PER_FILE = re.compile(r"(?:bugs|adr|insights|backlog)/(?:.+/)?(?!index\.md)[^/]+\.md")
# 布局清单里寿命为「需求」的之外，迁移后不再存在的文件
_RETIRED = re.compile(r"0[1-5][a-z]?-[^/]*\.md|0[0-9]-(?:insights|bugfix-log)[^/]*\.md|(?:state|bugs|insights|requirements)/.+"
                      r"|backlog\.md|adr/index\.md|00-(?:feature-log|retrofit-report)\.md")

# 迁移后删除、里面每一条都要有着落的文件
_LEDGERS = re.compile(r"0[0-9]-(?:insights|bugfix-log)[^/]*\.md|(?:bugs|insights)/.+\.md|backlog\.md")
SHOWN = 20  # 一个文件没抽到的超过这么多行，只报条数和行号

# 类型 -> 新字段 -> 旧文档里的叫法，按先后取第一个有值的
_LABELS: dict[str, dict[str, tuple[str, ...]]] = {
    "goal": {"title": ("标题", "功能点", "名称", "子功能描述", "目标", "描述"), "priority": ("优先级",),
             "milestone": ("归属里程碑", "里程碑"), "origin": ("来源",)},
    "milestone": {"goal": ("标题", "目标")},
    "req": {"title": ("标题", "期望", "我希望", "用户故事", "需求描述", "约束", "指标", "描述"), "actor": ("角色", "作为")},
    "ac": {"verify": ("验证方式",), "tier": ("档",)},
    "question": {"question": ("标题", "问题", "描述"), "owner": ("归属",), "impact": ("影响", "下游影响")},
    "case": {"scenario": ("测试场景", "场景", "用例", "测试内容", "标题", "测试", "操作步骤", "测试步骤", "描述"),
             "input": ("输入", "前置条件", "触发"), "expected": ("预期结果", "预期输出", "预期行为", "期望", "断言"),
             "priority": ("优先级",), "impl": ("测试方法", "位置"),
             "acs": ("验收标准", "ac", "关联验收标准", "关联ac", "覆盖ac", "验证ac", "追溯")},
    "task": {"title": ("title", "标题", "任务名称", "任务", "描述"), "description": ("描述", "说明", "title", "标题"),
             "status": ("status", "状态"), "refs": ("关联ac", "关联需求", "ac覆盖", "覆盖", "验收标准", "来源", "source"),
             "depends_on": ("depends_on", "依赖"), "derived_from": ("derived_from", "派生自"), "files": ("涉及文件", "文件"),
             "review_profile": ("review_profile", "profile", "档"), "layer": ("layer", "层级", "层"),
             "ext_review_state": ("ext_review_state",),
             "skip_trace_reason": ("skip_trace_reason",), "exploration_mode": ("exploration_mode",),
             "profile_downgrade_reason": ("profile_downgrade_reason",), "superseded_by": ("superseded_by",)},
    "bug": {"title": ("title", "标题", "描述"), "status": ("status", "状态"), "severity": ("severity", "严重程度", "严重", "优先级"),
            "found_by": ("found_by", "发现方式", "发现来源"), "root_cause": ("root_cause", "根因", "根本原因", "根因分析"),
            "regression": ("regression", "回归测试", "回归用例")},
    "adr": {"title": ("title", "标题", "决策", "决定"), "why": ("why", "依据", "理由", "背景"), "status": ("status", "状态"),
            "constrains": ("constrains", "约束"), "superseded_by": ("superseded_by",)},
    "backlog": {"note": ("note", "title", "标题", "描述"), "status": ("status", "状态"), "reason": ("reason",),
                "created_by_skill": ("created_by_skill",), "target_flow": ("target_flow",), "target_id": ("target_id",),
                "related_ids": ("related_ids",), "superseded_by": ("superseded_by",)},
}
# 哪些叫法是条目本身的内容：两处对不上就是两条不同的定义
_NAMES = {"ac": ("标准描述", "验收标准", "描述", "标题"),
          **{k: _LABELS[k][f] for k, f in (("goal", "title"), ("milestone", "goal"), ("req", "title"), ("question", "question"),
                                          ("case", "scenario"), ("task", "title"), ("bug", "title"), ("adr", "title"), ("backlog", "note"))}}
_DATES = ("created_at", "发现日期", "日期", "opened_at", "source_date", "登记日期", "提出", "修复日期", "修复/登记日期", "closed_at")
_COMMIT_LABELS = ("commits", "修复提交", "提交", "fix_commits")
_COMMIT_KEYS = set(_COMMIT_LABELS)
_LEVELS = {"UT": "unit", "IT": "integration", "E2E": "e2e"}
_STATUS: dict[str, tuple[tuple[str, str], ...]] = {
    "task": (("待开发", r"待开发|\btodo\b|未开始|⬜"), ("进行中", r"进行中|🔄|in.progress|\bdoing\b"),
             ("review_pending", r"review_pending|待审查|🔍"), ("已完成", r"✅|\bdone\b|(?<![未待分])完成|\bcompleted?\b"),
             ("已取消", r"取消|关闭|\bcancell?ed\b|废弃"), ("?", r"未完成|待完成|部分完成|阻塞")),
    "bug": (("待修复", r"待修复|未修复|\bopen\b"), ("已修复", r"✅|已修复|已关闭|\bfixed\b|\bclosed\b"), ("不修复", r"不修复|won.?t.?fix")),
    "adr": (("提议", r"提议|草案|\bproposed\b|\bdraft\b"), ("已采纳", r"采纳|已接受|已确认|\baccepted\b|\bconfirmed\b"),
            ("已废弃", r"废弃|\bdeprecated\b"), ("已取代", r"取代|\bsuperseded\b")),
    "backlog": tuple((s, rf"\b{s}\b") for s in schema.BACKLOG_STATUSES),
}
_EMPTY = ("", "—", "-", "无", "n/a", "null", "none", "[]")

_DEF = re.compile(rf"(?:(?P<hash>#{{1,6}})\s+|(?P<indent>\s*)(?:[-*+]|[0-9]+\.)\s+(?:\[[^\]]\]\s*)?)(?:(?:任务|[^\w\s`*#|<\[~]{{1,3}})\s*)?"
                  rf"(?P<mark>[*`~\[]*)(?P<id>{_ID}){_END}(?P<rest>.*)")
_HEAD = re.compile(r"(#{1,6})\s+(.*)")
_LISTED = re.compile(r"\s*(?:[-*+]|[0-9]+[.)])\s+(?:\[.\]\s*)?(\S.*)")
_FENCE = re.compile(r"\s*(```|~~~)")
_SEP = re.compile(r"\|[\s|:-]+")
_ATTR = re.compile(r"\s*(?:>\s*)?(?:[-*+]\s+)?(?:\*\*)?([^*|:：`#\[]{1,20}?)(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(\S.*)")
_YAML = re.compile(r"^```ya?ml[ \t]*\n(.*?)^```", re.S | re.M)
_KEY = re.compile(r"([A-Za-z_]\w*):[ \t]*(.*)")
_ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_MARKED = re.compile(r"(?P<head>[✅🔄⬜🔍]\ufe0f?)\s*(?P<rest>.*)|(?P<text>.*?)\s*(?P<tail>[✅🔄⬜🔍]\ufe0f?[^✅🔄⬜🔍]*)")


def old_files(paths: Iterable[str]) -> list[str]:
    """paths（相对项目根）里迁移后不再存在的旧文件。"""
    rows = layout.load_layout()
    rels = ((p, p[len(doc.PREFIX):]) for p in paths if p.startswith(doc.PREFIX))
    return sorted(p for p, dd in rels if _RETIRED.fullmatch(dd) or layout.lifetime_of(rows, dd) == "需求")


# ---- 抽取 ----

class Entry:
    def __init__(self, kind: str, old_id: str) -> None:
        self.kind, self.old_id = kind, old_id
        self.fields: dict[str, Any] = {}
        self.statuses: list[tuple[str, str]] = []   # (原文, 位置)
        self.texts: list[tuple[str, str]] = []      # (位置, 原文)
        self.parents: dict[str, str] = {}           # goal / req -> 旧编号
        self.path = ""                              # 一条一个文件时，它自己的文件
        self.clashes: list[tuple[str, str]] = []    # 编号相同、内容不同的别处定义：(位置, 名称)
        self.differs: list[tuple[str, Any, Any]] = []  # 同一条、两处说法不同的字段
        self.ledger = False                         # 来自旧台账 JSON：流程字段以它为准

    def pick(self, labels: Iterable[str]) -> Any:
        return _pick(self.fields, labels)

    def add(self, where: str, text: str, fields: dict[str, Any], parents: dict[str, str]) -> None:
        names = [_plain(v) for x in _NAMES[self.kind] if (v := self.fields.get(x))]
        other = [_plain(v) for x in _NAMES[self.kind] if (v := fields.get(x))]
        self.texts.append((where, text))
        if any(names) and any(other) and not any(_same(a, b) for a in names for b in other if a and b):
            self.clashes.append((where, next(str(v) for x in _NAMES[self.kind] if (v := fields.get(x)))))
            return
        for x in ("status", "状态"):
            if not self.ledger and str(v := fields.get(x) or "").strip():
                self.statuses.append((str(v), where))
        skip = {x for f, was, now in self._differ(fields) for x in _LABELS[self.kind][f]}
        for k, v in fields.items():
            if k not in skip and self.fields.get(k) in (None, ""):
                self.fields[k] = v
        for k, p in parents.items():
            self.parents.setdefault(k, p)

    def _differ(self, fields: dict[str, Any]) -> list[tuple[str, Any, Any]]:
        """同一条的别的字段在两处写得不一样：保留前一处的，取值型的留空。"""
        if self.ledger:
            return []
        out = []
        for f, labels in _LABELS[self.kind].items():
            was, now = self.pick(labels), _pick(fields, labels)
            if f == "status" or set(labels) & set(_NAMES[self.kind]) or was is None or now is None:
                continue
            if schema.FIELDS[self.kind][f].type in ("enum", "ref", "refs"):
                a, b = (_value(self.kind, f, x) for x in (was, now))
                same = not a or not b or a == b or isinstance(a, list) and (set(a) <= set(b) or set(b) <= set(a))
            else:
                same = _same(_plain(was), _plain(now))
            if not same:
                out.append((f, was, now))
                self.differs.append((f, was, now))
        return out


def _pick(fields: dict[str, Any], labels: Iterable[str]) -> Any:
    return next((v for x in labels if (v := fields.get(x)) is not None and str(v).strip("*` ").lower() not in _EMPTY), None)


def _plain(v: Any) -> str:
    return re.sub(r"[\W_]+", "", str(v)).lower()


def _same(a: str, b: str) -> bool:
    """索引里常是正文的缩写。"""
    return a in b or b in a


def _flat(v: Any) -> str:
    return " ".join(str(v).split())


def _label(s: str) -> str:
    return re.sub(r"[（(].*?[）)]|[*`\s]", "", s).lower()


def _cells(line: str) -> list[str]:
    s = line.strip()[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def _kind(old_id: str) -> str:
    return PREFIXES[old_id.partition("-")[0]]


def _ids(v: Any, *kinds: str) -> list[str]:
    """文字里这几类的旧编号；`AC-01~AC-03` 展开成三个。"""
    def spread(m: re.Match[str]) -> str:
        a, b = int(m[2]), int(m[3])
        return "、".join(f"{m[1]}{n:0{len(m[2])}}" for n in range(a, b + 1)) if a <= b < a + 200 else m[0]

    text = "、".join(map(str, v)) if isinstance(v, list) else str(v)
    return [i for i in dict.fromkeys(m[0] for m in _OLD.finditer(_RANGE.sub(spread, text))) if _kind(i) in kinds]


def _yaml(text: str) -> dict[str, Any]:
    """shortcut: 只认单行 `key: value` 与 `[a, b]`；多行值不取，原文在 source_text 里。"""
    out: dict[str, Any] = {}
    for m in filter(None, map(_KEY.fullmatch, text.splitlines())):
        v = m[2].strip()
        out[m[1].lower()] = [x.strip(" \"'") for x in v[1:-1].split(",") if x.strip()] if v[:1] == "[" and v[-1:] == "]" \
            else v.strip("\"'")
    return out


def _put(out: dict[str, str], key: str, value: str) -> None:
    """同一标签取第一次；提交号常一行一个地重复写，全部保留。"""
    if key in _COMMIT_KEYS and key in out:
        out[key] += " " + value
    else:
        out.setdefault(key, value)


def _attributes(lines: list[str]) -> dict[str, str]:
    """条目正文里的属性：两列表格、「标签：值」，以及小标题下的一段。"""
    out: dict[str, str] = {}
    section: str | None = None
    fence = False
    for ln in lines:
        if _FENCE.match(ln):
            fence = not fence
            continue
        if fence:
            continue
        if m := _HEAD.fullmatch(ln.strip()):
            section = _label(m[2])
            continue
        if ln.strip().startswith("|"):
            c = _cells(ln)
            if len(c) == 2 and not _SEP.fullmatch(ln.strip()):
                _put(out, _label(c[0]), c[1])
        elif a := _ATTR.fullmatch(ln):
            _put(out, _label(a[1]), a[2].strip())
        elif section and ln.strip():
            out[section] = _flat(out.get(section, "") + " " + ln)
    return out


def _title(rest: str) -> str:
    return _flat(re.sub(r"^[\]*`~]*(?:\([^)]*\))?[\s:：·–—-]*", "", rest)).strip("* ")


class Scan:
    """读一批旧文档。kinds：这一步要的类型，别的不看。"""

    def __init__(self, kinds: tuple[str, ...]) -> None:
        self.kinds = kinds
        self.entries: dict[tuple[str, str], Entry] = {}  # (类型, 旧编号)
        self.mentioned: dict[str, set[str]] = {k: set() for k in kinds}
        self.unknown: list[str] = []
        self.strays: list[tuple[str, str, str]] = []  # (类型, 旧编号, 位置)：写在不归它的地方，别处也没抽到才报
        self.lost: list[tuple[str, int, str]] = []    # (文件, 行, 原文)：_LEDGERS 里没被任何条目认领的
        self.trace: list[str] = []  # 追溯矩阵的行，用来补上级

    def entry(self, kind: str, old_id: str) -> Entry:
        return self.entries.setdefault((kind, old_id), Entry(kind, old_id))

    def ledger(self, rel: str, text: str) -> None:
        """3.x 台账里一条一个的 JSON。"""
        try:
            d = json.loads(text)
            if "/backlog/" in rel:
                kind, old_id = "backlog", f"{d['source_id']}#{d['entry_no']}"
            else:
                kind, old_id = "task", str(d["id"])
        except (ValueError, KeyError, TypeError):
            self.unknown.append(f"{rel}：读不出")
            return
        if kind in self.kinds:
            e = self.entry(kind, old_id)
            e.add(rel, text.strip(), {k: v for k, v in d.items() if v not in (None, [], "")}, {})
            e.ledger = True
            self.mentioned[kind].add(old_id)

    def file(self, rel: str, text: str) -> None:
        here = tuple(k for pat, ks in _HOMES if pat.fullmatch(rel) for k in ks if k in self.kinds)
        text = text.replace("\r\n", "\n")
        if not here:
            if rel.endswith(".md") and old_files([doc.PREFIX + rel]):
                self.lines(rel, text, here)
            return
        if here == ("backlog",) and rel.startswith("backlog"):
            self.mentioned["backlog"].update(m[0] for m in _OLD.finditer(text) if "#" in m[0])
        else:
            for m in _OLD.finditer(text):
                if (k := _kind(m[0])) in here:
                    self.mentioned[k].add(m[0])
        heads = {h["id"] for ln in text.split("\n") if (h := _DEF.fullmatch(ln)) and h["hash"] and _kind(h["id"]) in here}
        if _ONE_PER_FILE.fullmatch(rel) and (len(heads) < 2 or _OLD.match(os.path.basename(rel))):
            self.strays += [(here[0], i, rel) for i in sorted(heads)]
            self.whole(rel, text, here[0])
        else:
            self.lines(rel, text, here)

    def backlog_id(self, found: str, fields: dict[str, Any], path: str) -> str:
        """旧 backlog 的编号是「来源#序号」；没写序号的取一个别的文件没占用的。"""
        source, _, no = found.partition("#")
        no = no or str(fields.get("entry_no") or "")
        if not no:
            no = next(str(n) for n in range(1, 10000) if (e := self.entries.get(("backlog", f"{source}#{n}"))) is None or e.path == path)
        self.mentioned["backlog"].add(f"{source}#{no}")
        return f"{source}#{no}"

    def whole(self, rel: str, text: str, kind: str) -> None:
        front = doc._FRONT.match(text)
        fields = _yaml(front[0]) if front else {}
        for m in _YAML.finditer(text):
            fields.update(_yaml(m[1]))
        body = text[front.end():] if front else text
        head = next((h for ln in body.splitlines() if (h := _DEF.fullmatch(ln)) and h["hash"]), None)
        want = "INS" if rel.startswith("insights/") else {"bug": "BUG", "adr": "ADR"}.get(kind, "")
        old_id = next((i for v in (fields.get("source_id"), fields.get("id"), os.path.basename(rel)[:-3], head and head["id"])
                       if v and _OLD.fullmatch(i := str(v)) and i.startswith(want)), None)
        if old_id is None:
            self.unknown.append(f"{rel}：没有编号，没抽")
            return
        if head and head["rest"].strip():
            fields.setdefault("title", _title(head["rest"]))
        if rel.startswith("backlog/"):
            old_id = self.backlog_id(head["id"] if head and "#" in head["id"] else old_id, fields, rel)
        e = self.entry(kind, old_id)
        e.path = e.path or rel
        e.add(rel, text.strip(), {**_attributes(body.splitlines()), **fields}, {})

    def lines(self, rel: str, text: str, here: tuple[str, ...]) -> None:
        lines = text.split("\n")
        in_backlog = rel == "backlog.md"
        front = doc._FRONT.match(text)
        begin = front[0].count("\n") if front else 0
        owned: set[int] = set()  # 被条目认领的行
        starts: list[tuple[int, int, str, str]] = []  # (行, 层级, 类型, 旧编号)；类型空：普通标题
        tables: list[tuple[int, int, dict[str, str]]] = []
        stack: list[tuple[int, str, str]] = []
        parents_at: dict[int, dict[str, str]] = {}
        fence, i = False, begin
        while i < len(lines):
            ln = lines[i]
            if _FENCE.match(ln):
                fence = not fence
            elif not fence and ln.lstrip().startswith("|"):
                j = i
                while j < len(lines) and lines[j].lstrip().startswith("|"):
                    j += 1
                tables.append((i, j, {k: o for _, k, o in stack}))
                i = j
                continue
            elif not fence:
                m, h = _DEF.fullmatch(ln), _HEAD.fullmatch(ln)
                kind = ""
                if m:
                    kind = "backlog" if in_backlog else _kind(m["id"])
                    listed = not m["hash"] and here[:1] == ("goal",) and ("*" in m["mark"] or re.match(r"[*`\]]*\s*[:：]", m["rest"]))
                    if kind not in here or not (m["hash"] or listed):
                        kind = ""
                if m and kind:
                    level = len(m["hash"]) if m["hash"] else 10 + len(m["indent"].expandtabs(4))
                    stack = [x for x in stack if x[0] < level]
                    parents_at[i] = {k: o for _, k, o in stack}
                    stack.append((level, kind, m["id"]))
                    starts.append((i, level, kind, m["id"]))
                elif h:
                    level = len(h[1])
                    stack = [x for x in stack if x[0] < level]
                    starts.append((i, level, "", ""))
                if not (m and kind) and (x := h or _LISTED.fullmatch(ln)):
                    self.stray(rel, i, ln[m.start("id"):] if m else x[2] if h else x[1], here, ln, bool(h) or x[1].startswith("**"))
            i += 1
        for n, (a, level, kind, found) in enumerate(starts):
            if not kind:
                continue
            end = next((s for s, lv, k, _ in starts[n + 1:] if k or lv <= level), len(lines))
            owned.update(range(a, end))
            m = _DEF.fullmatch(lines[a])
            assert m is not None
            part = "\n".join(lines[a:end]).rstrip()
            fields: dict[str, Any] = _attributes(lines[a + 1:end])
            for y in _YAML.finditer(part + "\n"):
                fields.update(_yaml(y[1]))
            if title := _title(m["rest"]):
                fields["标题"] = title
            old_id = self.backlog_id(found, fields, f"{rel}:{a}") if in_backlog else found
            self.entry(kind, old_id).add(f"{rel}:{a + 1}", part, fields, parents_at[a])
        for a, end, parents in tables:
            owned |= self.table(rel, lines, a, end, here, parents)
        if here and _LEDGERS.fullmatch(rel):
            self.unclaimed(rel, lines, begin, starts, [(a, end) for a, end, _ in tables], owned)

    def unclaimed(self, rel: str, lines: list[str], begin: int, starts: list[tuple[int, int, str, str]],
                  tables: list[tuple[int, int]], owned: set[int]) -> None:
        """没被任何条目认领的标题、列表项、表格行。只起分组作用的标题不算。"""
        frame = {i for a, b in tables if a + 1 < b and _SEP.fullmatch(lines[a + 1].strip()) for i in (a, a + 1)}  # 表头
        rows = {i for a, b in tables for i in range(a, b)} - frame
        heads = {a: (level, starts[n + 1] if n + 1 < len(starts) else None) for n, (a, level, _, _) in enumerate(starts)}
        lost, title, fence = [], None, False
        for i in range(begin, len(lines)):
            if _FENCE.match(lines[i]):
                fence = not fence
            elif fence or i in owned or i in frame:
                continue
            elif i in heads:
                level, after = heads[i]
                body = [j for j in range(i + 1, after[0] if after else len(lines)) if lines[j].strip()]
                if all(j in owned or j in frame for j in body) if body else after is not None and after[1] > level:
                    continue
                if level == 1 and title is None:
                    title = i  # 文件的大标题，别处有内容就不报
                else:
                    lost.append(i)
            elif i in rows or _LISTED.fullmatch(lines[i]):
                lost.append(i)
        if not lost and not owned:
            lost = [i for i in range(begin, len(lines)) if lines[i].strip()][:1] if title is None else [title]
        self.lost += [(rel, i + 1, _flat(lines[i])[:60]) for i in lost]

    def stray(self, rel: str, n: int, text: str, here: tuple[str, ...], line: str, strong: bool) -> None:
        """首位像编号、却没当条目抽的。strong：标题、表格首格或加粗的列表项。"""
        if not (m := _LIKE.match(text)):
            return
        where = f"{rel}:{n + 1}"
        if m["known"]:
            if (kind := PREFIXES[m["known"].upper()]) not in self.kinds:
                return
            if _OLD.fullmatch(m["id"]):
                self.strays.append((kind, m["id"], where))
            elif here or strong and len(m["known"]) > 1:  # 别的文件里的 M1、T2 多是模块、步骤的代号
                self.unknown.append(f"{where}：编号写法认不出：{_flat(line)[:60]}")
        elif strong and here:
            self.unknown.append(f"{where}：不认识的编号前缀 {m['other']}：{_flat(line)[:60]}")

    def missed(self) -> list[str]:
        """没抽到的：_LEDGERS 里没人认领的行，和写在别的文件里、哪里都没抽到的定义。"""
        by: dict[str, list[tuple[int, str]]] = {}
        for rel, n, text in self.lost:
            m = _LISTED.fullmatch(text)
            x = _LIKE.match(m[1] if m else text.lstrip("|# "))
            kinds = [k for pat, ks in _HOMES if pat.fullmatch(rel) for k in ks]
            same = " ".join(f"{e.old_id} {w} {t}" for k in kinds if x and (e := self.entries.get((k, x["id"]))) for w, t in e.texts).lower()
            if not (same and all(w in same for w in re.findall(r"\w+", text.lower()))):  # 索引行：里面的词，同号条目的原文里都有
                by.setdefault(rel, []).append((n, text))
        out = []
        for rel, rows in by.items():
            if len(rows) <= SHOWN:
                out += [f"{rel}:{n}：{text}" for n, text in rows]
            else:
                out.append(f"{rel}：{len(rows)} 行，行号 {_spans([n for n, _ in rows])}")
        homeless: dict[str, list[str]] = {}
        for kind, i, where in self.strays:
            if (kind, i) not in self.entries:
                homeless.setdefault(i, []).append(where)
        return out + [f"{i}：写在 {req._brief(w)}，没当成条目抽" for i, w in homeless.items()]

    def table(self, rel: str, lines: list[str], a: int, b: int, here: tuple[str, ...], parents: dict[str, str]) -> set[int]:
        """返回抽成条目的行。"""
        done: set[int] = set()
        head = [_label(c) for c in _cells(lines[a])]
        start = a + 2 if a + 1 < b and _SEP.fullmatch(lines[a + 1].strip()) else a + 1
        for n in range(start, b):
            cells = _cells(lines[n])
            m = re.match(rf"[*`~\[]*({_ID}){_END}(.*)", cells[0])
            if not m:
                self.stray(rel, n, cells[0], here, lines[n], True)
                continue
            old_id, where = m[1], f"{rel}:{n + 1}"
            kind = "backlog" if rel == "backlog.md" and "#" in old_id else _kind(old_id)
            fields: dict[str, Any] = {k: v for k, v in zip(head[1:], cells[1:]) if k}
            content = {x for f in ("title", "goal", "question", "scenario", "note") for x in _LABELS.get(kind, {}).get(f, ())}
            if kind == "ac":
                content = {"标准描述", "验收标准", "描述", "标题"}
            has_status = kind in _STATUS and bool({"状态", "status"} & set(fields))
            if kind not in here or not (has_status or any(k in content and v for k, v in fields.items())):
                self.trace.append(lines[n])
                self.stray(rel, n, cells[0], here, lines[n], True)
                continue
            if tail := _title(m[2]):  # `T-20 ✅`、`T-01: 名称`
                if kind in _STATUS and _is_status(kind, tail):
                    fields.setdefault("状态", tail)
                elif not any(fields.get(k) for k in _NAMES[kind] if k != "描述"):  # 有名称列就用名称列，后缀留在原文里
                    fields["标题"] = tail
            own = {k: x[0] for k, labels in (("goal", ("功能点", "所属功能", "关联功能")), ("req", ("用户故事", "us", "所属需求")))
                   for lb in labels if len(x := _ids(fields.get(lb, ""), k)) == 1}
            self.entry(kind, old_id).add(where, lines[n].strip(), fields, {**parents, **own})
            done.add(n)
        return done

    def link(self) -> None:
        """用追溯矩阵补没写上级的条目：一行里 F、需求各只有一个才用。"""
        for row in self.trace:
            goals, reqs, acs = _ids(row, "goal"), _ids(row, "req"), _ids(row, "ac")
            if len(reqs) == 1:
                for a in acs:
                    if e := self.entries.get(("ac", a)):
                        e.parents.setdefault("req", reqs[0])
                if len(goals) == 1 and (e := self.entries.get(("req", reqs[0]))):
                    e.parents.setdefault("goal", goals[0])


def _spans(ns: list[int]) -> str:
    """[3, 4, 5, 9] -> `3-5、9`"""
    out: list[list[int]] = []
    for n in ns:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return "、".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def _status(kind: str, raw: str) -> str | None:
    """取第一个括号、冒号或句读之前的部分；只指向一个状态才算认得。"""
    head = next((x for x in re.split(r"[（(：:。，,；;→]", raw) if x.strip(" *`")), "")
    hits = {name for name, pat in _STATUS[kind] if re.search(pat, head, re.I)}
    return hits.pop() if len(hits) == 1 and "?" not in hits else None


def _is_status(kind: str, text: str) -> bool:
    """整段就是一个状态：符号、状态词，或两者连写，后面可带括号说明和日期。"""
    words = "|".join(p for _, p in _STATUS[kind])
    return re.fullmatch(rf"(?=\S)(?:[✅🔄⬜🔍]\ufe0f?)?\s*(?:已?(?:{words})(?:\s*[（(][^（()）]*[）)])?[\s\d-]*)?", text, re.I) is not None


def _split_mark(e: Entry) -> tuple[str, str]:
    """标题开头或末尾的状态 -> (标题, 状态写法)；别处写了状态、类型没有状态、符号夹在正文里的，标题原样不动。"""
    title = str(e.pick(_NAMES[e.kind]) or "")
    if e.kind not in _STATUS or e.ledger or e.statuses or e.kind == "backlog" and "#" not in e.old_id:  # 外部建议固定 parked
        return title, ""
    m = _MARKED.fullmatch(title.strip())
    if m and m["head"]:
        return m["rest"], m["head"]
    if m and _is_status(e.kind, m["tail"]):
        return m["text"], m["tail"]
    return title, ""


def _entry_status(e: Entry, mark: str, notes: list[str]) -> str | None:
    raws = e.statuses if not e.ledger else [(str(e.fields.get("status")), e.texts[0][0])]
    if mark:
        raws = [(mark, e.texts[0][0])]
    # 只有一个看不懂的符号、没有文字，而别处有写明的，不算冲突
    raws = [x for x in raws if _status(e.kind, x[0]) or re.search(r"\w", x[0])] or raws
    got = {_status(e.kind, r) for r, _ in raws}
    if len(got) == 1 and None not in got:
        return got.pop()
    if raws:
        notes.append(f"{e.old_id} 的状态" + ("认不出" if got == {None} else "说法不一致") + "，留空："
                     + "；".join(f"{w} `{_flat(r)[:40]}`" for r, w in raws))
    return None


def _value(kind: str, field: str, raw: Any) -> Any:
    """旧写法 -> 新字段的值；对不上的返回 None。"""
    spec = schema.FIELDS[kind][field]
    if spec.type == "enum":
        hits = [c for c in spec.choices if re.search(rf"(?<![A-Za-z0-9]){re.escape(c)}(?![A-Za-z0-9])", str(raw))]
        return hits[0] if len(hits) == 1 else None
    if spec.type in ("ref", "refs"):
        kinds = {"bug", "adr", "backlog"} if kind == "backlog" else set(spec.kinds)
        found = _ids(raw, *kinds)
        return found if spec.type == "refs" else found[0] if len(found) == 1 else None
    if spec.type == "texts":
        return re.findall(r"`([^`]+)`", str(raw)) or None
    if spec.type == "bool":
        return raw if isinstance(raw, bool) else None
    return _flat(raw)


def _commits(e: Entry) -> list[str]:
    raw = e.pick(_COMMIT_LABELS)
    return list(dict.fromkeys(schema.COMMIT_REF.findall(re.sub(r"[`<>，,；;（(]", " ", str(raw))))) if raw else []


def _iso(text: Any) -> str | None:
    for m in _ISO.findall(str(text or "")):
        try:
            if date.fromisoformat(m) <= date.today():
                return str(m)
        except ValueError:
            pass
    return None


def _entry_date(e: Entry) -> str | None:
    found = (_iso(e.fields.get(x)) for x in _DATES)
    return next((d for d in found if d), None) or next((d for r, _ in e.statuses if (d := _iso(r))), None)


def _item(e: Entry, notes: list[str]) -> dict[str, Any]:
    """一条草稿：keel add 的形状，另带 old_id、date、source_text。字段都列出来，没抽到的写 null：缺了键模型就看不见。"""
    kind, fields = e.kind, schema.FIELDS[e.kind]
    title, mark = _split_mark(e)
    if mark:
        notes.append(f"{e.old_id} 的状态取自标题 `{_flat(e.pick(_NAMES[kind]))}` 里的 `{mark}`")
    if e.clashes:
        notes.append(f"{e.old_id} 有几处内容不同的定义，字段只取第一处，没有合并：" + "；".join(
            f"{w} `{_flat(t)[:40]}`" for w, t in [(e.texts[0][0], str(e.pick(_NAMES[kind]))), *e.clashes])
            + "。是不同的条目就拆成几条，old_id 写相同的")
    for f, was, now in e.differs:
        blank = fields[f].type == "enum"
        notes.append(f"{e.old_id} 的 {f} 说法不一致，" + ("留空" if blank else "取了前一处") + f"：`{_flat(was)[:40]}`；`{_flat(now)[:40]}`")
    out: dict[str, Any] = {"kind": kind, "old_id": e.old_id, "date": _entry_date(e)}
    if ids.by_kind(kind).numbering == "dated":
        tail = re.sub(rf"^(?:{_ID}|[0-9]+)-", "", os.path.basename(e.path)[:-3])
        out["slug"] = tail if re.fullmatch(r"(?=.*[a-z]{3})[a-z0-9-]{3,40}", tail) else None
    out.update({f: None for f in fields if not schema.tool_owned(kind, f) or f in ("body", "detail")})
    for f, labels in _LABELS[kind].items():
        if f == "status":
            out[f] = _entry_status(e, mark, notes) if "#" in e.old_id or kind != "backlog" else "parked"  # 外部建议没有台账状态
        elif (raw := e.pick(labels)) is not None:
            if f in ("depends_on", "derived_from") and isinstance(raw, str):  # 「无（可与 T-02 并行）」：括号里是说明，不是依赖
                plain = re.sub(r"[（(][^（()）]*[）)]", "", raw)
                if extra := set(_ids(raw, "task")) - set(_ids(plain, "task")):
                    notes.append(f"{e.old_id} 的 {f} 括号里提到 {'、'.join(sorted(extra))}，没算进去：`{_flat(raw)[:60]}`")
                raw = plain
            if mark and raw == e.pick(_NAMES[kind]):
                raw = title
            v = _value(kind, f, raw)
            if fields[f].type == "enum" and any(x == f for x, _, _ in e.differs):
                continue  # 上面已经写进报告
            if v is None and fields[f].type == "enum":
                notes.append(f"{e.old_id} 的 {f} 对不上，留空：`{_flat(raw)[:40]}`")
            if v not in (None, ""):
                out[f] = v
    prefix = e.old_id.partition("-")[0]
    if kind == "req":
        out.update(goal=e.parents.get("goal"), type="非功能" if prefix in ("NFR", "CON") else "功能")
        if not out["actor"] and (m := re.search(r"作为\s*([^，,|]{1,30})[，,]", e.texts[0][1])):
            out["actor"] = m[1].strip("* ")
        if out["type"] == "非功能":
            out = {f: v for f, v in out.items() if f not in schema._FUNCTIONAL_ONLY}
    elif kind == "ac":
        out["req"] = e.parents.get("req")
    elif kind == "case":
        text = "\n".join(t for _, t in e.texts)
        out["level"] = _LEVELS.get(prefix) or next((v for k, v in _LEVELS.items() if k in str(e.fields.get("类型"))), None)
        out["acs"] = out["acs"] or _ids(text, "ac") or None
    elif kind == "task":
        text = "\n".join(t for _, t in e.texts)
        out["refs"] = out["refs"] or _ids(text, "ac", "bug") or None
        out["commits"] = [{k: v for k, v in c.items() if v} for c in e.fields["commits"]] if e.ledger and e.fields.get("commits") \
            else [{"ref": r, "note": f"迁移自 {e.texts[0][0]}"} for r in _commits(e)]
    elif kind == "bug":
        out["fix_commits"] = _commits(e)
    elif kind == "backlog":
        if "#" not in e.old_id:  # 外部建议：没有 skill 登记它
            out.update(created_by_skill="requirements", origin=_flat(e.pick(("来源", "source")) or "旧洞察记录"))
        elif out["created_by_skill"]:
            out["created_by_skill"] = str(out["created_by_skill"]).removeprefix("ms-")
    if e.path and kind in ("adr", "backlog") and e.path.startswith(("adr/", "backlog/")):
        out["body" if kind == "adr" else "detail"] = doc.PREFIX + e.path
    notes += [f"{e.old_id} 的 {f} 有 {len(v)} 字，超过上限 {cap}，要精简" for f, v in out.items()
              if isinstance(v, str) and f in fields and (cap := fields[f].cap) and len(v) > cap]
    out["source_text"] = "\n\n".join(f"〔{w}〕\n{t}" for w, t in e.texts)
    return out


def _first_seen(project: Project, commit: str, want: set[str]) -> dict[str, str]:
    """旧编号首次写进 docs/devdocs 的日期。一次读完历史，不逐个跑 git。"""
    if not want:
        return {}
    out = store._git(project.root, "log", "--reverse", "-p", "-U0", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color",
                     "--format=%x00%as", commit, "--", doc.PREFIX, f":(exclude){doc.PREFIX}audit") or b""
    seen: dict[str, str] = {}
    day = ""
    for ln in out.decode("utf-8", "replace").split("\n"):
        if ln.startswith("\0"):
            day = ln[1:].strip()
        elif ln.startswith("+"):
            for m in _OLD.finditer(ln):
                if m[0] in want:
                    seen.setdefault(m[0], day)
    return seen


def _unfilled(items: list[dict[str, Any]]) -> list[str]:
    """每条草稿里没抽到的字段，写进报告。"""
    return [ln for i in items if (ln := _blanks(i))]


def _blanks(item: dict[str, Any]) -> str:
    fields, empty = schema.FIELDS[item["kind"]], [f for f, v in item.items() if v is None]
    needed = {"slug", *(f for f, s in fields.items() if s.required),
              *(x for f, value, xs in schema._NEEDS.get(item["kind"], ()) if item.get(f) == value for x in xs)}
    parts = [f"{name} {'、'.join(fs)}" for name, fs in (("必填", [f for f in empty if f in needed]), ("选填", [f for f in empty if f not in needed])) if fs]
    return f"{item['old_id']}（{item['kind']}）：{'；'.join(parts)}" if parts else ""


# ---- 草稿 ----

def _resolve(project: Project, rev: str) -> str:
    out = store._git(project.root, "rev-parse", "--verify", "-q", rev + "^{commit}")
    if out is None:
        raise KeelError(f"{rev} 解析不到提交；旧项目要先用 git 管理，docs/devdocs 也要提交进去", 2 if rev != "HEAD" else 3)
    return out.decode().strip()


def _texts(project: Project, commit: str) -> dict[str, str]:
    """commit 上 docs/devdocs/ 的文本文件；键相对该目录。"""
    blobs = {p: b for p, b in store.head_blobs(project, (doc.PREFIX,), commit).items() if p.endswith((".md", ".json"))
             and not p.startswith((doc.PREFIX + "archive/", doc.PREFIX + "audit/"))}
    return {p[len(doc.PREFIX):]: data.decode("utf-8", "replace") for p, data in store.contents(project, blobs).items()}


def _kinds_of(stage: str) -> tuple[str, ...]:
    return tuple(k.kind for k in ids.KINDS if k.rel_dir.startswith(STAGES[stage]))


def _late(project: Project) -> bool:
    """先接入、后迁移的项目：项目级内容从 migrated_from 那个提交分次搬，只新增记录。"""
    return project.is_managed() and "legacy" in project.config()


def _check_project_stage(project: Project) -> None:
    if project.guarded() and not _late(project):
        since = project.config().get("migrated_from") if project.is_managed() else None
        raise KeelError("项目级内容已经是新格式，不用再迁" + (
            f"。还有没做完的旧需求：先合入主分支，从主分支另开分支并 `.keel/bin/keel req start`，再 `keel migrate --draft --from {since}`"
            if since else ""), 1)
    _check_short_branch(project)


def _check_short_branch(project: Project) -> None:
    branch = store.current_branch(project)
    if branch is None or branch in ("main", "master") or branch == store._default_main(project):
        raise KeelError("迁移要在一个短分支上做，写完合入主分支：先从主分支另开分支，再执行", 1)


def _check_ready(project: Project, plan: Plan) -> None:
    """要删要改的内容都得能从 HEAD 取回。--draft 和 --apply 用同一判断，免得补完草稿才发现要重来。"""
    ours = {*plan.delete, *plan.rewrite}
    tracked = req._tracked(project)
    ours |= {p for p in tracked if tracked[p] == "160000" and old_files([p + "/x.md"])}  # 整个 bugs/ 是嵌套仓
    errs = req._check_no_git_operation(project) + req._check_clean(project, lambda ps: sorted(ours.intersection(ps)))
    if left := old_files(req._git_z(project, "ls-files", "-o", "-i", "--exclude-standard", "-z", "--", doc.PREFIX)):
        errs.append(f"旧文档被 .gitignore 忽略，删了取不回来：{req._brief(left)}；提交进 git，或移出 docs/devdocs/")
    if errs:
        raise KeelError("还不能迁移，未做任何改动：\n" + "\n".join("- " + e for e in errs), 1)


def _check_requirement_stage(project: Project) -> None:
    if not project.guarded():
        raise KeelError("次序反了：先迁项目级内容。在短分支上执行不带 --from 的 `keel migrate --draft`，补齐后 `keel migrate --apply`，"
                        f"合入主分支；之后才能迁进行中的需求。{GUIDE}", 1)
    store.require_requirement_branch(project)


def _known(project: Project) -> dict[str, list[str]]:
    """项目级旧编号 -> 新编号：读迁移报告里的映射表，每行第一个反引号里是旧编号。"""
    try:
        with open(os.path.join(project.devdocs, OLD_REPORT), encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return {}
    out: dict[str, list[str]] = {}
    for ln in lines:
        m = re.search(rf"`({_ID})`", ln)
        new = [i for i in ids.find_refs(ln) if not schema._requirement_level(i)]
        if m and new:
            out[m[1]] = new
    return out


def _check_mapping_copied(project: Project, known: dict[str, list[str]]) -> None:
    """上次搬过的都要在映射表里：不在的会再列一遍，重复登记时短名只是自动加 -2，不会报错。"""
    try:
        with open(os.path.join(project.root, APPLIED), encoding="utf-8") as f:
            d = json.load(f)
        left = [x for i in d["items"] if d["stage"] == "项目级" and (x := i.get("old_id")) and x not in known
                and re.fullmatch(_ID, x)]  # 手工加的条目可以写别的，映射表里读不出来
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return
    if left:
        raise KeelError(f"上次搬的 {'、'.join(left)} 不在 {doc.PREFIX}{OLD_REPORT} 的编号映射里，再出草稿会重复登记：先把 {REPORT} 末尾的映射表抄进去"
                        f"（文件还没有就 `keel doc new retrofit-report`）；那次写入已经撤掉的，移走 {APPLIED}", 1)


def draft(project: Project, rev: str | None) -> list[str]:
    stage = "项目级" if rev is None else "进行中的需求"
    (_check_project_stage if rev is None else _check_requirement_stage)(project)
    late = rev is None and _late(project)
    commit = _resolve(project, project.config()["migrated_from"] if late else rev or "HEAD")
    known = _known(project) if late or rev is not None else {}
    if late:
        _check_mapping_copied(project, known)
    elif rev is None:
        _check_ready(project, _plan(project))
    if rev is not None and store.head_text(project, store.RECORDS_META, commit) is not None:
        raise KeelError(f"{rev} 已经是新格式，--from 要给迁移前的提交；{store.RECORDS_META} 的 migrated_from 记着：{project.config().get('migrated_from')}", 1)
    if os.path.lexists(os.path.join(project.root, DRAFT)):
        raise KeelError(f"{DRAFT} 已存在，里面可能有补好的内容，没有覆盖；接着补就直接改它，要重来先把它移走", 1)
    texts = _texts(project, commit)
    if not texts:
        raise KeelError(f"{commit[:12]} 上的 docs/devdocs/ 没有文档；还没提交，或被 .gitignore 忽略的，先提交进 git", 1)
    kinds = _kinds_of(stage)
    scan = Scan(kinds)
    for rel, text in sorted(texts.items(), key=lambda x: (not x[0].startswith("state/"), x[0])):  # 台账先读，流程字段以它为准
        if re.fullmatch(r"state/(?:tasks|backlog)/[^/]+\.json", rel):
            scan.ledger(rel, text)
        else:
            scan.file(rel, text)
    scan.link()
    notes: list[str] = []
    items = [_item(e, notes) for _, e in sorted(scan.entries.items(), key=lambda x: (kinds.index(x[0][0]), _natural(x[0][1])))
             if not (late and e.old_id in known)]
    undated = {i["old_id"] for i in items if i["date"] is None}
    seen = _first_seen(project, commit, undated)
    fallback = (store._git(project.root, "show", "-s", "--format=%as", commit) or b"").decode().strip()
    for i in items:
        i["date"] = i["date"] or seen.get(i["old_id"], fallback)
    body: dict[str, Any] = {"schema": "keel.migration.v1", "stage": stage, "source": commit}
    if rev is None:
        body["main_branch"] = store._default_main(project)
    else:
        body["branch"] = store.current_branch(project)
    if late or rev is not None:
        body["known"] = known
    body["items"] = items
    changed = _changed_after(project, commit)
    with project.lock():
        install.install_shim(project, PLUGIN_DIR)  # 顺带让 git 忽略 .keel/
        _write(project, DRAFT, json.dumps(body, ensure_ascii=False, indent=2) + "\n")
        _write(project, REPORT, _draft_report(project, stage, commit, scan, items, notes, texts, late)
               + ("\n" + _section("接入后又改过、草稿里没有改动部分的", changed) if changed else ""))
    after = [f"这些旧文档接入后又改过，草稿里没有改动的部分，要对照着手工补：{'、'.join(changed)}"] if changed else []
    count = "、".join(f"{k} {n}" for k in kinds if (n := sum(i["kind"] == k for i in items))) or "无"
    return [f"草稿（{stage}）写在 {DRAFT}：{count}", *after, f"没认出的 {len(scan.unknown)} 处、没抽到的条目 {len(scan.missed())} 处、有字段没抽到的 {len(_unfilled(items))} 条、要核对的 {len(notes)} 处见 {REPORT}",
            "对着 source_text 逐条补 null 的字段（选填的原文有也要补），不迁的整条删掉，再执行 `keel migrate --apply`；" + GUIDE]


def _natural(s: str) -> list[tuple[int, str]]:
    return [(int(x), "") if x.isdigit() else (0, x) for x in re.split(r"([0-9]+)", s)]


def _write(project: Project, rel: str, text: str) -> None:
    store.write_atomic(project, rel, text.encode("utf-8"), record=False)


def _section(title: str, lines: Iterable[str], none: str = "无") -> str:
    body = "\n".join(f"- {x}" for x in lines)
    return f"## {title}\n\n{body or none}\n"


def _draft_report(project: Project, stage: str, commit: str, scan: Scan, items: list[dict[str, Any]], notes: list[str],
                  texts: dict[str, str], late: bool) -> str:
    rows = ["| 类型 | 抽出 | 文档里提到 | 提到却没抽出的 |", "|---|---|---|---|"]
    for k in scan.kinds:
        got = {i["old_id"] for i in items if i["kind"] == k}
        miss = sorted(scan.mentioned[k] - got, key=_natural)
        rows.append(f"| {k} | {len(got)} | {len(scan.mentioned[k] | got)} | {'、'.join(f'`{i}`' for i in miss) or '—'} |")
    parts = [f"# keel 迁移报告（{stage}）\n\n读取的提交：`{commit}`\n", "## 抽取情况\n\n" + "\n".join(rows) + "\n",
             _section("没认出的", scan.unknown),
             _section("没抽到的", scan.missed()), _section("要核对的", notes), _section("没抽到的字段", _unfilled(items))]
    if stage == "项目级":
        plan = Plan([], [], [], []) if late else _plan(project)
        gone = set(texts) if late else {p[len(doc.PREFIX):] for p in plan.delete}
        manual = []
        if n := len(re.findall(r"^## ", texts.get("00-feature-log.md", ""), re.M)):
            manual.append(f"00-feature-log.md 有 {n} 节没迁：新的功能日志要对应一次收尾的提交，旧的对不上；要查看迁移前的提交")
        if any("insights" in x for x in gone):
            manual.append("旧洞察都按暂缓项抽出：已经转成需求或做完的删掉这条，只留还想做的，由用户确认")
        if any(x.startswith("bugs/") for x in gone):
            manual.append(("" if late else "bugs/ 整个删除：") + "记录只留根因和回归测试，分析过程看迁移前的提交")
        parts.append(_section("要人判断的", manual))
        if late:
            return "\n".join(parts)
        parts += [_section("apply 会删除", plan.delete), _section("保留，其中的旧编号换成新编号或放进反引号", plan.rewrite),
                  _section("保留且一个字节不动（历史档案）", plan.history),
                  _section("没认出、不动（有自己的一套 01–05，或不是 UTF-8 文本），会随合并进主分支", plan.alone)]
    else:
        by: dict[str, list[str]] = {}
        for i in items:
            if i["kind"] == "task":
                by.setdefault(i["status"] or "状态没认出", []).append(i["old_id"])
        asked = [f"{rel}：「{m[2].strip()}」一节里没有编号的条目没抽，还没定的手工写成 question" for rel, t in texts.items() if rel.startswith("01-")
                 for ln in t.splitlines() if (m := _HEAD.fullmatch(ln.strip())) and re.search(r"needs.?review|待确认", m[2], re.I)]
        parts += [_section("旧任务按状态", (f"{s}（{len(x)}）：{'、'.join(x)}" for s, x in by.items())), _section("要人判断的", asked)]
    return "\n".join(parts)


# ---- 写入 ----

class Plan(NamedTuple):
    delete: list[str]
    rewrite: list[str]
    history: list[str]
    alone: list[str]


def _plan(project: Project) -> Plan:
    """git 跟踪的文件各怎么处理；路径相对项目根。"""
    tracked = req._tracked(project)
    delete = old_files(tracked)
    separate = {m[1] for p in tracked if (m := re.fullmatch(r"(.+/)0[1-5][a-z]?-[^/]*\.md", p[len(doc.PREFIX):]))
                and not m[1].startswith(("archive/", "audit/", "requirements/", "bugs/", "insights/", "adr/", "backlog/", "patterns/"))}
    history, rewrite, alone = [], [], []
    for p in sorted(tracked.keys() - set(delete)):
        dd = p[len(doc.PREFIX):]
        if dd.startswith(HISTORY):
            history.append(p)
        elif dd.startswith(tuple(separate)):
            alone.append(p)
        elif p.endswith(".md") and tracked[p] in ("100644", "100755"):
            try:
                with open(os.path.join(project.root, p), "rb") as f:
                    f.read().decode("utf-8")
                rewrite.append(p)
            except UnicodeDecodeError:
                alone.append(p)
            except OSError:  # 只会是让 git 不看改动的文件，_check_ready 会拦
                rewrite.append(p)
    return Plan(delete, rewrite, history, alone)


_SAFE = r"(?<![A-Za-z0-9_./#-])"
# 区间与 `T-01/02`、`T-01a/b` 这种缩写：换掉其中一个意思就变了，整段放反引号
_SPAN = rf"{_SAFE}{_ID}(?:/{_ID})*(?:\s*[~～]\s*(?:{_ID}|[0-9]+)|\s*[–至到]\s*{_ID}|(?:/{_ID})*(?:/(?:[0-9]+[a-z]?|[a-z]))+(?:/(?:{_ID}|[0-9]+[a-z]?|[a-z]))*)(?![A-Za-z0-9_/-]|\.[0-9])"
_PATH = r"(?<![A-Za-z0-9_./#-])[A-Za-z0-9_.#-]*(?:/[A-Za-z0-9_.#-]*)+"
_NAME = rf"{_SAFE}{_ID}(?:-[A-Za-z0-9_-]+)?\.[a-z][a-z0-9]{{0,4}}(?![A-Za-z0-9])"  # 文件名
_TOKEN = re.compile(rf"(?P<span>{_SPAN})|(?P<path>{_PATH})|(?P<name>{_NAME})|{_OLD.pattern}")
_TAG = re.compile(r"</?[A-Za-z][A-Za-z0-9]*(?=[\s/>])[^<>\n]*>")


def _indented(masked: str, text: str) -> str:
    """masked 里的缩进代码块换成空白：空行之后缩进 4 格以上、又不在列表里的。缩进看原文 text，行首的行内代码在 masked 里已是空白。"""
    out, listed, after_blank, code = [], False, True, False
    for ln, src in zip(masked.split("\n"), text.split("\n")):
        deep = re.match(r" {4}| {0,3}\t", src) is not None
        if not ln.strip():
            after_blank = True
        else:
            code = deep and not listed and (after_blank or code)
            if not deep:
                listed = _LISTED.fullmatch(src) is not None or listed and (not after_blank or src[0] == " ")
            after_blank = False
        out.append(" " * len(ln) if code else ln)
    return "\n".join(out)


def renumber(text: str, to: dict[str, list[str]], kept: list[str] | None = None) -> str:
    """正文里的旧编号换成新编号；没有新编号的放进反引号。代码、注释、网址、链接目标、标签、路径、分支名和文件头不动。
    kept：收集原样放进反引号的区间，每项 `<行号>：<原文>`。"""
    masked = _TAG.sub(ids.blank, ids._LINK.sub(ids.blank, ids.COMMENT.sub(ids.blank, ids.strip_code(doc._FRONT.sub(ids.blank, text)))))
    edits: list[tuple[int, int, list[str]]] = []
    for m in _TOKEN.finditer(_indented(masked, text)):
        if m["span"]:
            edits.append((*m.span(), []))
            if kept is not None:
                kept.append(f"{text.count(chr(10), 0, m.start()) + 1}：{m[0]}")
        elif m["path"]:  # `T-1/T-10`、`P1/T-1` 是并列，逐个换；有小写单词的是路径或分支名
            if not re.search(r"[a-z]", _OLD.sub("", m[0])):
                edits += [(m.start() + x.start(), m.start() + x.end(), to.get(x[0], [])) for x in _OLD.finditer(m[0])]
        elif not m["name"]:
            edits.append((*m.span(), to.get(m[0], [])))
    for a, b, new in reversed(edits):
        s = "、".join(new) if new else f"`{text[a:b]}`"
        if not new:  # 挨着别的反引号会连成一段代码
            s = (" " if text[a - 1:a] == "`" else "") + s + (" " if text[b:b + 1] == "`" else "")
        text = text[:a] + s + text[b:]
    return text


def _load(project: Project) -> dict[str, Any]:
    try:
        with open(os.path.join(project.root, DRAFT), encoding="utf-8") as f:
            d: dict[str, Any] = json.load(f)
    except FileNotFoundError:
        used = os.path.lexists(os.path.join(project.root, APPLIED))
        raise KeelError(f"没有 {DRAFT}，" + "先执行 `keel migrate --draft`" + (f"。{APPLIED} 是已经写入过的那份，不会重复写；{REUSE}" if used else ""), 1) from None
    except (OSError, ValueError) as e:
        raise KeelError(f"{DRAFT} 读不出：{e}", 1) from None
    ok = (isinstance(d, dict) and d.get("schema") == "keel.migration.v1" and d.get("stage") in STAGES and isinstance(d.get("source"), str)
          and isinstance(d.get("items"), list) and isinstance(d.get("known", {}), dict))
    if not ok:
        raise KeelError(f"{DRAFT} 的外层被改坏了：只改 items 里的条目和 main_branch；改不回来就移走它，重新 --draft", 1)
    return d


_TOOL_KEYS = {"task": ("status", "commits"), "bug": ("fix_commits",), "adr": ("body",), "backlog": ("detail",)}


class Converted(NamedTuple):
    items: list[dict[str, Any]]    # keel add 的形状，互相引用已换成 @名字
    presets: list[dict[str, Any]]
    olds: list[str]                # 与 items 对应的旧编号，新增的为空
    dropped: list[str]             # 去掉的依赖、来源、相关编号
    kept: list[str]                # 没换号的区间


def _convert(project: Project, d: dict[str, Any], old_docs: Container[str] = ()) -> Converted:
    """old_docs：旧提交里可以复制过来的文件，正文字段指向它们也算有。"""
    kinds, known = _kinds_of(d["stage"]), d.get("known") or {}
    items: list[dict[str, Any]] = []
    olds: list[str] = []
    errs: list[str] = []
    dropped: list[str] = []
    kept: list[str] = []
    names: dict[str, list[str]] = {k: list(v) for k, v in known.items()}
    for n, raw in enumerate(d["items"], 1):
        if not isinstance(raw, dict) or raw.get("kind") not in kinds:
            errs.append(f"第 {n} 条：应为对象，kind 是这一步收的 " + " / ".join(kinds))
            continue
        item = dict(raw)
        old = item.pop("old_id", None)
        if old is not None and not isinstance(old, str):
            errs.append(f"第 {n} 条 `old_id`：应为字符串；新增的条目不写它")
            continue
        item.setdefault("ref", f"@migrated-{n}")
        if old:
            names.setdefault(old, []).append(str(item["ref"]))
        items.append(item)
        olds.append(old or "")
    records._fail(errs)
    presets: list[dict[str, Any]] = []
    for item, old in zip(items, olds):
        kind = item["kind"]
        who = f"{old or item['ref']}（{kind}）"
        item.pop("source_text", None)
        preset: dict[str, Any] = {}
        if (day := item.pop("date", None)) is not None or old:
            if not isinstance(day, str) or _iso(day) != day:
                errs.append(f"{who} `date`：{day!r} 不是今天或更早的 YYYY-MM-DD")
            preset["created_at"] = day
        preset.update({f: v for f in _TOOL_KEYS.get(kind, ()) if (v := item.pop(f, None)) is not None})
        if item.get("slug", "") is None:
            del item["slug"]
        errs += [f"{who} {e}" for e in _preset_errors(project, kind, preset, bool(old), old_docs)]
        for f in [x for x, v in item.items() if x in schema.FIELDS[kind] and v is not None]:
            spec = schema.FIELDS[kind][f]
            if spec.type in ("ref", "refs"):
                item[f] = _refs(f, item[f], names, spec.type == "refs", who, dropped, errs)
            elif f == "target_id":  # 可以是分支名，整个值是编号才换
                if isinstance(item[f], str) and _OLD.fullmatch(item[f]):
                    item[f] = renumber(item[f], names)
            elif spec.type in schema._TEXT_TYPES and f not in schema._NOT_PROSE:
                spans: list[str] = []
                item[f] = _walk(item[f], names, spans)
                kept += [f"{who} 的 {f}：{x.partition('：')[2]}" for x in spans]
        presets.append(preset)
    # 在这里查环，报错才能用旧编号；查环只认 T-<数字>，先按次序编
    at = {str(i["ref"]): f"T-{n}" for n, i in enumerate(items)}
    cards = {at[str(i["ref"])]: {"depends_on": [at.get(str(x), "") for x in deps]} for i in items
             if i["kind"] == "task" and isinstance(deps := i.get("depends_on"), list)}
    errs += ["依赖成环：" + re.sub(r"T-([0-9]+)", lambda m: olds[int(m[1])] or str(items[int(m[1])]["ref"]), ln)
             for ln in tasks.cycle_report(cards)]
    if errs:
        raise KeelError("校验失败，未做任何改动：\n" + "\n".join(errs), 1)
    return Converted(items, presets, olds, dropped, kept)


def _preset_errors(project: Project, kind: str, preset: dict[str, Any], migrated: bool, old_docs: Container[str]) -> list[str]:
    errs = []
    if kind == "task":
        status = preset.get("status")
        if status in ("已完成", "已取消"):
            errs.append(f"`status`：{status} 的卡不迁，删掉这条")
        elif migrated and status is None:
            errs.append("`status`：没认出旧状态，写 待开发 / 进行中 / review_pending；已完成的删掉这条")
    commits = preset.get("fix_commits", [])
    if not isinstance(commits, list) or any(not isinstance(c, str) or not schema.COMMIT_REF.fullmatch(c) for c in commits):
        errs.append("`fix_commits`：应为列表，每项写成 <仓库>@<7-40位小写十六进制sha>")
    for f in ("body", "detail"):
        if (p := preset.get(f)) is not None and not (
                isinstance(p, str) and re.fullmatch(doc.PREFIX + r"(?:adr|backlog)/[^/]+\.md", p)
                and (p in old_docs or os.path.isfile(os.path.join(project.root, p)))):
            errs.append(f"`{f}`：{p!r} 不是 adr/ 或 backlog/ 下已有的文件；没有就写 null")
    return errs


def _refs(field: str, value: Any, names: dict[str, list[str]], many: bool, who: str, dropped: list[str], errs: list[str]) -> Any:
    """引用字段里的旧编号换成 @名字或新编号。前置和来源没迁就去掉并记下，别的字段要模型处理。"""
    out: list[Any] = []
    for x in value if isinstance(value, list) else [value]:
        if not isinstance(x, str) or not _OLD.fullmatch(x):
            out.append(x)
        elif new := names.get(x):
            out += new
        elif field in ("depends_on", "derived_from", "related_ids"):
            dropped.append(f"{who} 的 {field} 去掉了 `{x}`：它没有迁")
        else:
            errs.append(f"{who} `{field}`：{x} 不在草稿里" + ("，编号映射里也没有" if schema._requirement_level(x) is False else "")
                        + "；一起迁就把那条加回来，不迁就改掉这里的引用")
    if many or isinstance(value, list):
        return list(dict.fromkeys(out)) if all(isinstance(x, str) for x in out) else out
    if len(out) > 1:
        errs.append(f"{who} `{field}`：{value} 拆成了 {'、'.join(map(str, out))}，只能选一条；给那条写 ref，这里填它的 @名字")
    return out[0] if out else None


def _walk(v: Any, names: dict[str, list[str]], kept: list[str]) -> Any:
    if isinstance(v, str):
        return renumber(v, names, kept)
    if isinstance(v, list):
        return [_walk(x, names, kept) for x in v]
    return {k: x if k in ("key", "ref") else _walk(x, names, kept) for k, x in v.items()} if isinstance(v, dict) else v


def _named_errors(e: KeelError, olds: list[str]) -> KeelError:
    """报错里的「第 n 条」补上旧编号。"""
    def label(m: re.Match[str]) -> str:
        old = olds[int(m[1]) - 1]
        return m[0] + (f" {old}" if old else "")

    return KeelError(re.sub(r"^第 ([0-9]+) 条", label, str(e), flags=re.M), e.code)


def apply(project: Project) -> list[str]:
    d = _load(project)
    if d["stage"] == "项目级":
        _check_project_stage(project)
        return _apply_new(project, d, late=True) if _late(project) else _apply_project(project, d)
    _check_requirement_stage(project)
    return _apply_new(project, d, late=False)


def _mapping(olds: list[str], new: list[str], known: dict[str, list[str]] | None = None) -> dict[str, list[str]]:
    out = {k: list(v) for k, v in (known or {}).items()}
    for old, rid in zip(olds, new):
        if old:
            out.setdefault(old, []).append(rid)
    return out


def _apply_project(project: Project, d: dict[str, Any]) -> list[str]:
    main = d.get("main_branch")
    if not isinstance(main, str) or not store.is_branch_name(project, main):
        raise KeelError(f"{DRAFT} 的 main_branch 要写主分支名，现在是 {main!r}", 1)
    if main == store.current_branch(project):
        raise KeelError(f"当前就在主分支 {main} 上；从它另开分支再执行", 1)
    if not store.main_refs(project, main):
        raise KeelError(f"本地和 origin 都没有主分支 {main}；改 {DRAFT} 的 main_branch", 1)
    with project.lock():
        plan = _plan(project)
        _check_ready(project, plan)
        if store._git(project.root, "diff", "--quiet", d["source"], "HEAD", "--", doc.PREFIX) is None:
            raise KeelError(f"生成草稿之后 docs/devdocs/ 又有提交；移走 {DRAFT}，重新 --draft", 1)
        conv = _convert(project, d)
        try:
            recs, _, _ = records.prepare(project, conv.items, conv.presets)
        except KeelError as e:
            raise _named_errors(e, conv.olds) from None
        mapping = _mapping(conv.olds, list(recs))
        files: dict[str, Callable[[], object]] = {store.RECORDS_META: lambda: store.init_records(project, main, {}, {}, migrated_from=d["source"])}
        config, lost = _gates(project)
        if config:
            files[gates.GATES_REL] = partial(store.write_atomic, project, gates.GATES_REL, dump(config))
        for rid, rec in recs.items():
            rel = req._record_rel(rid)
            files[rel] = partial(store.write_atomic, project, rel, dump(rec))

        def write(changed: list[str]) -> None:
            extra = [_section("没搬过来的门禁配置", lost), _section("改写了旧编号的文件", changed)]
            with _finishing(project, d, conv, mapping, kept, extra, "阶段一第 6 步"):
                req._write_and_stage(project, {**files, **dict.fromkeys(changed, _written)}, plan.delete)

        kept: list[str] = []
        changed = _rewrite(project, plan.rewrite, mapping, kept, write)
        req._delete(project, plan.delete, "迁移")
    return [f"项目级内容已写入并暂存：{len(recs)} 条记录，删除 {len(plan.delete)} 个旧文件，改写 {len(changed)} 个文件的编号。还没有提交",
            f"下一步见 {REPORT} 末尾；提交前反悔用 {req.restore_hint(project, '迁移')}。{REUSE}"]


def _written() -> None:
    """改写的文件已经写好，_write_and_stage 只需要暂存。"""


def _gates(project: Project) -> tuple[dict[str, Any], list[str]]:
    """旧的门禁配置里还有效的门。"""
    old = project._load(store.STATE_REL + "/gates.json") or {}
    good = {g: v for g, v in old.items() if g in gates.DEFAULT_LEVELS and isinstance(v, dict) and v.get("level") in gates.LEVEL_RANK}
    return good, [f"{g}：{json.dumps(v, ensure_ascii=False)}" for g, v in old.items() if g not in good]


def _rewrite(project: Project, rels: list[str], mapping: dict[str, list[str]], kept: list[str],
             then: Callable[[list[str]], None]) -> list[str]:
    """改写编号后执行 then；任一步失败就把文件还原。返回改过的文件。"""
    old: dict[str, bytes] = {}
    new: dict[str, bytes] = {}
    for rel in rels:
        store.check_generated_links(project, rel)
        with open(os.path.join(project.root, rel), "rb") as f:
            data = f.read()
        spans: list[str] = []
        if (text := renumber(data.decode("utf-8"), mapping, spans).encode("utf-8")) != data:
            old[rel], new[rel] = data, text
        kept += [f"{rel}:{x}" for x in spans]
    done: list[str] = []
    try:
        for rel, text in new.items():
            done.append(rel)
            store.write_atomic(project, rel, text, record=False)
        then(list(new))
    except BaseException:
        for rel in done:
            store.write_atomic(project, rel, old[rel], record=False)
        raise
    return list(new)


# ---- 先接入、后迁移 ----

def adopt(project: Project, main: str | None, code_main: dict[str, str], adoption: dict[str, str]) -> list[str]:
    """旧文档原样挪到 docs/legacy/devdocs/ 并初始化，全部暂存。之后按需从 migrated_from 那个提交搬。"""
    if project.guarded():
        raise KeelError("项目已经接入，不用再执行 init --legacy", 1)
    if not project.old_files():
        raise KeelError("docs/devdocs/ 下没有旧文档，直接执行 keel init", 1)
    _check_short_branch(project)
    main = main or store._default_main(project)
    if main is None or main == store.current_branch(project):
        raise KeelError("判断不出主分支，或当前就在主分支上：从主分支另开短分支，用 --main <主分支名> 指明", 2)
    # migrated_from 只在短分支上的话，压缩合并后会被 git 回收，旧文档就再也搬不进来
    if not any(store._git(project.root, "merge-base", "--is-ancestor", "HEAD", r) is not None for r in store.main_refs(project, main)):
        raise KeelError(f"当前分支有主分支没有的提交，或找不到主分支 {main}：先把已有的提交合入 {main}，再从它另开短分支执行", 1)
    if any(store._git(project.root, "diff", "--quiet", f"HEAD...{r}", "--", doc.PREFIX) is None for r in store.main_refs(project, main)):
        raise KeelError(f"主分支 {main} 上的旧文档有当前分支没有的改动，接入后再合并就搬不进来了：先更新当前分支", 1)
    for rel in (doc.PREFIX.rstrip("/"), store.LEGACY_REL):
        store.check_generated_links(project, rel)
    with project.lock():
        install.install_shim(project, PLUGIN_DIR)  # 顺带让 git 忽略 .keel/，否则工作区不算干净
        found = _plan(project)
        rewrite = [p for p in found.rewrite if p.startswith((doc.PREFIX + "00-baseline.md", doc.PREFIX + "patterns/"))]
        here = tuple(doc.PREFIX + x for x in ("00-baseline.md", "patterns/", *HISTORY))
        move = [p for p in req._tracked(project) if not p.startswith(here)]
        _check_ready(project, Plan(move, rewrite, [], []))
        if os.path.lexists(os.path.join(project.root, store.LEGACY_REL)):
            raise KeelError(f"{store.LEGACY_REL}/ 已存在，未做任何改动；先移走它并提交", 1)
        source = _resolve(project, "HEAD")
        adoption = adoption or _adoption_now(project)
        req.check_adoption(project, adoption)
        mentions = _mentions(project, move, rewrite)
        branches = _touching_branches(project)
        files: dict[str, Callable[[], object]] = {store.RECORDS_META: lambda: store.init_records(
            project, main, code_main, adoption, migrated_from=source, legacy=store.LEGACY_REL)}
        config, lost = _gates(project)
        if config:
            files[gates.GATES_REL] = partial(store.write_atomic, project, gates.GATES_REL, dump(config))
        with _moved(project, move):
            _rewrite(project, rewrite, {}, [], lambda changed: req._write_and_stage(project, {**files, **dict.fromkeys(changed, _written)}, []))
    undo = f"git -C {shlex.quote(project.root)} restore --source=HEAD --staged --worktree -- {doc.PREFIX.rstrip('/')} {store.LEGACY_REL}"
    out = [f"旧文档已挪到 {store.LEGACY_REL}/（{len(move)} 个文件），项目已初始化并暂存，还没有提交",
           "留在原处：00-baseline.md、patterns/、archive/、audit/migration-v3*.md（有的话）；前两处的旧编号放进了反引号"]
    if short := [p for p in rewrite if doc.check_text(project, p, doc._read(project, p))[0]]:  # 旧版基线没有新版的章节标记，提交会被拦
        out.append(f"提交前先补齐，否则提交会被拦（缺什么看 `keel doc check`，怎么补见 retrofit 的 realign.md）：{'、'.join(short)}")
    if mentions:
        out.append(f"这些文件提到了旧路径，请核对（{len(mentions)} 个）：{'、'.join(mentions)}")
    if branches:
        out.append(f"这些分支改过旧文档，以后合并时可能冲突，也可能直接并进旧文档的新位置；并进去的不会出现在迁移草稿里，要手工搬：{'、'.join(branches)}")
    if lost:
        out.append(f"没搬过来的门禁配置：{'；'.join(lost)}")
    if adoption:
        out.append(f"接管提交（提交后不能再改，请核对）：{'、'.join(f'{k}@{v}' for k, v in adoption.items())}")
    else:
        out.append("没有登记接管提交：AGENTS.md 里没有可用的 workspace 声明。先用 /workspace-topology 声明，再执行 "
                   f"`keel init --adoption <仓名>=<接入时该仓的提交>`；代码就在本仓的，提交是 {source}")
    return [*out, f"提交前反悔用 `{undo}`（会一并撤掉这之后在这两处没提交的改动）。以后怎么搬旧内容，见 version-migration.md「先接入、后迁移」"]


def _adoption_now(project: Project) -> dict[str, str]:
    """声明里各代码仓现在的提交；没有声明就不猜仓名。"""
    decl = donegate.declaration(project)
    if decl is None:
        return {}
    names = [os.path.basename(store.main_checkout(project))] if decl[0] == "inline" else list(decl[1])
    return req.adoption(project, [f"{n}=HEAD" for n in names])


def _mentions(project: Project, move: list[str], kept: list[str]) -> list[str]:
    """挪动后要核对路径的文件：docs/devdocs/ 以外提到它或相对链接过来的，加上留在原处、指向已挪走文件的。"""
    out = store._git(project.root, "grep", "-lIzE", r"docs/devdocs|\]\([^)]*devdocs/", "--", ".", ":!" + doc.PREFIX) or b""  # 没找到时退出码是 1
    gone, found = set(move), [x for x in os.fsdecode(out).split("\0") if x]
    for rel in kept:
        text = doc._read(project, rel)
        links = {os.path.normpath(os.path.join(os.path.dirname(rel), x)) for x in re.findall(r"\]\(([^)#\s]+)", text)}
        if gone & (links | set(re.findall(re.escape(doc.PREFIX) + r"[\w./-]+\.\w+", text))):
            found.append(rel)
    return found


def _changed_after(project: Project, commit: str) -> list[str]:
    """接入之后又改过的旧文档：别的分支的改动会随合并直接进 docs/legacy/，而草稿只读 commit。"""
    if not _late(project):
        return []
    old = store.head_blobs(project, (doc.PREFIX,), commit)
    now = store.head_blobs(project, (store.LEGACY_REL + "/",))
    return [p for p, sha in sorted(now.items()) if old.get(doc.PREFIX + p[len(store.LEGACY_REL) + 1:]) != sha]


def _touching_branches(project: Project) -> list[str]:
    """还没合入当前提交、又改过旧文档的分支。"""
    refs = store._git(project.root, "for-each-ref", "--no-merged", "HEAD", "--format=%(refname)", "refs/heads", "refs/remotes") or b""
    return [r.split("/", 2)[2] for r in refs.decode().split() if not r.endswith("/HEAD")
            and store._git(project.root, "diff", "--quiet", f"HEAD...{r}", "--", doc.PREFIX) is None]


@contextmanager
def _moved(project: Project, rels: list[str]) -> Iterator[None]:
    """把 rels 挪到 docs/legacy/devdocs/ 并暂存；挪动或 with 里的步骤失败就全部挪回。调用方保证这两处的暂存区与 HEAD 相同。"""
    new = {p: f"{store.LEGACY_REL}/{p[len(doc.PREFIX):]}" for p in rels}
    root, before = project.root, project.manifest()
    none = "0" * len(req._head(project))
    try:
        # 沿用暂存区里的模式和 sha：重新算会丢执行位，换行转换还可能改内容
        entries = (x.partition("\t") for x in req._git_z(project, "ls-files", "-s", "-z", "--", doc.PREFIX))
        lines = [f"{info.rsplit(' ', 1)[0]}\t{new[p]}\0" + f"0 {none}\t{p}\0" for info, _, p in entries if p in new]
        if store._git(root, "update-index", "-z", "--index-info", stdin=os.fsencode("".join(lines))) is None:
            raise KeelError("改暂存区失败，未做任何改动；可能有别的 git 命令在运行，或残留了 index.lock", 3)
        project.save_manifest({**before, **dict.fromkeys(rels, store.DELETED)})  # 否则会被当成手删台账
        for p, to in new.items():
            os.makedirs(os.path.dirname(os.path.join(root, to)), exist_ok=True)
            os.rename(os.path.join(root, p), os.path.join(root, to))
        req._remove_empty_dirs(project, rels, doc.PREFIX)
        yield
    except BaseException:
        for p, to in new.items():
            if os.path.lexists(os.path.join(root, to)):
                os.makedirs(os.path.dirname(os.path.join(root, p)), exist_ok=True)
                os.replace(os.path.join(root, to), os.path.join(root, p))
        req._remove_empty_dirs(project, new.values(), os.path.dirname(store.LEGACY_REL))
        store._git(root, "reset", "-q", "--", doc.PREFIX, store.LEGACY_REL)
        project.save_manifest(before)
        raise


def _apply_new(project: Project, d: dict[str, Any], late: bool) -> list[str]:
    """只新增记录，不删不改现有文件。late：接入之后搬项目级内容，否则是需求级。"""
    texts, saved = _texts(project, d["source"]), False
    conv = _convert(project, d, {doc.PREFIX + rel for rel in texts} if late else ())
    if late:  # 决策和暂缓项的正文；已经有的可能是上次搬来、用户又改过的，不覆盖
        bodies = {str(p) for x in conv.presets for f in ("body", "detail") if (p := x.get(f))}
        copies = {rel: texts[rel[len(doc.PREFIX):]] for rel in sorted(bodies) if not os.path.lexists(os.path.join(project.root, rel))}
        if garbled := [rel for rel, t in copies.items() if "\ufffd" in t]:
            raise KeelError(f"正文不是 UTF-8，照抄会变成乱码，没有写入：{'、'.join(garbled)}。把草稿里这些条目的 body / detail 改成 null，写入后再手工转码补上", 1)
    else:
        copies = {CONVERTED + rel: t for rel, t in texts.items() if re.fullmatch(r"0[1-3][a-z]?-[^/]*\.md", rel)}
    try:
        with write_session(project, requirement=not late):
            if not late and d.get("branch") != (now := store.current_branch(project)):  # 草稿不进 git，切了分支还在
                raise KeelError(f"这份草稿是给需求分支 {d.get('branch')} 的，当前在 {now}；没有写入，草稿还在。回到 {d.get('branch')} 再 `keel migrate --apply`；"
                                f"要迁进当前需求，把 {DRAFT} 移走，重新 --draft", 1)
            if late and _known(project) != d.get("known"):  # 别的 worktree 或克隆出草稿之后，又有搬进来的
                raise KeelError(f"出草稿之后编号映射变了，再写入可能重复登记；没有写入。移走 {DRAFT}，重新 --draft", 1)
            recs, meta, counters = records.prepare(project, conv.items, conv.presets)
            mapping, kept = _mapping(conv.olds, list(recs), d.get("known")), list[str]()
            before = project.manifest()
            try:
                for rel, text in copies.items():
                    spans: list[str] = []
                    _write(project, rel, renumber(text, mapping, spans))
                    kept += [f"{rel}:{x}" for x in spans]
                step = "「先接入、后迁移」一节" if late else "阶段二第 5 步"
                with _finishing(project, d, conv, mapping, kept, [], step):  # 记录最后写：前面哪步失败，重跑都不会重复
                    records._save_new(project, meta, counters, list(recs.values()))
            except BaseException:
                if late:
                    store.withdraw(project, list(copies), before)
                raise
            saved = True
    except (KeelError, OSError) as e:
        if saved:
            raise KeelError(f"{len(recs)} 条记录已写入，别再执行 migrate --apply；只是视图没生成，处理好原因后 `keel render`。原因：{e}", 3) from None
        raise _named_errors(e, conv.olds) if isinstance(e, KeelError) else e from None
    if late:
        return [f"已写入 {len(recs)} 条记录，复制了 {len(copies)} 篇正文；现有文件没有改动。还没有提交",
                f"把 {REPORT} 末尾的编号映射整张抄进 {doc.PREFIX}{OLD_REPORT}，再一起提交；以后靠它判断哪些搬过"]
    return [f"没做完的需求已写入：{len(recs)} 条记录。还没有提交",
            f"换过编号的旧文档在 {CONVERTED}，下一步见 {REPORT} 末尾"]


@contextmanager
def _finishing(project: Project, d: dict[str, Any], conv: Converted, mapping: dict[str, list[str]], kept: list[str],
               extra: list[str], step: str) -> Iterator[None]:
    """先补报告、把草稿改名，再由调用方写台账：写完之后不剩会失败的步骤，重跑也没有草稿可用。写入失败则两样都还原。"""
    report, draft_path, applied = (os.path.join(project.root, x) for x in (REPORT, DRAFT, APPLIED))
    try:
        with open(report, encoding="utf-8") as f:
            before = f.read()
    except FileNotFoundError:
        before = ""
    table = "\n".join(["| 旧编号 | 新编号 |", "|---|---|", *(f"| `{o}` | {'、'.join(n)} |" for o, n in mapping.items())]) if mapping else "无"
    renamed = False
    try:
        _write(project, REPORT, "\n".join([
            before, f"# 写入结果（{d['stage']}）\n", _section("去掉的依赖、来源和相关编号", conv.dropped),
            _section("没换号的区间，原样放进了反引号", [*conv.kept, *kept]), *extra, _section("下一步", [f"从 retrofit 的 version-migration.md {step}接着做"]), f"## 编号映射\n\n{table}\n"]))
        os.replace(draft_path, applied)
        renamed = True
        yield
    except BaseException:
        if renamed:
            os.replace(applied, draft_path)
        _write(project, REPORT, before)
        raise
