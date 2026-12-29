"""需求的一生：开始（req start）、收尾（req close）与放弃（req abandon）。"""
from __future__ import annotations

import json
import os
import shlex
from collections.abc import Callable, Iterable
from datetime import date
from functools import partial
from pathlib import PurePosixPath
from typing import Any

from . import doc, donegate, gates, ids, install, layout, records, schema, store, tasks, trace
from .common import dump, write_session
from .install import PLUGIN_DIR
from .store import KeelError, Project


SHOWN = 10  # 文件多时只列前几个
LOG_EXAMPLE = """.keel/bin/keel req close <<'EOF'
{"summary": "新增注册与登录，会话改服务端", "modules": ["auth", "user"], "risk": "旧 cookie 会话要失效一次，没有风险就写 null"}
EOF"""


def _beyond_main(project: Project, main: str) -> int:
    """当前分支有几个主分支上没有的提交。"""
    refs = store.main_refs(project, main)
    out = store._git(project.root, "rev-list", "--count", "HEAD", "--not", *refs) if refs else None
    if out is None:
        raise KeelError(f"本地和 origin 都没有主分支 {main}，或当前分支还没有提交；先把项目基线提交到 {main}", 3)
    return int(out)


def _check_can_start(project: Project) -> str:
    """返回需求分支名；不能开始时抛出原因。"""
    main, branch, cur = project.config()["main_branch"], store.current_branch(project), project.requirement()
    if branch is None:
        raise KeelError("没有检出分支（游离 HEAD 或不是 git 仓库）；从主分支另开分支再执行", 1)
    if branch == main:
        raise KeelError(f"当前在主分支 {main} 上；从它另开分支再执行", 1)
    if cur and cur.get("branch") == branch:
        raise KeelError(f"这个分支上已经有进行中的需求：{cur.get('title')}；直接继续，不用再执行", 1)
    n = _beyond_main(project, main)
    if n:
        raise KeelError(f"当前分支有 {n} 个主分支上没有的提交；需求要从主分支 {main} 开始，从它另开分支再执行", 1)
    if cur:
        raise KeelError(f"{store.STATE_META} 已存在，属于分支 {cur.get('branch')}；回到那个分支继续，主分支上残留的需求级文件先删掉", 1)
    return branch


def check_code_names(project: Project, code: dict[str, str], option: str) -> None:
    """inline 的代码就在需求分支上，没有别的仓可登记。"""
    if not code:
        return
    decl = donegate.declaration(project)
    if decl is None:
        raise KeelError(f"{option} 要按 workspace 声明核对仓名，项目还没有声明，或只有工具不读的旧字段 devdocs.workspace_mode：先在 AGENTS.md 声明（用 /workspace-topology）", 2)
    names = [] if decl[0] == "inline" else list(decl[1])
    bad = [n for n in code if n not in names]
    if bad:
        raise KeelError(f"{option} 的仓名不在 AGENTS.md 的 workspace 声明里：{'、'.join(bad)}；可用：{'、'.join(names) or '无'}", 2)


def adoption(project: Project, items: list[str]) -> dict[str, str]:
    """`keel init --adoption` 的 <仓名>=<提交> -> 仓名：完整 sha。inline 只有本仓，仓名自取。"""
    option = "--adoption"
    out: dict[str, str] = {}
    decl = donegate.declaration(project)
    for item in items:
        repo, _, rev = item.partition("=")
        if not repo or not rev:
            raise KeelError(f"{option} {item!r} 格式不对，应为 <仓名>=<提交>", 2)
        if repo in out:
            raise KeelError(f"{option} 里 {repo} 重复，每个仓只登记一个提交", 2)
        if decl is None or decl[0] != "inline":
            check_code_names(project, {repo: rev}, option)
        found = donegate._repo_dir(project, repo, rev, decl)
        if isinstance(found, str):
            raise KeelError(f"{option} {item!r} 解析不到提交：{found}", 2)
        out[repo] = found[1]
    return out


def check_adoption(project: Project, new: dict[str, str]) -> None:
    """登记过的接管提交定了就不改。调用方须已持有 project.lock()。"""
    if not new:
        return
    have = (project.config().get("adoption") or {}) if project.is_managed() else {}
    decl = donegate.declaration(project)
    if decl is not None and decl[0] == "inline" and len({*have, *new}) > 1:
        raise KeelError(f"--adoption：inline 布局只有本仓，只登记一个；给出或已登记的有 {'、'.join(sorted({*have, *new}))}", 2)
    for repo, sha in new.items():
        if have.get(repo, sha) != sha:
            raise KeelError(f"{repo} 的接管提交已经登记为 {have[repo]}，定了就不改；确实登记错了，由人改 {store.RECORDS_META}，"
                            "再在交互终端运行 .keel/bin/keel state accept", 2)


def start(project: Project, title: str, code: dict[str, str]) -> None:
    errs: list[str] = []
    schema._check_text("title", title, schema.TITLE, errs)
    if errs:
        raise KeelError("\n".join(errs), 1)
    check_code_names(project, code, "--code")
    project.require_writable()
    with project.lock():
        store.cleanup_tmp(project)
        store.require_intact(project)
        store.prune_manifest(project)
        branch = _check_can_start(project)
        # 先装再写：钩子装不上时不留下半开始的需求，处理完可原样重跑
        install.install_shim(project, PLUGIN_DIR)
        hooks = install.git_hook_install(project, PLUGIN_DIR, branch)
        store.write_atomic(project, store.STATE_META, dump({
            "schema": "keel.requirement.v1", "title": title, "branch": branch, "code": code,
            "started_at": date.today().isoformat(), "counters": {}}))
    print(f"{hooks}\n需求已开始：{title}（分支 {branch}）\n"
          f"先提交 {store.STATE_META} 再开子 worktree，否则子 worktree 里看不到这个需求")


def _brief(paths: list[str]) -> str:
    return "、".join(paths[:SHOWN]) + (f" 等 {len(paths)} 个" if len(paths) > SHOWN else "")


def _git_z(project: Project, *args: str) -> list[str]:
    out = store._git(project.root, *args)
    if out is None:
        raise KeelError(f"git {args[0]} 执行失败，未做任何改动", 3)
    return [x for x in os.fsdecode(out).split("\0") if x]


def _tracked(project: Project) -> dict[str, str]:
    """docs/devdocs/ 下 git 已跟踪的文件 -> 文件模式。"""
    recs = (x.partition("\t") for x in _git_z(project, "ls-files", "-s", "-z", "--", gates.DEVDOCS_PREFIX))
    return {path: meta.split()[0] for meta, _, path in recs}


def _ignored(project: Project) -> list[str]:
    """被 .gitignore 忽略的需求级文件：git 里没有，删了取不回来。"""
    return gates.requirement_files(p.rstrip("/") for p in _git_z(  # 嵌套仓以 / 结尾
        project, "ls-files", "-o", "-i", "--exclude-standard", "-z", "--", gates.DEVDOCS_PREFIX))


def restore_hint(project: Project, since: str = "收尾") -> str:
    return (f"`git -C {shlex.quote(project.root)} restore --source=HEAD --staged --worktree -- docs/devdocs`"
            f"（会一并撤掉{since}后在 docs/devdocs 下没提交的改动）")


def _check_no_git_operation(project: Project) -> list[str]:
    ops = store.ops_in_progress(project)
    return [f"有没做完的合并类操作（{'、'.join(ops)}）：先完成或放弃它，否则这次的提交会混进去"] if ops else []


def _check_clean(project: Project, pick: Callable[[Iterable[str]], list[str]] = gates.requirement_files) -> list[str]:
    """pick：从路径里挑出要删要改的，默认是需求级文件。要删的内容都得能从 HEAD 取回。子模块指针推迟到合入后更新，没暂存的不算；暂存了会混进收尾提交，要拦。"""
    dirty = [x[3:] for x in _git_z(project, "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames",
                                   "--ignore-submodules=all")]
    dirty += _git_z(project, "diff", "--cached", "--name-only", "-z", "--no-renames", "--ignore-submodules=none")
    errs = [f"工作区不干净，先提交或撤掉：{_brief(sorted(set(dirty)))}"] if dirty else []
    tracked = _tracked(project)
    ours = pick(tracked)
    nested = [p for p in ours if tracked[p] == "160000"]
    if nested:
        errs.append(f"这些路径是嵌套的 git 仓，不能当文件删：{_brief(nested)}；先移出 docs/devdocs/ 并提交")
    hidden = pick(store.hidden_files(project, gates.DEVDOCS_PREFIX))
    if hidden:
        errs.append(f"这些文件让 git 不看改动，删了可能取不回来：{_brief(hidden)}；{store.UNHIDE}")
    ignored = [p for p in _ignored(project) if store.is_protected(p)]
    if ignored:  # 留着会混进下一个需求，删了又取不回来
        errs.append(f"台账文件被 .gitignore 忽略，没有提交：{_brief(ignored)}；先从忽略规则里去掉并提交")
    return errs


def _check_main_merged(project: Project) -> list[str]:
    main = project.config()["main_branch"]
    refs = store.main_refs(project, main)
    if not refs:
        return [f"本地和 origin 都没有主分支 {main}，判断不了它有没有合入"]
    behind = [r for r in refs if not donegate._is_ancestor(project.root, r, "HEAD")]
    return [f"主分支还没合入当前分支：先用 git merge 合入 {'、'.join(behind)}（不用 rebase）"] if behind else []


def _check_cards_finished(project: Project) -> list[str]:
    cards, bad = tasks.load_all(project)
    errs = [f"任务文件读不出：{'、'.join(bad)}"] if bad else []
    left = [f"{i}（{cards[i].get('status')}）" for i in sorted(cards, key=tasks._num_key)
            if cards[i].get("status") not in ("已完成", "已取消")]
    return errs + ([f"还有卡没了结，做完或取消：{'、'.join(left)}"] if left else [])


def _check_ledger_gaps(project: Project) -> list[str]:
    """每个 F 有 REQ、每条 REQ 有 AC、每条 AC 有直接引用它的卡（已取消的也算处置过），没有待确认的 Q。"""
    recs: dict[str, dict[str, dict[str, Any]]] = {"case": {}}  # 用例缺口不拦收尾
    errs: list[str] = []
    for kind in ("goal", "req", "ac", "question"):
        recs[kind], bad = records.load(project, kind)
        if bad:
            errs.append(f"记录读不出：{'、'.join(bad)}")
    recs["task"] = tasks.load_all(project)[0]
    found = trace.gaps_of(recs, cancelled=True)
    for gap, what in (("没有 REQ", "这些 F 下没有 REQ：{}；补上或删掉"), ("没有 AC", "这些 REQ 下没有 AC：{}；补上或删掉"),
                      ("没有任务卡", "没有卡直接引用这些 AC：{}；拆卡做完，或转 backlog 并取消卡，或删掉 AC")):
        if found[gap]:
            errs.append(what.format("、".join(found[gap])))
    if asked := [i for i, q in recs["question"].items() if q.get("status") == "待确认"]:
        errs.append(f"还有待确认的问题：{'、'.join(asked)}；问清后用 keel set 写上 answer 并改 status")
    return errs


def _pending_bugs(project: Project) -> dict[str, dict[str, Any]]:
    return {i: b for i, b in records.load(project, "bug")[0].items() if b.get("status") == "待修复"}


def _check_bugs_settled(project: Project) -> list[str]:
    """没取消的卡引用的 BUG 都要了结；没有卡引用的是项目级记录，可以原样留到主分支。"""
    bad = records.load(project, "bug")[1]
    errs = [f"记录读不出：{'、'.join(bad)}"] if bad else []
    cards = tasks.load_all(project)[0]
    left = [f"{b}（{'、'.join(by)}）" for b in _pending_bugs(project)
            if (by := [i for i, t in cards.items() if t.get("status") != "已取消" and b in t["refs"]])]
    return errs + ([f"这些 BUG 还有卡引用，却是待修复：{'、'.join(left)}；修好了用 `.keel/bin/keel set BUG-…` 写上 root_cause、regression "
                    "并把 status 改为 已修复；以后再修就取消引用它的卡；⛔ 不为了收尾标成 不修复"] if left else [])


def _check_milestones_verified(project: Project) -> list[str]:
    """验收事实随收尾删掉，没经人工验证的不能丢。"""
    found, bad = records.load(project, "milestone")
    errs = [f"记录读不出：{'、'.join(bad)}"] if bad else []
    left = [f"{i}（{m.get('acceptance')}）" for i, m in found.items() if m.get("acceptance") != "已验证"]
    return errs + ([f"还有没验证的里程碑：{'、'.join(left)}；请用户实际使用后，用 `.keel/bin/keel set M-N` 把 acceptance 改为 已验证；"
                    "不再需要的，先改掉目标的 milestone，再 `.keel/bin/keel rm M-N`"] if left else [])


def _check_code_landed(project: Project) -> list[str]:
    cards = tasks.load_all(project)[0]
    return donegate.unlanded(project, [cards[i] for i in sorted(cards, key=tasks._num_key) if cards[i].get("status") == "已完成"])


def _check_leftover(project: Project) -> list[str]:
    cards = tasks.load_all(project)[0]
    return donegate.leftover(project, [t for t in cards.values() if t.get("status") == "已取消"],
                             [t for t in cards.values() if t.get("status") != "已取消"])


def _check_delivered(project: Project) -> list[str]:
    """有目标却一张卡都没做成：没有东西可交付，写成「已交付」会误导以后查历史的人。"""
    if not records.load(project, "goal")[0] or any(t.get("status") == "已完成" for t in tasks.load_all(project)[0].values()):
        return []
    return ["没有一张已完成的卡，没有交付可收尾：回主分支用 `.keel/bin/keel req abandon <分支> --reason \"<原因>\"` 放弃，"
            "要留的暂缓项、缺陷用 --keep 带回；或重新拆卡接着做"]


def _check_not_abandoned(project: Project) -> list[str]:
    why = abandoned_on_main(project, str((project.requirement() or {}).get("branch")))
    return [why] if why else []


def _check_docs(project: Project) -> list[str]:
    """提交时只警告的空章节，收尾时也不放过。"""
    blocks, warns = doc.check(project, None)
    return blocks + warns


CLOSE_CHECKS: list[Callable[[Project], list[str]]] = [
    _check_not_abandoned, _check_no_git_operation, _check_clean, _check_main_merged, _check_cards_finished, _check_delivered,
    _check_ledger_gaps, _check_bugs_settled, _check_milestones_verified, _check_code_landed, _check_leftover, _check_docs]


def _log_entry(meta: dict[str, Any], result: str, content: dict[str, Any]) -> dict[str, Any]:
    return {**schema.blank("log"), **{f: schema.clean("log", f, v) for f, v in content.items()}, "title": meta.get("title"),
            "requirement": meta.get("branch"), "result": result, "closed_at": date.today().isoformat()}


def _log_rel(ledger_commit: str) -> str:
    return f"{records._dir_rel(ids.LOG)}/{records.log_name(ledger_commit)}.json"


def write_log(project: Project, entry: dict[str, Any], ledger_commit: str) -> str:
    """写一份功能日志，返回路径。调用方须在 write_session 里，并已校验过 entry。"""
    rel = _log_rel(ledger_commit)
    store.write_atomic(project, rel, dump({**entry, "ledger_commit": ledger_commit}))
    return rel


def _stage(project: Project, added: list[str], deleted: list[str]) -> None:
    """一条命令改完暂存区：要么都进，要么都不进。"""
    shas = store._git(project.root, "hash-object", "-w", "--stdin-paths", stdin=os.fsencode("".join(f + "\n" for f in added)))
    if shas is not None:
        none = "0" * len(_head(project))
        lines = [f"100644 {sha}\t{f}\0" for sha, f in zip(shas.decode().split(), added)] + [f"0 {none}\t{f}\0" for f in deleted]
        if store._git(project.root, "update-index", "-z", "--index-info", stdin=os.fsencode("".join(lines))) is not None:
            return
    raise KeelError("改暂存区失败，可能有别的 git 命令在运行，或残留了 index.lock", 3)


def _head(project: Project) -> str:
    return (store._git(project.root, "rev-parse", "--verify", "HEAD") or b"").decode().strip()


def _write_and_stage(project: Project, files: dict[str, Callable[[], object]], deleted: list[str]) -> None:
    """files：路径 -> 写它的函数，已存在的只暂存。任一步失败或被中断就撤回，和没执行过一样。
    调用方保证：files 和 deleted 的暂存内容原本与 HEAD 相同，撤回时照 HEAD 还原。"""
    if not files and not deleted:
        return
    before, new = project.manifest(), [f for f in files if not os.path.lexists(os.path.join(project.root, f))]
    try:
        for rel in new:
            files[rel]()
        _stage(project, list(files), deleted)
    except BaseException as e:
        left = store.withdraw(project, new, before)
        store._git(project.root, "--literal-pathspecs", "reset", "-q", "--", *files, *deleted)  # 可能在暂存之后才中断
        if not isinstance(e, (OSError, KeelError)):
            raise
        raise KeelError(("这些文件没能撤回：" + "、".join(left) if left else "未做任何改动") + f"。原因：{e}", 3) from None


def _delete(project: Project, files: list[str], since: str = "收尾") -> None:
    """删工作区的文件。调用前暂存区已经改好：它最容易失败（别的 git 命令占着锁），先改它，失败时工作区还没动。"""
    done: list[str] = []
    try:
        for rel in files:
            store.remove(project, rel)
            done.append(rel)
    except (OSError, KeelError) as e:
        raise KeelError(f"删除 {files[len(done)]} 失败：{e}\n已删 {len(done)} 个文件"
                        + (f"：{'、'.join(done)}" if done else "") + f"\n处理好原因后全部还原再重新执行：{restore_hint(project, since)}", 3) from None
    _remove_empty_dirs(project, files, gates.DEVDOCS_PREFIX)


def _remove_empty_dirs(project: Project, files: Iterable[str], under: str) -> None:
    """删掉 files 所在的、路径以 under 开头的空目录。"""
    dirs = {str(d) for f in files for d in PurePosixPath(f).parents if str(d).startswith(under)}
    for d in sorted(dirs, reverse=True):  # 先子后父
        try:
            os.rmdir(os.path.join(project.root, d))
        except OSError:
            pass  # 里面还有别的文件，留着


def _log_errors(project: Project, meta: dict[str, Any], log: dict[str, Any] | None) -> list[str]:
    if log is None:  # 没有目标的只修缺陷，BUG 记录本身就是日志
        return [f"要从标准输入给功能日志，照这个格式改成本次的内容：\n{LOG_EXAMPLE}"] if records.load(project, "goal")[0] else []
    rec = {**_log_entry(meta, "已交付", log), "ledger_commit": _head(project)}
    return [f"功能日志 {e}" for e in (records._tool_field_errors("log", log)
                                  or schema.validate("log", rec, lambda r: records.find(project, r)))]


def close(project: Project, log: dict[str, Any] | None) -> None:
    with write_session(project, requirement=True):
        meta = project.requirement() or {}
        errs = [e for check in CLOSE_CHECKS for e in check(project)] + _log_errors(project, meta, log)
        if errs:
            raise KeelError("还不能收尾，未做任何改动：\n" + "\n".join("- " + e for e in errs), 1)
        tracked, head = _tracked(project), _head(project)
        stay = [i for i, b in _pending_bugs(project).items() if b.get("requirement") == meta.get("branch")]
        # meta.json 最后删：中途断掉时还认得出是哪个需求
        files = sorted(gates.requirement_files(tracked), key=lambda f: f == store.STATE_META)
        entry = None if log is None else _log_entry(meta, "已交付", log)
        _write_and_stage(project, {} if entry is None else {_log_rel(head): lambda: write_log(project, entry, head)}, files)
        _delete(project, files)
    print(f"需求已收尾：{meta.get('title')}。" + (f"功能日志写在 {_log_rel(head)}，" if entry else "")
          + f"删除并暂存了 {len(files)} 个需求级文件；提交后合并进主分支。提交前反悔用 {restore_hint(project)}")
    if stay:
        print(f"这些 BUG 还是待修复，会随合并留到主分支，告诉用户：{'、'.join(stay)}")
    rows = layout.load_layout()
    unknown = sorted(p for p in tracked if layout.match(rows, p[len(gates.DEVDOCS_PREFIX):]) is None)
    if unknown:
        print("以下文件不在布局清单里，没有删，会随合并进主分支；不要的自己删掉：\n" + "\n".join("- " + p for p in unknown))
    if ignored := _ignored(project):
        print("以下需求级文件被 .gitignore 忽略，没有删（git 里取不回来）；不要的自己删掉，免得混进下一个需求：\n"
              + "\n".join("- " + p for p in ignored))


def _meta_at(project: Project, ref: str) -> dict[str, Any] | None:
    """ref 上的需求元数据；没有返回 None，读不出返回空字典。"""
    text = store.head_text(project, store.STATE_META, ref)
    return None if text is None else parse_meta(text)


def parse_meta(text: str) -> dict[str, Any]:
    """读不出返回空字典。"""
    try:
        meta = json.loads(text)
    except ValueError:
        return {}
    return meta if isinstance(meta, dict) else {}


def _abandoned_tip(project: Project, branch: str) -> tuple[str, dict[str, Any]]:
    """（分支的最新提交，那里的需求元数据）；不能放弃时抛出原因。"""
    main = store.main_branch(project)
    if not store.on_main_branch(project):
        where = store.branch_worktree(project, main)
        raise KeelError(f"只能在主分支 {main} 上执行" + (f"，它检出在 {where}" if where else ""), 1)
    if branch == main:
        raise KeelError(f"{main} 是主分支，要给被放弃的需求分支", 1)
    if errs := _check_no_git_operation(project):
        raise KeelError(errs[0], 1)
    out = store._git(project.root, "rev-parse", "--verify", "-q", f"refs/heads/{branch}^{{commit}}")
    if out is None:
        raise KeelError(f"本地没有分支 {branch}；只在远端的先取下来", 1)
    tip = out.decode().strip()
    meta = _meta_at(project, tip)
    if meta is None:
        where = store.branch_worktree(project, branch)
        if where and os.path.isfile(os.path.join(where, store.STATE_META)):
            raise KeelError(f"{branch} 的需求刚开始，{store.STATE_META} 还没提交：没有要保留的，就在 {where} 里删掉它；要留记录，先在那里提交再放弃", 1)
        raise KeelError(f"{branch} 上没有 {store.STATE_META}：它不是需求分支，或者已经收尾", 1)
    if not meta:
        raise KeelError(f"{branch} 上的 {store.STATE_META} 读不出，先在那个分支上修好", 3)
    if meta.get("branch") != branch:
        raise KeelError(f"{branch} 上的台账属于需求分支 {meta.get('branch')}；放弃那个分支，分支改过名就改回来", 1)
    # 合并之后分支可能又往前走，tip 就不是祖先了；台账没收尾会留在主分支上
    if any(donegate._is_ancestor(project.root, tip, r) or (_meta_at(project, r) or {}).get("branch") == branch
           for r in store.main_refs(project, main)):
        raise KeelError(f"{branch} 没有收尾就已经合进主分支，代码和台账都在主分支上，放弃不了；要撤掉就在主分支上还原那次合并", 1)
    return tip, meta


def _record_rel(rid: str) -> str:
    return f"{records._dir_rel(records._kind_of(rid))}/{rid}.json"


def _branch_records(project: Project, tip: str) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], list[str]]:
    """（tip 比主分支新增的带编号的项目级记录，改过的旧记录，其中读不出的路径）。
    和分叉点比：主分支后来删掉的不算新增；和主分支现在一样的不算改过。"""
    def tree(rev: str) -> dict[str, str]:
        return store.head_blobs(project, (gates.DEVDOCS_PREFIX,), rev)

    had: dict[str, set[str]] = {}
    for ref in store.main_refs(project, store.main_branch(project)):
        for base in (store._git(project.root, "merge-base", "--all", ref, tip) or b"").decode().split():
            for p, b in tree(base).items():
                had.setdefault(p, set()).add(b)
    blobs, now = tree(tip), tree("HEAD")
    mine = {p for p, b in blobs.items() if p in had and b not in had[p] and b != now.get(p)}
    files = store.contents(project, {p: b for p, b in blobs.items() if p.startswith(store.RECORDS_REL + "/")})
    new: dict[str, dict[str, Any]] = {}
    changed: dict[str, dict[str, Any]] = {}
    bad: list[str] = []
    for k in ids.KINDS:
        found, errs = records._load_index(project, k, files)
        new.update((r, found[r]) for r in sorted(found) if _record_rel(r) not in had)
        changed.update((r, found[r]) for r in sorted(found) if mine & {_record_rel(r), doc.own_path(found[r])})
        bad += [p for p in errs if p not in had or p in mine]
    return new, changed, bad


def _own_docs(project: Project, tip: str, recs: dict[str, dict[str, Any]]) -> dict[str, tuple[str, bytes]]:
    """编号 -> tip 上它自己的正文或详情（路径，内容）；没有的不列。"""
    paths = {rid: p for rid, rec in recs.items() if (p := doc.own_path(rec))}
    texts = store.contents(project, store.head_blobs(project, tuple(paths.values()), tip)) if paths else {}
    return {rid: (p, texts[p]) for rid, p in paths.items() if p in texts}


def _deps(project: Project, keep: list[str], new: dict[str, dict[str, Any]], docs: dict[str, tuple[str, bytes]]) -> tuple[list[str], list[str]]:
    """keep 引用、又没选中的：（主分支上没有的新记录，连同它们再引用的；主分支上已有的，不再往下查）。"""
    missing, there, todo = set[str](), set[str](), list(keep)
    for rid in todo:
        text = docs[rid][1].decode("utf-8", "replace") if rid in docs else ""
        refs = schema.refs_in(records._kind_of(rid).kind, new[rid]) | set(ids.find_refs(doc._prose(text)))
        for r in sorted(refs - {*keep, *missing, *there}):
            if records.find(project, r) is not None:
                there.add(r)
            elif r in new:
                missing.add(r)
                todo.append(r)
    return sorted(missing), sorted(there)


def _differs(project: Project, tip: str, rid: str) -> bool:
    """记录或它的正文、详情，工作区里的和 tip 上的不同。"""
    paths = tuple(p for p in (_record_rel(rid), doc.own_path(records.must_find(project, rid))) if p)
    work = {p: store._file_sha(full) for p in paths if os.path.lexists(full := os.path.join(project.root, p))}
    return store._comparable(project, store.head_blobs(project, paths, tip), work) != work


def _reopened(bug: dict[str, Any]) -> dict[str, Any]:
    """BUG 带回主分支的样子：修复提交随分支作废，已修复的改回待修复。updated_at 不动：重跑补带时要和已带回的比对。"""
    return {**bug, "fix_commits": [], "status": "待修复" if bug["status"] == "已修复" else bug["status"]}


def _on_main(project: Project, want: dict[str, bytes]) -> tuple[set[str], set[str]]:
    """want 的路径里（暂存区和工作区都已是这份内容、HEAD 没有或也相同的，三处都没有的）；两边都不在的是冲突：
    内容不同，或有没暂存的改动、删除，写进去会盖掉用户的安排。"""
    shas, paths = {p: store.blob_sha(data) for p, data in want.items()}, tuple(want)
    head, index = (store._comparable(project, b, shas) for b in (store.head_blobs(project, paths), store.index_blobs(project, paths)))
    work = {p: store._file_sha(full) for p in want if os.path.lexists(full := os.path.join(project.root, p))}
    return {p for p, sha in shas.items() if index.get(p) == work.get(p) == head.get(p, sha) == sha}, shas.keys() - {*head, *index, *work}


def _abandoned_log(project: Project, branch: str, tip: str) -> dict[str, Any] | None:
    """这个需求已有的放弃日志。分支之后又有提交的也算；重用分支名的新需求，提交不相干，不算。"""
    return _abandoned_in(project, records.load(project, "log")[0].values(), branch, tip)


def _abandoned_in(project: Project, logs: Iterable[dict[str, Any]], branch: str, tip: str) -> dict[str, Any] | None:
    return next((r for r in logs
                 if (r.get("requirement"), r.get("result")) == (branch, "已放弃") and store._git(
                     project.root, "merge-base", "--is-ancestor", str(r.get("ledger_commit")), tip) is not None), None)


ABANDONED = "这个需求已经放弃，主分支上有放弃记录，不再继续也不收尾；又要做，先在主分支上用 git revert 撤掉放弃的那次提交"


ABANDON_PENDING = "这个需求已经放弃，放弃记录写在 {} 里还没提交：先提交它；不想放弃，就在那里撤掉这些没提交的改动"


def abandoned_on_main(project: Project, branch: str) -> str | None:
    """放弃了就返回该怎么办。放弃记录写在主分支上，需求分支里看不到；主分支检出里写了还没提交的也认。"""
    tip, main = "refs/heads/" + branch, store.main_branch(project)
    local = "refs/heads/" + main
    refs = store.main_refs(project, main)
    for ref in refs:
        names = (store._git(project.root, "ls-tree", "--name-only", ref, records._dir_rel(ids.LOG) + "/") or b"").decode().split()
        if ref != local and local in refs:  # 本地有过这条记录就以本地为准：可能撤掉了还没推送
            names = [n for n in names if not store._git(project.root, "log", "-1", "--format=%h", local, "--", n)]
        logs = [parse_meta(d.decode("utf-8", "replace")) for d in store.contents(project, {n: f"{ref}:{n}" for n in names}).values()]
        if _abandoned_in(project, logs, branch, tip):
            return ABANDONED
    where = store.branch_worktree(project, main)
    return ABANDON_PENDING.format(where) if where and _abandoned_log(Project(where), branch, tip) else None


def _uncommitted_hint(project: Project, branch: str) -> list[str]:
    where = store.branch_worktree(project, branch)
    if where and store._git(where, "--no-optional-locks", "status", "--porcelain", "--", gates.DEVDOCS_PREFIX):
        return [f"{where} 里有没提交的台账改动，这次没有读到；其中有要带回的，在那里提交后重跑"]
    return []


def abandon(project: Project, branch: str, reason: str, keep: list[str]) -> list[str]:
    """在主分支上放弃 branch：写功能日志，把 keep 连同附属文件带回来并暂存。全部从 git 对象读，不碰那个分支。"""
    keep = list(dict.fromkeys(keep))
    with write_session(project, requirement=False):
        tip, meta = _abandoned_tip(project, branch)
        new, changed, bad = _branch_records(project, tip)
        if wrong := [r for r in keep if r not in new]:
            raise KeelError(f"{'、'.join(wrong)} 不是 {branch} 新增的项目级记录，或读不出，未做任何改动；可以带回的：{'、'.join(new) or '无'}", 1)
        docs = _own_docs(project, tip, new)
        kept = {r: _reopened(new[r]) if records._kind_of(r).kind == "bug" else new[r] for r in keep}

        entry, commit = _log_entry(meta, "已放弃", {"summary": reason}), tip
        if old := _abandoned_log(project, branch, tip):
            if old.get("summary") != reason:
                raise KeelError(f"{branch} 已经放弃过，未做任何改动；补带记录时 --reason 要和上次一样：{old.get('summary')}", 1)
            entry, commit = old, old["ledger_commit"]
        log_rel = _log_rel(commit)
        want = {log_rel: dump({**entry, "ledger_commit": commit})}
        for r, rec in kept.items():
            want[_record_rel(r)] = dump(rec)
            if r in docs:
                store.check_generated_links(project, docs[r][0])
                want[docs[r][0]] = docs[r][1]
        there, fresh = _on_main(project, want)
        clash = want.keys() - there - fresh
        missing, deps = _deps(project, keep, new, docs)
        errs = []
        if missing:
            errs.append(f"选中的记录还引用了这些没选中的新记录：{'、'.join(missing)}；一起加进 --keep，或去掉引用它们的")
        if clash:
            errs.append(f"主分支上已有同名的文件，内容不同，或有改动、删除没有暂存或提交：{'、'.join(sorted(clash))}。内容相同的先提交或还原；"
                        f"撞名的在 {branch} 上换个短名重新登记、提交后再带回；已经带回又改过的，从 --keep 里去掉")
        if not errs:
            def known(r: str) -> dict[str, Any] | None:
                return kept.get(r) or records.find(project, r)

            errs = [f"--reason 写进功能日志的 {e}" for e in schema.validate("log", {**entry, "ledger_commit": commit}, known)]
            errs += [f"{r} {e}" for r, rec in kept.items() for e in schema.validate(records._kind_of(r).kind, rec, known)]
            tracked = store.index_blobs(project, (gates.DEVDOCS_PREFIX,))
            for r, target in ((r, rec["target_id"]) for r, rec in kept.items() if _record_rel(r) in fresh and rec.get("target_id")):
                if lost := records._pattern_errors(project, target):
                    errs += [f"{r} {e}；{branch} 上有的，先取到主分支再带回" for e in lost]
                elif target.startswith("patterns/") and gates.DEVDOCS_PREFIX + target not in tracked:
                    errs.append(f"{r} 的去向 {gates.DEVDOCS_PREFIX}{target} 没有暂存，只提交记录会找不到它；先 git add 它，再原样重跑")
            index = {*tracked, *want}  # 和提交时的 K7 查法一样
            errs += [f"{rel}：{e}" for r in kept if r in docs for rel, data in [docs[r]]
                     for e in doc.check_text(project, rel, data.decode("utf-8", "replace"), index)[0]]
        if errs:
            raise KeelError("未做任何改动：\n" + "\n".join("- " + e for e in errs), 1)

        files: dict[str, Callable[[], object]] = {
            rel: partial(store.write_atomic, project, rel, want[rel], record=store.is_protected(rel)) for rel in want if rel in fresh}
        _write_and_stage(project, files, [])
        states = {r: "带回" if r in kept else "没带回" if records.find(project, r) is None else "已在主分支" for r in new}
        differ = [r for r in deps if _differs(project, tip, r)]

    out = [f"需求已放弃：{meta.get('title')}（分支 {branch}）。功能日志" + ("已经写过，没有重写：" if old else "写在 ") + log_rel]
    out += [f"{branch} 新增的项目级记录：" + ("" if new else "无")]
    out += [f"- {r} {states[r]}：{rec.get('title') or rec.get('note')}" for r, rec in new.items()]
    out += [f"- {p} 读不出，没带回" for p in bad]
    if "没带回" in states.values():
        out.append("还要带回哪些，用同一条命令加 --keep <编号> 重跑")
    if changed:
        out.append(f"{branch} 还改过这些旧的项目级记录，不会带回；要保留的改动在主分支上重做：")
        out += [f"- {r} {rec.get('title') or rec.get('note')}" for r, rec in changed.items()]
    out += [f"{r} 用的是主分支上的版本，和 {branch} 上不同" for r in differ]
    if undone := [r for r in kept if kept[r] != new[r]]:
        out.append("这些 BUG 已清空 fix_commits，标了已修复的改回待修复；根因和回归测试保留。原来的修复提交确实已进主分支的，按 bugfix「核对并了结」处理：")
        out += [f"- {r} {'、'.join(new[r]['fix_commits']) or '没有登记提交'}" for r in undone]
    out += _uncommitted_hint(project, branch)
    if fresh:
        out.append("写入的文件已暂存，提交后生效。不想要就先别提交，用 `git diff --cached` 看清再自己取消暂存、删掉；"
                   "要换个原因重来，得先删掉其中的功能日志：")
        out += [f"- {f}" for f in files]
    return [*out, f"分支 {branch} 还在，何时删由用户决定；删掉后提交 {commit[:12]} 迟早会被 git 回收，当时的台账就取不回来了"]
