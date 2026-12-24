"""布局清单（skills/shared/devdocs-layout.json）的读取与匹配。

health-lint 的 layout/* 规则与 keel 的体积分档、未登记路径门共用本模块。
"""
from __future__ import annotations

import json
import os
import re
from typing import NamedTuple

LAYOUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "devdocs-layout.json")

SIZE_TARGET = 32 * 1024  # 单个文件的目标体积：生成视图的分页与 keel K4 共用

_TOKEN_RE = {"N": r"\d+", "slug": r"[A-Za-z0-9_-]+", "any": r"[^/]+"}


class LayoutRow(NamedTuple):
    pattern: re.Pattern[str]
    owner: str
    parent: str | None
    lifetime: str  # "需求" | "项目"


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
        elif pattern[i:] == "/**":
            out.append(r"(?:/[^/]+)+")
            i += 3
        else:
            out.append(re.escape(c))
            i += 1
    return "".join(out)


def load_layout(path: str | None = None) -> list[LayoutRow]:
    """读布局清单 JSON。

    ⛔ 清单缺失、为空或任一行不合法一律抛 RuntimeError —— 静默返回空表会让
    layout/unknown-path 把项目里每个文件都判成「待分类」，是最糟的失效形态。
    """
    p = path or LAYOUT_FILE
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise RuntimeError(f"布局清单读不到：{p}：{e}") from e
    if not isinstance(data, list) or not data:
        raise RuntimeError(f"布局清单应为非空数组：{p}")
    rows: list[LayoutRow] = []
    for n, item in enumerate(data, 1):
        ok = (isinstance(item, dict)
              and all(isinstance(item.get(k), str) and item[k] for k in ("path", "owner"))
              and "parent" in item and (item["parent"] is None or isinstance(item["parent"], str))
              and item.get("lifetime") in ("需求", "项目"))
        if not ok:
            raise RuntimeError(f"布局清单第 {n} 行缺字段或取值不对：{p}：{item}")
        rows.append(LayoutRow(re.compile(pat_to_re(item["path"])), item["owner"],
                              item["parent"], item["lifetime"]))
    return rows


def match(rows: list[LayoutRow], rel_dd: str) -> LayoutRow | None:
    """rel_dd 相对 docs/devdocs/；返回第一条匹配行，未登记为 None。"""
    for row in rows:
        if row.pattern.fullmatch(rel_dd):
            return row
    return None


def lifetime_of(rows: list[LayoutRow], rel_dd: str) -> str | None:
    row = match(rows, rel_dd)
    return row.lifetime if row else None


def indexed(parent_text: str, rel_dd: str) -> bool:
    """主文件正文是否含分册文件名（只保证可发现性下限，不校验链接目标）。"""
    return os.path.basename(rel_dd) in parent_text
