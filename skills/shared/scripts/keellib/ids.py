"""前缀的唯一登记处，以及按登记表识别、生成编号。"""
from __future__ import annotations

import re
from collections.abc import Collection, Iterator
from typing import NamedTuple

from . import store


class Kind(NamedTuple):
    prefix: str
    kind: str
    numbering: str  # "seq"：流水号；"dated"：日期 + 短名
    rel_dir: str    # docs/devdocs/ 下
    owner: str


KINDS: tuple[Kind, ...] = (
    Kind("F", "goal", "seq", "state/goals", "requirements"),
    Kind("M", "milestone", "seq", "state/milestones", "requirements"),
    Kind("REQ", "req", "seq", "state/reqs", "requirements"),
    Kind("AC", "ac", "seq", "state/acs", "requirements"),
    Kind("Q", "question", "seq", "state/questions", "requirements"),
    Kind("TC", "case", "seq", "state/cases", "verify"),
    Kind("T", "task", "seq", "state/tasks", "system-design / dev-workflow"),
    Kind("BUG", "bug", "dated", "records/bugs", "bugfix"),
    Kind("ADR", "adr", "dated", "records/adr", "system-design / retrofit"),
    Kind("BL", "backlog", "dated", "records/backlog", "backlog / requirements"),
)
# 功能日志没有编号，不在登记表里；文件名是 ledger_commit 的前 12 位
LOG = Kind("", "log", "", "records/log", "pipeline")
LOG_READONLY = "功能日志没有编号，只由 `keel req close` 和 `keel req abandon` 写，写完不改；查看用 `keel list log`"

_SLUG = r"[a-z0-9-]{3,40}"
# 数字用 [0-9]：\d 会匹配全角数字
_TAIL = {"seq": r"[0-9]+", "dated": rf"[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}-{_SLUG}(?:-[0-9]+)?"}
# 不带边界，由使用方按各自的场景加
ID_PATTERN = "(?:{})".format("|".join(
    "(?:{})-{}".format("|".join(k.prefix for k in KINDS if k.numbering == n), tail) for n, tail in _TAIL.items()))

# 边界只认 ASCII：正文里编号常紧贴中文
_REF = re.compile(rf"(?<![A-Za-z0-9_-]){ID_PATTERN}(?![A-Za-z0-9_-])")
# 代码围栏，或行内跨度；行内跨度不越过空行和 keel 标记行，否则落单的反引号会吞掉后面几段的引用或标记
_CODE = re.compile(r"^ {0,3}(?:(`{3,})[^`\n]*|(~{3,})[^\n]*)\n.*?^ {0,3}(?:\1`*|\2~*)[ \t]*\r?$"
                   r"|(?<!`)(`+)(?!`)(?:(?!\n[ \t]*(?:\r?\n|<!-- keel:)).)+?(?<!`)\3(?!`)", re.DOTALL | re.MULTILINE)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
# 链接目标、引用式链接的定义（[^1]: 是脚注，不算）、裸网址；网址只认 ASCII，不含括号外的 ) 和表格竖线
_LINK = re.compile(r"\]\((?:[^()\n]|\([^()\n]*\))*\)"
                   r"|^ {0,3}\[(?!\^)[^\]\n]+\]:[ \t]*\S+"
                   r"|[A-Za-z]+://(?:[!#-'*-;=?-Z\\^-{}~]|\([!#-'*-;=?-Z\\^-{}~]*\))+", re.MULTILINE)


def by_kind(kind: str) -> Kind:
    for k in (*KINDS, LOG):
        if k.kind == kind:
            return k
    raise store.KeelError(f"没有类型 {kind!r}，可用：" + " / ".join(k.kind for k in KINDS), 2)


def kind_of(rid: str) -> Kind | None:
    if not re.fullmatch(ID_PATTERN, rid):
        return None
    return next(k for k in KINDS if k.prefix == rid.partition("-")[0])


def blank(m: re.Match[str]) -> str:
    """匹配到的内容换成等长空白，保留换行：位置与原文对得上。"""
    return re.sub(r"[^\n]", " ", m[0])


def strip_code(text: str) -> str:
    return _CODE.sub(blank, text)


def iter_refs(text: str) -> Iterator[re.Match[str]]:
    """正文里引用编号的地方；代码、HTML 注释、网址与链接目标里的不算。"""
    return _REF.finditer(_LINK.sub(blank, COMMENT.sub(blank, strip_code(text))))


def find_refs(text: str) -> list[str]:
    return list(dict.fromkeys(m[0] for m in iter_refs(text)))


def find_names(text: str, names: Collection[str]) -> list[re.Match[str]]:
    """成组写入时文字里的 @名字；代码、网址与链接目标里的不算。边界只认 ASCII，同编号引用。"""
    if not names:
        return []
    masked = _LINK.sub(lambda m: " " * len(m[0]), strip_code(text))  # 等长，位置与原文对得上
    pattern = "(?<![A-Za-z0-9])(?:{})(?![A-Za-z0-9_-])".format("|".join(map(re.escape, sorted(names, key=len, reverse=True))))
    return list(re.finditer(pattern, masked))


def replace_names(text: str, names: dict[str, str]) -> str:
    for m in reversed(find_names(text, names)):
        text = text[:m.start()] + names[m[0]] + text[m.end():]
    return text


def check_slug(slug: str) -> None:
    if not re.fullmatch(_SLUG, slug):
        raise store.KeelError(f"短名格式不对：{slug!r}，改成 3–40 个小写字母、数字或连字符")


def dated_id(prefix: str, date: str, slug: str, taken: set[str]) -> str:
    check_slug(slug)
    base = rid = f"{prefix}-{date}-{slug}"
    n = 1
    while rid in taken:
        n += 1
        rid = f"{base}-{n}"
    return rid
