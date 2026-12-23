#!/usr/bin/env python3
"""keel —— 任务 / backlog 状态的唯一写入口。仅标准库，Python >= 3.9。"""
from __future__ import annotations

import argparse
import os
import sys
import unittest
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from keellib import backlog, events, gates, idscan, install, migrate, movecheck, schema, store, tasks  # noqa: E402
from keellib.common import write_session  # noqa: E402


def cmd_init(project: store.Project) -> int:
    if project.needs_migration():
        raise store.KeelError("项目台账还是 tasks.v2 / backlog.v2 格式，要先迁移到 keel 3.x：告诉用户需要迁移，经同意后走 pipeline 的规范升级流程（先预览，再确认执行）", 3)
    with project.lock():
        store.require_intact(project)
        store.cleanup_tmp(project)
        store.init_state(project)
    print("keel 状态已初始化：" + store.STATE_REL)
    return 0


def cmd_render(project: store.Project) -> int:
    with write_session(project, regen=True):
        pass  # 会话结束时 render_all 重新生成
    return 0


def cmd_task(project: store.Project, a: argparse.Namespace) -> int:
    k = a.task_cmd
    if k == "add":
        print(tasks.add(project, a.title, a.source, a.derived_from, a.profile, a.depends, a.milestone, a.layer,
                         a.batch))
    elif k == "set":
        opts = {f: getattr(a, f) for f in tasks.SET_FIELDS if getattr(a, f) is not None}
        if not opts:
            raise store.KeelError("至少给一个要改的字段，如 --status", 2)
        tasks.set_fields(project, a.id, opts)
    elif k == "commit":
        tasks.commit(project, a.id, a.ref, a.note, a.kind, a.branch)
    elif k == "archive":
        tasks.archive(project, a.id)
    elif k == "get":
        print("\n".join(tasks.diff_ranges(project, a.id)) if a.diff_range else tasks.get(project, a.id))
    elif k == "diff":
        print(tasks.group_diff(project, a.batch), end="")
    elif k == "groups":
        print("\n".join(tasks.groups(project, a.status)))
    else:
        if a.ready and a.status:
            raise store.KeelError("--ready 与 --status 不能同时给（--ready 只列待开发的卡）", 2)
        if a.plan is not None:
            if a.status:
                raise store.KeelError("--plan 与 --status 不能同时给", 2)
            print("\n".join(tasks.plan(project, a.plan)))
            return 0
        if a.cycles:
            found = tasks.cycle_lines(project)
            print("\n".join(found) or "# 无依赖环")
            return 1 if found else 0
        print("\n".join(tasks.list_lines(project, a.status, a.fields, a.ready)))
    return 0


def cmd_backlog(project: store.Project, a: argparse.Namespace) -> int:
    k = a.backlog_cmd
    if k == "park":
        print(backlog.park(project, a.source_id, a.note, a.by, a.related, a.append))
    elif k == "get":
        print(backlog.get(project, a.anchor))
    elif k == "list":
        print("\n".join(backlog.list_lines(project, a.status, a.fields)))
    else:
        def fn(e: dict[str, Any]) -> None:
            if k == "note":
                e["note"] = a.note
            elif k == "reactivate":
                e.update(status="reactivated", target_flow=a.target_flow, target_id=a.target_id)
            elif k == "close":
                e.update(status="closed", reason=a.reason)
            else:
                e.update(status="superseded", superseded_by=a.by_id)
        backlog.transition(project, a.anchor, fn)
    return 0


def self_test() -> int:
    suite = unittest.defaultTestLoader.discover(os.path.join(HERE, "tests"), top_level_dir=os.path.join(HERE, "tests"))
    return 0 if unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful() else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="keel")
    ap.add_argument("--root", help="项目根（默认：当前目录所在 git 仓库根）")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("init", help="初始化 state/ 与 manifest")
    sub.add_parser("render", help="重新生成台账区与 backlog.md")
    sp = sub.add_parser("schema", help="打印任务 / backlog 字段定义")
    sp.add_argument("kind", choices=["task", "backlog"])
    tp = sub.add_parser("task", help="任务增改归档查询").add_subparsers(dest="task_cmd", required=True)
    p = tp.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--derived-from")
    p.add_argument("--profile")
    p.add_argument("--depends")
    p.add_argument("--milestone")
    p.add_argument("--layer")
    p.add_argument("--batch", help="审查组：有 F 填 F 编号，缺省为本卡编号")
    p = tp.add_parser("set")
    p.add_argument("id")
    for f in tasks.SET_FIELDS:
        p.add_argument("--" + f.replace("_", "-"), dest=f)
    p = tp.add_parser("commit")
    p.add_argument("id")
    p.add_argument("ref")
    p.add_argument("--note", required=True)
    p.add_argument("--kind", choices=list(schema.COMMIT_KINDS))
    p.add_argument("--branch", help="集成目标分支，只和 --kind integration 一起用")
    tp.add_parser("archive").add_argument("id")
    p = tp.add_parser("get")
    p.add_argument("id")
    p.add_argument("--diff-range", action="store_true")
    tp.add_parser("diff", help="审查组内各卡登记提交的 git show 合集").add_argument("batch")
    tp.add_parser("groups", help="各审查组的齐备情况").add_argument("--status", help="只列含该状态成员的组")
    p = tp.add_parser("list")
    p.add_argument("--status")
    p.add_argument("--fields")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--ready", action="store_true", help="只列依赖都已解开、可以开工的待开发卡")
    g.add_argument("--plan", nargs="*", metavar="T 指定符",
                   help="目标（可多个，如 T-1~T-5,T-8 T-12；缺省=全部待开发/进行中）的依赖闭包，按拓扑序输出开工队列")
    g.add_argument("--cycles", action="store_true", help="全图依赖环（含已归档卡）：每个有环分量列一条代表环及全部成员，有环返回 1")
    bp = sub.add_parser("backlog", help="backlog 入池、迁移与查询").add_subparsers(dest="backlog_cmd", required=True)
    p = bp.add_parser("park")
    p.add_argument("source_id")
    p.add_argument("--note", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--related")
    p.add_argument("--append", action="store_true")
    for name, opts in (("note", ["--note"]), ("reactivate", ["--target-flow", "--target-id"]),
                       ("close", ["--reason"]), ("supersede", ["--by-id"])):
        p = bp.add_parser(name)
        p.add_argument("anchor")
        for o in opts:
            p.add_argument(o, required=True)
    bp.add_parser("get").add_argument("anchor")
    p = bp.add_parser("list")
    p.add_argument("--status")
    p.add_argument("--fields")
    p = sub.add_parser("check", help="K1–K4、K6 门禁检查")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--paths", nargs="+")
    p.add_argument("--msg", metavar="FILE", help="只扫提交信息里的编号，只提醒，退出码恒为 0")
    p = sub.add_parser("move-check", help="判定 diff 是逐字搬动还是夹带胶水")
    p.add_argument("rev_range")
    p.add_argument("paths", nargs="*")
    gp = sub.add_parser("gate", help="档位与命中报告").add_subparsers(dest="gate_cmd", required=True)
    p = gp.add_parser("set")
    p.add_argument("gate")
    p.add_argument("level")
    p.add_argument("--reason", required=True)
    gp.add_parser("report").add_argument("--since")
    p = sub.add_parser("migrate", help="tasks.v2 / backlog.v2 迁移到 state/（默认 --dry-run）")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--apply", action="store_true")
    p.add_argument("--map-status", action="append", default=[], metavar="原值=目标值")
    p.add_argument("--allow-partial", action="store_true")
    p = sub.add_parser("event", help="客户端中立的事件入口（adapter 调用）")
    p.add_argument("event", choices=["pre", "post", "session-start"])
    p.add_argument("--client", default="unknown")
    p.add_argument("--kind", choices=["edit", "shell"], default="edit")
    p.add_argument("--path", action="append", default=[])
    p.add_argument("--command", default="")
    sub.add_parser("git-hook", help="git pre-commit 串接").add_subparsers(dest="git_hook_cmd", required=True).add_parser("install")
    sub.add_parser("state", help="状态确认").add_subparsers(dest="state_cmd", required=True).add_parser("accept")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.cmd:
        ap.print_usage(sys.stderr)
        return 2
    if args.cmd == "schema":
        print(schema.describe(args.kind))
        return 0
    if args.cmd == "event":
        return events.main(args.root, args.event, args.kind, args.path, args.command, args.client)
    try:
        project = store.Project.find(args.root or os.getcwd())
        if args.cmd == "git-hook":
            out = install.git_hook_install(project)
            if out:
                print(out)
            return 0
        if args.cmd == "task":
            return cmd_task(project, args)
        if args.cmd == "check" and args.msg:
            with open(args.msg, encoding="utf-8", errors="replace") as mf:
                if ids := idscan.scan_message(mf.read(), idscan.configured_comment_char(project)):
                    print(idscan.format_warning(ids), file=sys.stderr)
            return 0
        if args.cmd == "check":
            return gates.run_check(project, args.staged, args.paths)
        if args.cmd == "move-check":
            moved, glue = movecheck.run(project.root, args.rev_range, args.paths)
            print(f"搬动 {moved} 行，胶水 {len(glue)} 行，其中疑似改逻辑 {sum(x.logic for x in glue)} 行")
            for x in glue:
                print(f"{x.path}:{x.line} {x.sign} {x.text}{'  ← 改逻辑' if x.logic else ''}")
            return 0
        if args.cmd == "gate":
            if args.gate_cmd == "set":
                gates.gate_set(project, args.gate, args.level, args.reason)
            else:
                print(gates.report(project, args.since))
            return 0
        if args.cmd == "state":
            gates.accept(project)
            return 0
        if args.cmd == "migrate":
            return migrate.run(project, args.apply, args.map_status, args.allow_partial)
        if args.cmd == "render":
            return cmd_render(project)
        return cmd_backlog(project, args) if args.cmd == "backlog" else cmd_init(project)
    except store.KeelError as e:
        print(str(e), file=sys.stderr)
        return e.code
    except Exception as e:  # 退出码 3 = 内部错误，不与 1（被门拦下）混淆
        print(f"keel 内部错误：{e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
