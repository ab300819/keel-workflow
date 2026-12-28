#!/usr/bin/env python3
"""keel —— 任务与各类记录的唯一写入口。仅标准库，Python >= 3.9。"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from keellib import (  # noqa: E402
    backlog,
    doc,
    events,
    gates,
    ids,
    idscan,
    install,
    migrate,
    movecheck,
    prefs,
    records,
    render,
    req,
    schema,
    stage,
    store,
    tasks,
    trace,
)
from keellib.common import write_session  # noqa: E402


LIST_FILTERS = tuple(dict.fromkeys(f for fields in schema.FIELDS.values() for f in fields))


def _read_stdin() -> bytes:
    """标准输入是终端时不读：没人会在那里敲 JSON，读了只会一直等。"""
    return b"" if sys.stdin.isatty() else sys.stdin.buffer.read()


def _repo_branches(project: store.Project, items: list[str], option: str) -> dict[str, str]:
    """可重复的 <仓名>=<分支> 选项 -> 映射。"""
    out: dict[str, str] = {}
    for item in items:
        repo, _, branch = item.partition("=")
        if not repo or not store.is_branch_name(project, branch):
            raise store.KeelError(f"{option} {item!r} 格式不对，应为 <仓名>=<分支>", 2)
        if repo in out:
            raise store.KeelError(f"{option} 里 {repo} 重复，每个仓只登记一个分支", 2)
        out[repo] = branch
    return out


def cmd_init(project: store.Project, main_branch: str | None, code_main: list[str], adoption: list[str], legacy: bool) -> int:
    if not legacy:
        project.require_not_old()
    mains = _repo_branches(project, code_main, "--code-main")
    req.check_code_names(project, mains, "--code-main")
    adopted = req.adoption(project, adoption)
    if legacy:
        print("\n".join(migrate.adopt(project, main_branch, mains, adopted)))
        return 0
    with project.lock():
        store.require_intact(project)
        store.cleanup_tmp(project)
        install.install_shim(project, install.PLUGIN_DIR)  # 顺带让 git 忽略 .keel/
        req.check_adoption(project, adopted)  # 等锁时别的进程可能刚登记过，按锁内的配置判
        store.init_records(project, main_branch, mains, adopted)
    print("keel 项目已初始化：" + store.RECORDS_META)
    return 0


def cmd_render(project: store.Project) -> int:
    with write_session(project, requirement=False, regen=True):  # 会话结束时 render_all 重新生成
        for path in render.keep_overwritten(project):
            print(render.KEPT.format(path))
        render.project_views(project)
    if left := sorted({v.split("#")[0] for v in store.integrity_violations(project)}):
        raise store.KeelError("这些文件的生成内容被手改或删除，在这里没法重新生成（只在需求分支上、文件还在时生成）；"
                              f"用 `git checkout HEAD -- {' '.join(left)}` 还原（会丢掉文件里未提交的改动），HEAD 里没有的直接移走", 3)
    return 0


def cmd_req(project: store.Project, a: argparse.Namespace) -> int:
    if a.req_cmd == "close":
        data = _read_stdin()
        req.close(project, records.parse_patch(data) if data.strip() else None)
        return 0
    if a.req_cmd == "abandon":
        print("\n".join(req.abandon(project, a.branch, a.reason, a.keep)))
        return 0
    req.start(project, a.title, _repo_branches(project, a.code, "--code"))
    return 0


def cmd_task(project: store.Project, a: argparse.Namespace) -> int:
    k = a.task_cmd
    if k == "add":
        print("\n".join(records.add(project, records.parse_items(_read_stdin(), "task"))))
    elif k == "set":
        opts = {f: getattr(a, f) for f in schema.TASK_SET if getattr(a, f) is not None}
        if not opts:
            raise store.KeelError("至少给一个要改的字段，如 --status", 2)
        tasks.set_fields(project, a.id, opts)
    elif k == "commit":
        tasks.commit(project, a.id, a.ref, a.note, a.kind)
    elif k == "precheck":
        tasks.precheck(project, a.test, a.code)
        print("预检通过：测试先于代码，之后没改过测试")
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
        print(backlog.park(project, a.slug, a.note, a.by, a.origin, a.related))
    elif k == "get":
        print(backlog.get(project, a.id))
    elif k == "list":
        print("\n".join(backlog.list_lines(project, a.status, a.fields)))
    else:
        if k == "note":
            patch = {"note": a.note}
        elif k == "reactivate":
            patch = {"status": "reactivated", "target_flow": a.target_flow, "target_id": a.target_id}
        elif k == "close":
            patch = {"status": "closed", "reason": a.reason}
        else:
            patch = {"status": "superseded", "superseded_by": a.by_id}
        backlog.transition(project, a.id, patch)
    return 0


def cmd_doc(project: store.Project, a: argparse.Namespace) -> int:
    if a.doc_cmd == "new":
        print(doc.new(project, a.kind, a.id, a.slug))
        return 0
    if a.doc_cmd == "split":
        print(doc.split(project, a.path, a.section, a.slug))
        return 0
    project.require_writable()
    blocks, warns = doc.check(project, a.path)
    for label, found in (("拦截", blocks), ("警告", warns)):
        for x in found:
            print(f"{label} {x}", file=sys.stderr)
    return 1 if blocks else 0


def cmd_records(project: store.Project, a: argparse.Namespace) -> int:
    if a.cmd != "list" and "log" in (getattr(a, "kind", None), getattr(a, "id", None)):
        raise store.KeelError(ids.LOG_READONLY, 2)
    if a.cmd == "add":
        print("\n".join(records.add(project, records.parse_items(_read_stdin(), a.kind))))
    elif a.cmd == "set":
        records.update(project, a.id, records.parse_patch(_read_stdin()))
    elif a.cmd == "rm":
        if own := records.remove(project, a.id):
            print(f"连同它的文档一起删除：{own}")
    elif a.cmd == "get":
        print(records.get(project, a.id))
    else:
        filters = {f: v for f in LIST_FILTERS if (v := getattr(a, "by_" + f)) is not None}
        print("\n".join(records.list_lines(project, a.kind, filters, a.json, a.guard)))
    return 0


def self_test() -> int:
    """每个测试模块一个进程，同时跑：用例多在等 git 子进程。"""
    tests = os.path.join(HERE, "tests")
    names = sorted(f[:-3] for f in os.listdir(tests) if f.startswith("test_") and f.endswith(".py"))

    def run(name: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, "-m", "unittest", name], cwd=tests, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True)
    with ThreadPoolExecutor(5) as pool:
        results = list(pool.map(run, names))
    ran = 0
    for name, r in zip(names, results):
        m = re.search(r"^Ran (\d+) test", r.stdout, re.M)
        ran += int(m.group(1)) if m else 0
        if r.returncode:
            print(f"== {name}\n{r.stdout}", file=sys.stderr)
    failed = [n for n, r in zip(names, results) if r.returncode]
    print(f"Ran {ran} tests in {len(names)} modules: " + (f"FAILED {', '.join(failed)}" if failed else "OK"))
    return 1 if failed or not ran else 0


def main(argv: list[str] | None = None) -> int:
    if sys.stdin is None:  # 标准输入被关闭（<&-）：当作空的
        sys.stdin = open(os.devnull, encoding="utf-8")
    ap = argparse.ArgumentParser(prog="keel")
    ap.add_argument("--root", help="项目根（默认：当前目录所在 git 仓库根）")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("init", help="初始化项目配置 records/meta.json")
    p.add_argument("--main", metavar="分支", help="主分支名；缺省取 origin/HEAD，再取本地唯一存在的 main 或 master")
    p.add_argument("--code-main", action="append", default=[], metavar="仓名=分支",
                   help="代码在别的仓时登记它的主分支，可多次给；已初始化的项目只更新给出的仓")
    p.add_argument("--adoption", action="append", default=[], metavar="仓名=提交",
                   help="登记接管时各代码仓所在的提交，可多次给；登记过的不改")
    p.add_argument("--legacy", action="store_true",
                   help="旧项目先接入、后迁移：旧文档原样挪到 docs/legacy/devdocs/，初始化并暂存，由会话提交")
    rp = sub.add_parser("req", help="需求的开始、收尾与放弃").add_subparsers(dest="req_cmd", required=True)
    rp.add_parser("close", help="从标准输入读功能日志（JSON：summary、modules、risk；只修缺陷的不用给），"
                                "逐项检查后写日志、删除需求级文件并暂存，由会话提交")
    p = rp.add_parser("abandon", help="在主分支上放弃一个需求分支：写功能日志，把选中的项目级记录带回来并暂存；分支保留")
    p.add_argument("branch", metavar="分支")
    p.add_argument("--reason", required=True)
    p.add_argument("--keep", nargs="+", action="extend", default=[], metavar="编号", help="要带回的 BUG / ADR / BL")
    p = rp.add_parser(
        "start", help="在从主分支新开的分支上开始一个需求：写 state/meta.json，装垫片与 git 钩子")
    p.add_argument("--title", required=True)
    p.add_argument("--code", action="append", default=[], metavar="仓名=分支", help="代码在别的仓时登记它的分支，可多次给")
    sub.add_parser("render", help="重新生成 01、03 和验收、重构、进度报告的生成区，04 和各分页，以及 .keel/views/ 下的项目级汇总")
    sub.add_parser("next", help="按台账算现在处在哪个阶段、建议做什么；只读")
    p = sub.add_parser("use", help="记下这个项目用不用 keel；不带参数时打印当前记录")
    p.add_argument("choice", nargs="?", choices=prefs.CHOICES)
    sub.add_parser("trace", help="查追溯缺口，有缺口退出码 1")
    kinds = list(schema.FIELDS)
    sp = sub.add_parser("schema", help="打印一种记录的字段定义")
    sp.add_argument("kind", choices=kinds)
    p = sub.add_parser("add", help="从标准输入读 JSON（一条或一组）新建记录，输出编号；成组时每条带 kind，用 ref: \"@名字\" 互相引用")
    p.add_argument("kind", nargs="?", choices=kinds)
    for name, text in (("set", "从标准输入读要改的字段（JSON 对象）"), ("rm", "删除记录，被引用时拒绝"), ("get", "打印一条记录")):
        sub.add_parser(name, help=text).add_argument("id")
    p = sub.add_parser("list", help="列出一种记录；--<字段> <值> 按字段筛选", usage="keel list <类型> [--json] [--guard] [--<字段> <值>]",
                       allow_abbrev=False)
    p.add_argument("kind", choices=kinds)
    p.add_argument("--json", action="store_true")
    p.add_argument("--guard", action="store_true", help="只列护栏，仅用于 adr")
    for f in LIST_FILTERS:
        p.add_argument(*dict.fromkeys(("--" + f.replace("_", "-"), "--" + f)), dest="by_" + f, help=argparse.SUPPRESS)
    tp = sub.add_parser("task", help="任务增改查询与预检").add_subparsers(dest="task_cmd", required=True)
    tp.add_parser("add", help="同 keel add task：从标准输入读 JSON（一张或一组卡），输出编号")
    p = tp.add_parser("set", help="改流程字段；标题、refs、描述等正文字段用 keel set")
    p.add_argument("id")
    for f in schema.TASK_SET:
        p.add_argument("--" + f.replace("_", "-"), dest=f)
    p = tp.add_parser("commit")
    p.add_argument("id")
    p.add_argument("ref", help="<仓名>@<sha>，如 app@1a2b3c4（7–40 位小写十六进制，建议完整 sha）")
    p.add_argument("--note", required=True)
    p.add_argument("--kind", choices=list(schema.COMMIT_KINDS))
    p = tp.add_parser("precheck", help="交卡前自查测试是否先于代码、之后有没有改过；在代码所在的任意 worktree 里跑，不写文件")
    p.add_argument("--test", nargs="+", action="extend", required=True, metavar="提交")
    p.add_argument("--code", nargs="+", action="extend", required=True, metavar="提交")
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
    g.add_argument("--plan", nargs="*", action="extend", metavar="T 指定符",
                   help="目标（可多个，如 T-1~T-5,T-8 T-12；缺省=全部待开发/进行中）的依赖闭包，按拓扑序输出开工队列")
    g.add_argument("--cycles", action="store_true", help="全图依赖环（含已完成、已取消的卡）：每个有环分量列一条代表环及全部成员，有环返回 1")
    bp = sub.add_parser("backlog", help="backlog 入池、迁移与查询").add_subparsers(dest="backlog_cmd", required=True)
    p = bp.add_parser("park")
    p.add_argument("--slug", required=True, help="短名，用来组成编号")
    p.add_argument("--note", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--origin", help="外部建议的出处；自己暂缓的事不写")
    p.add_argument("--related", help="相关的 BUG / ADR / BL 编号，逗号分隔")
    for name, opts in (("note", ["--note"]), ("reactivate", ["--target-flow", "--target-id"]),
                       ("close", ["--reason"]), ("supersede", ["--by-id"])):
        p = bp.add_parser(name)
        p.add_argument("id")
        for o in opts:
            p.add_argument(o, required=True)
    bp.add_parser("get").add_argument("id")
    p = bp.add_parser("list")
    p.add_argument("--status")
    p.add_argument("--fields")
    dp = sub.add_parser("doc", help="论述型 md：建骨架、检查、拆分").add_subparsers(dest="doc_cmd", required=True)
    p = dp.add_parser("new", help="按骨架新建，输出路径")
    p.add_argument("kind", metavar="类型")
    p.add_argument("--id", help="附属于某条记录的文档（adr、backlog-detail）给该记录的编号")
    p.add_argument("--slug", metavar="短名", help="pattern 的文件短名")
    dp.add_parser("check", help="查章节标题、引用与空章节；有拦截项退出码 1").add_argument(
        "path", nargs="?", metavar="文件", help="缺省查全部")
    p = dp.add_parser("split", help="把一个章节搬进清单登记的分册，主文件留索引行")
    p.add_argument("path", metavar="文件")
    p.add_argument("--section", required=True, metavar="标题")
    p.add_argument("--slug", required=True, help="分册后缀，如 02-system-design-api.md 的 api")
    p = sub.add_parser("check", help="K1、K2、K4、K6–K8 门禁检查")
    p.add_argument("--staged", action="store_true")
    p.add_argument("--merge", action="store_true", help="供 pre-merge-commit：只查 K8 和项目级记录")
    p.add_argument("--paths", nargs="+", action="extend")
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
    p = sub.add_parser("migrate", help="把旧项目一次性迁到新台账：先在短分支上迁项目级内容，合入主分支后再开需求分支迁没做完的需求")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--draft", action="store_true", help=f"从旧文档抽取，写 {migrate.DRAFT} 和 {migrate.REPORT}")
    g.add_argument("--apply", action="store_true", help="整份校验补好的草稿，通过后一次写入；不提交")
    p.add_argument("--from", dest="source", metavar="提交", help="迁移前的提交，从它迁没做完的需求；只和 --draft 一起用")
    p = sub.add_parser("event", help="客户端中立的事件入口（adapter 调用）")
    p.add_argument("event", choices=["pre", "post", "session-start"])
    p.add_argument("--client", default="unknown")
    p.add_argument("--kind", choices=["edit", "shell"], default="edit")
    p.add_argument("--path", action="append", default=[])
    p.add_argument("--command", default="")
    p.add_argument("--skill-prefix", default="", help="提示里 skill 名的前缀，客户端支持命名空间时给")
    sub.add_parser("git-hook", help="安装 git 钩子（已有的串接）与合并配置").add_subparsers(dest="git_hook_cmd", required=True).add_parser("install")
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
        return events.main(args.root, args.event, args.kind, args.path, args.command, args.client, args.skill_prefix)
    try:
        project = store.Project.find(args.root or os.getcwd())
        if args.cmd == "git-hook":
            out = install.git_hook_install(project, install.PLUGIN_DIR)
            if out:
                print(out)
            return 0
        if args.cmd == "req":
            return cmd_req(project, args)
        if args.cmd == "task":
            return cmd_task(project, args)
        if args.cmd == "doc":
            return cmd_doc(project, args)
        if args.cmd == "use":
            if args.choice:
                prefs.write(project, args.choice)
            else:
                print(prefs.read(project) or "没有记录")
            return 0
        if args.cmd == "next":
            print("\n".join(stage.lines(project)))
            return 0
        if args.cmd == "trace":
            project.require_writable()  # 未初始化或未迁移时记录读不到，会误报无缺口
            found = trace.lines(project)
            print("\n".join(found) or "无缺口")
            return 1 if found else 0
        if args.cmd in ("add", "set", "rm", "get", "list"):
            return cmd_records(project, args)
        if args.cmd == "check" and args.msg:
            with open(args.msg, encoding="utf-8", errors="replace") as mf:
                if found := idscan.scan_message(mf.read(), idscan.configured_comment_char(project)):
                    print(idscan.format_warning(found), file=sys.stderr)
            return 0
        if args.cmd == "check":
            if args.merge:
                return gates.run_merge_check(project)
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
            if args.apply and args.source:
                raise store.KeelError("--from 只和 --draft 一起用；--apply 按草稿里记的提交写入", 2)
            print("\n".join(migrate.apply(project) if args.apply else migrate.draft(project, args.source)))
            return 0
        if args.cmd == "render":
            return cmd_render(project)
        return cmd_backlog(project, args) if args.cmd == "backlog" else cmd_init(project, args.main, args.code_main, args.adoption, args.legacy)
    except store.KeelError as e:
        print(str(e), file=sys.stderr)
        return e.code
    except Exception as e:  # 退出码 3 = 内部错误，不与 1（被门拦下）混淆
        print(f"keel 内部错误：{e}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
