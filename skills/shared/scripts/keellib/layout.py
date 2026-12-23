"""布局清单（skills/shared/devdocs-layout.md）的解析与匹配。

health-lint 的 layout/* 规则与 keel 的体积分档、未登记路径门共用本模块。
"""
from __future__ import annotations

import os
import re
from typing import NamedTuple

LAYOUT_DOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "devdocs-layout.md")

_PATH_RE = re.compile(r"^`([^`]+)`$")
_TOKEN_RE = {"N": r"\d+", "slug": r"[A-Za-z0-9_-]+", "any": r"[^/]+"}


class LayoutRow(NamedTuple):
    pattern: re.Pattern[str]
    owner: str
    parent: str | None
    size_gate: str  # "拦" | "只警告"


def pat_to_re(pattern: str) -> str:
    """清单路径模式 → 正则源串。语法见 devdocs-layout.md「路径模式语法」节。

    ⛔ 未知 token 与 {}/<> 不闭合一律抛 RuntimeError —— 静默兜底成 `[^/]+` 或让
    str.index() 的裸 ValueError 冒出去，都是同一种失效形态（见 load_layout 的注释）。
    """
    out: list[str] = []
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if c == "{":
            j = pattern.find("}", i)
            if j == -1:
                raise RuntimeError(f"布局清单路径模式 {{ 未闭合：{pattern}")
            alts = [re.escape(a) for a in pattern[i + 1:j].split(",")]
            out.append("(?:" + "|".join(alts) + ")")
            i = j + 1
        elif c == "<":
            j = pattern.find(">", i)
            if j == -1:
                raise RuntimeError(f"布局清单路径模式 < 未闭合：{pattern}")
            tok = pattern[i + 1:j]
            if tok not in _TOKEN_RE:
                raise RuntimeError(f"布局清单路径模式含未知记法 <{tok}>：{pattern}")
            out.append(_TOKEN_RE[tok])
            i = j + 1
        elif pattern.startswith("**/", i):
            out.append(r"(?:[^/]+/)*")
            i += 3
        else:
            out.append(re.escape(c))
            i += 1
    return "".join(out)


def load_layout(path: str | None = None) -> list[LayoutRow]:
    """解析布局清单「## 清单」节的表，第 4 列「体积门」缺省视为 `拦`。

    只收「## 清单」标题之后、下一个「## 」标题之前的行 —— 清单文件里还有路径模式语法 /
    双形态存储 / 阈值分工等说明性表格，逐行匹配会把它们的示例行也当成清单条目。

    ⛔ 清单缺失或零可解析行一律抛 RuntimeError —— 静默返回空表会让
    layout/unknown-path 把项目里每个文件都判成「待分类」，是最糟的失效形态。
    """
    p = path or LAYOUT_DOC
    try:
        with open(p, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise RuntimeError(f"布局清单读不到：{p}：{e}") from e
    lines = text.split("\n")
    rows: list[LayoutRow] = []
    in_section = False
    for n, ln in enumerate(lines, 1):
        if ln.startswith("## "):
            in_section = ln.strip() == "## 清单"
            continue
        if not in_section:
            continue
        if not ln.startswith("|") or "相对路径模式" in ln or not ln.strip("|-: \t"):
            continue  # 说明文字、表头、分隔线
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        where = f"{os.path.basename(p)}:{n}：{ln}"
        pm = _PATH_RE.match(cells[0])
        if not pm or len(cells) not in (3, 4) or not cells[1]:
            raise RuntimeError(f"布局清单数据行无法解析：{where}")
        parent = cells[2]
        if parent != "—" and not _PATH_RE.match(parent):
            raise RuntimeError(f"布局清单数据行无法解析：{where}")
        gate = cells[3] if len(cells) == 4 and cells[3] else "拦"
        if gate not in ("拦", "只警告"):
            raise RuntimeError(f"布局清单体积门列只认「拦」「只警告」，得到「{gate}」：{ln}")
        rows.append(LayoutRow(re.compile(pat_to_re(pm.group(1))), cells[1],
                              None if parent == "—" else parent.strip("`"),
                              gate))
    if not rows:
        if not any(ln.strip() == "## 清单" for ln in lines):
            raise RuntimeError(f"布局清单缺少「## 清单」节：{p}")
        raise RuntimeError(f"布局清单无可解析行：{p}")
    return rows


def match(rows: list[LayoutRow], rel_dd: str) -> LayoutRow | None:
    """rel_dd 相对 docs/devdocs/；返回第一条匹配行，未登记为 None。"""
    for row in rows:
        if row.pattern.fullmatch(rel_dd):
            return row
    return None


def indexed(parent_text: str, rel_dd: str) -> bool:
    """主文件正文是否含分册文件名（只保证可发现性下限，不校验链接目标）。"""
    return os.path.basename(rel_dd) in parent_text
