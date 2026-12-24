"""backlog 子命令：park、迁移、查询的便捷入口；读写与校验都走 records。"""
from __future__ import annotations

from typing import Any

from . import ids, records
from .store import KeelError, Project


def _check_id(rid: str) -> str:
    k = ids.kind_of(rid)
    if k is None or k.kind != "backlog":
        raise KeelError(f"编号格式不对：{rid!r}，应为 BL-<日期>-<短名>", 2)
    return rid


def park(project: Project, slug: str, note: str, by: str, origin: str | None, related: str | None) -> str:
    return records.add(project, [{
        "kind": "backlog", "slug": slug, "note": note, "created_by_skill": by, "origin": origin,
        "related_ids": [x.strip() for x in (related or "").split(",") if x.strip()]}])[0]


def transition(project: Project, rid: str, patch: dict[str, Any]) -> None:
    records.update(project, _check_id(rid), patch, parked_only=True)


def get(project: Project, rid: str) -> str:
    return records.get(project, _check_id(rid))


def list_lines(project: Project, status: str | None, fields: str | None) -> list[str]:
    found, bad = records.load(project, "backlog")
    want = {x.strip() for x in status.split(",")} if status else None
    cols = [x.strip() for x in (fields or "id,status,note").split(",") if x.strip()]
    lines = [" · ".join("" if (v := e.get(c)) is None else str(v) for c in cols)
             for e in found.values() if want is None or e.get("status") in want]
    return [*lines, records.scan_line(found, bad)]
