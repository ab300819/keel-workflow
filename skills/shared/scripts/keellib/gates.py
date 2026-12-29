"""K1、K2、K4、K6–K8 判定、档位、命中记录与 check / gate / state accept 命令。"""
from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter, namedtuple
from collections.abc import Collection, Iterable
from typing import Any

from . import doc, idscan, layout, records, store, tasks
from .common import dump, write_session
from .store import KeelError, Project

SIZE_TARGET = layout.SIZE_TARGET
SIZE_WARN = int(SIZE_TARGET * 0.8)
SIZE_BLOCK = int(SIZE_TARGET * 1.2)
WARN_ONLY = ("archive/", "audit/migration-v3")  # 历史档案：体积只警告
DEVDOCS_PREFIX = "docs/devdocs/"
LEVEL_RANK = {"off": 0, "warn": 1, "block": 2}
DEFAULT_LEVELS = {"K1": "block", "K2": "block", "K4": "block", "K6": "block",
                  "K7": "block", "K8": "block"}
GATES_REL = store.RECORDS_REL + "/gates.json"
LOG_REL = ".keel/gate-log.jsonl"
REPORTED_REL = ".keel/reported.json"
REPORT_ONCE = ("K4", "K6")  # 多是与当前任务无关的旧文件，提交时还会拦
GENERATED_TOO_BIG = "整份由 keel 生成的文件超限，是单条需求或缺陷下的内容太多，拆需求"
FIX = {
    "K1": f"用 keel 命令改，或人工确认。{store.HUMAN_ONLY} {store.ACCEPT_CMD}",
    "K2": store.RENDER_HINT,
    "K4": "按 devdocs-layout「拆分形态」拆，主文件留索引；本文件只能改小。"
          + GENERATED_TOO_BIG,
    "K6": "路径先登记进 devdocs-layout 清单，或改放已登记路径；分册文件名要写进主文件并一起暂存",
    "K7": "章节的标记与标题由工具定，只写正文；`.keel/bin/keel doc check <文件>` 可单独检查",
    "K8": "直接提交时用 `git restore --staged <路径>` 撤出暂存区，改到需求分支上提交；合并时先 `git merge --abort`，"
          "在需求分支上收尾后再合并",
}
RECORDS_FIX = ("记录有不合法的内容或悬空引用。用 `.keel/bin/keel set` 或 `rm`（任务卡的流程字段用 `task set`）改好并重新暂存后 `git commit`；"
               "正在合并也可以先 `git merge --abort`，在来源分支上改好再合并。功能日志不能改，它引用的记录被删了就把那条记录恢复回来")
K8_SHOWN = 5  # 误合一个需求会带来上百个文件，只列前几个
MERGED_STATE = ("合并带来的状态文件改动，只有需求分支能写它。保留本分支的状态、其余照常合并："
                f"`git restore --source=HEAD --staged --worktree -- {store.STATE_REL}`，再 `git commit`")
STAGED_DIFF = "暂存内容与工作区不一致，重新 git add"
Finding = namedtuple("Finding", "gate path line detail level", defaults=("block",))


def check_k1k2(project: Project) -> list[Finding]:
    return [Finding("K1", v, None, "状态文件被非工具改动") if store.is_protected(v)
            else Finding("K2", v, None, "生成内容被手改") for v in store.integrity_violations(project)]


def check_staged(project: Project, scope: set[str]) -> list[Finding]:
    return [Finding("K1" if store.is_protected(v) else "K2", v, None, STAGED_DIFF)
            for v in store.staged_mismatches(project, scope)]


def measured_size(relpath: str, data: bytes) -> int:
    """K4 量的字节数：手写与生成同在一份的文件只量手写部分，生成区由分页管。"""
    name = store.REGIONS.get(relpath)
    region = store.region_text(data.decode("utf-8", "replace"), name) if name else None
    return len(data) - len((region or "").encode("utf-8"))


def check_k4(project: Project, relpath: str, data: bytes) -> list[Finding]:
    size = measured_size(relpath, data)
    generated = store.is_generated(relpath)
    if size <= (SIZE_TARGET if generated else SIZE_WARN):  # 分页就是装到目标为止，超过才说明拆不动了
        return []
    old = store._git(project.root, "show", f"HEAD:./{relpath}")
    grew = old is None or size > measured_size(relpath, old)
    blocking = (size > SIZE_BLOCK and grew and not generated
                and not relpath.startswith(tuple(DEVDOCS_PREFIX + p for p in WARN_ONLY)))
    what = "手写部分" if relpath in store.REGIONS else "文件"
    return [Finding("K4", relpath, None, f"{what} {size} 字节（目标 {SIZE_TARGET}，警告 {SIZE_WARN}，拦截 {SIZE_BLOCK}）",
                    "block" if blocking else "warn")]


def levels(project: Project) -> dict[str, str]:
    """各门的档位表；每次检查只算一次（完整性扫描一次），不按发现条数重复。"""
    out = dict(DEFAULT_LEVELS)
    try:  # 手改过的 gates.json 不可信（可伪造 off 来静音自己的违规），退回默认档
        if not os.path.exists(os.path.join(project.root, GATES_REL)) or GATES_REL in store.integrity_violations(project):
            return out
        with open(os.path.join(project.root, GATES_REL), encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return out
    for gate in out:
        try:
            lv = cfg[gate]["level"]
        except (KeyError, TypeError):
            continue
        if lv in ("block", "warn", "off"):
            out[gate] = str(lv)
    return out


def log_hit(project: Project, gate: str, lv: str, result: str, client: str, tool: str, path: str, detail: str) -> None:
    """尽力记录：日志写不了只告警，⛔ 不得抛出——否则调用方的拦截会随 hook 出错一起放行。"""
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "gate": gate, "level": lv, "result": result,
           "client": client, "tool": tool, "path": path, "detail": detail}
    try:
        project.check_links()
        os.makedirs(project.keel_dir, exist_ok=True)
        # O_NOFOLLOW：日志若是符号链接则拒绝，避免追加到项目外
        fd = os.open(os.path.join(project.root, LOG_REL), os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except (OSError, KeelError) as e:
        print(f"keel：门禁命中未能写入 {LOG_REL}（{e}），拦截照常生效", file=sys.stderr)


def apply_levels(project: Project, findings: list[Finding], client: str, tool: str) -> tuple[list[Finding], list[Finding]]:
    blocks: list[Finding] = []
    warns: list[Finding] = []
    lvs = levels(project) if findings else DEFAULT_LEVELS
    for f in findings:
        lv = min(lvs[f.gate], f.level, key=LEVEL_RANK.__getitem__)
        log_hit(project, f.gate, lv, "skip" if lv == "off" else lv, client, tool, f.path, f.detail)
        if lv == "block":
            blocks.append(f)
        elif lv == "warn":
            warns.append(f)
    return blocks, warns


def unreported(project: Project, findings: list[Finding], paths: list[str]) -> list[Finding]:
    """仅供 Post：REPORT_ONCE 的门报过就不再报，除非这次编辑的就是该文件；消失后再出现、档位变了算新的。
    记录读不出或写不了时照常全报。"""
    path = os.path.join(project.root, REPORTED_REL)
    now = {(f.gate, f.path, f.level) for f in findings if f.gate in REPORT_ONCE}
    try:
        with open(path, encoding="utf-8") as fh:
            old = {tuple(x) for x in json.load(fh)}
    except (OSError, ValueError, TypeError):
        old = set()
    if now != old:
        try:
            project.check_links()
            os.makedirs(project.keel_dir, exist_ok=True)
            store._replace_file(path, json.dumps(sorted(now), ensure_ascii=False).encode("utf-8"))
        except (OSError, KeelError):
            return findings
    return [f for f in findings if (f.gate, f.path, f.level) not in now & old or f.path in paths]


def format_findings(findings: list[Finding]) -> str:
    return "\n".join(f"{f.gate} `{f.path}`{'' if f.line is None else f':{f.line}'}：{f.detail}"
                     + ("" if f.detail == STAGED_DIFF else f"；{FIX[f.gate]}")
                     for f in findings)


def _changed(project: Project) -> list[str]:
    """docs/devdocs 下与 HEAD 不同或未跟踪的文件（不限扩展名）；无 HEAD 时是全部文件。传目录 pathspec，避免文件多时超出参数长度上限。"""
    top = DEVDOCS_PREFIX.rstrip("/")
    if store._git(project.root, "rev-parse", "--verify", "HEAD") is None:
        base = os.path.join(project.root, top)
        return sorted(os.path.relpath(os.path.join(d, n), project.root) for d, _, ns in os.walk(base) for n in ns)
    out = store._git(project.root, "diff", "--name-only", "-z", "HEAD", "--", top) or b""
    new = store._git(project.root, "ls-files", "-z", "--others", "--exclude-standard", "--", top) or b""
    return sorted(n for n in (out + new).decode("utf-8", "replace").split("\0") if n)


def check_k6(project: Project, new_paths: list[str], staged: bool) -> list[Finding]:
    rows = layout.load_layout() if new_paths else []
    out = []
    for rel in new_paths:
        rel_dd = rel[len(DEVDOCS_PREFIX):]
        row = layout.match(rows, rel_dd)
        if row is None:
            if os.path.basename(rel).startswith("."):
                continue  # 未登记的点文件多是系统自动生成（.DS_Store 等），不拦；已登记的点文件照常走规则
            out.append(Finding("K6", rel, None, "未登记路径"))
        elif staged and row.parent:  # 读 index：工作区里补了索引但没暂存不算
            text = store.head_text(project, DEVDOCS_PREFIX + row.parent, ref="")
            if text is None or not layout.indexed(text, rel_dd):
                out.append(Finding("K6", rel, None, f"分册未进主文件索引（暂存的 {row.parent} 须含该文件名）"))
    return out


def requirement_files(paths: Iterable[str]) -> list[str]:
    """paths 里「寿命 = 需求」的文件。"""
    rows = layout.load_layout()
    return sorted(p for p in paths if p.startswith(DEVDOCS_PREFIX)
                  and layout.lifetime_of(rows, p[len(DEVDOCS_PREFIX):]) == "需求")


def check_k8(project: Project, paths: Iterable[str]) -> list[Finding]:
    """paths：暂存区里与 HEAD 不同的路径。已不在暂存区的是删除，不拦。"""
    if not store.on_main_branch(project):
        return []
    index = store.index_blobs(project, (DEVDOCS_PREFIX,))
    hit = requirement_files(p for p in paths if p in index)
    out = [Finding("K8", p, None, "需求级文件不进主分支") for p in hit[:K8_SHOWN]]
    if len(hit) > K8_SHOWN:
        out.append(Finding("K8", DEVDOCS_PREFIX, None, f"另有 {len(hit) - K8_SHOWN} 个需求级文件"))
    return out


def _content(project: Project, rel: str, staged: bool) -> bytes | None:
    """staged 时读 index：部分暂存时工作区不代表将提交的内容。"""
    if staged:
        return store._git(project.root, "show", f":./{rel}")
    try:
        with open(os.path.join(project.root, rel), "rb") as f:
            return f.read()
    except OSError:
        return None


def check_k7(project: Project, files: Collection[str], staged: bool) -> list[Finding]:
    if not project.guarded():
        return []
    index = store.index_blobs(project, store.PROTECTED) if staged else None
    out = []
    for rel in files:
        data = _content(project, rel, staged) if doc.lifetime(rel) else None
        if data is not None:
            blocks, warns = doc.check_text(project, rel, data.decode("utf-8", "replace"), index)
            out += [Finding("K7", rel, None, p) for p in blocks] + [Finding("K7", rel, None, p, "warn") for p in warns]
    if index is not None:
        out += _refs_to_deleted(project, set(files), index)
    return out


def _refs_to_deleted(project: Project, files: set[str], index: dict[str, str]) -> list[Finding]:
    """暂存区删掉的记录，还被没改动的文档引用着；改动过的（在 files 里）上面已经逐个查过。"""
    gone = {name[:-5] for f in files - set(index) if store.is_protected(f) and (name := os.path.basename(f)).endswith(".json")}
    if not gone:
        return []
    docs = {p: b for p, b in store.index_blobs(project, (DEVDOCS_PREFIX,)).items() if p not in files and doc.lifetime(p)}
    return [Finding("K7", rel, n, f"{rid} 的记录在这次提交里删掉了，这里还引用着；改掉后和本文件一起 git add")
            for rel, data in store.contents(project, docs).items()
            for n, rid in doc.ref_lines(data.decode("utf-8", "replace"), gone)]


def _is_new(project: Project, rel: str) -> bool:
    return os.path.exists(os.path.join(project.root, rel)) \
        and store._git(project.root, "cat-file", "-e", f"HEAD:./{rel}") is None


def _staged_added(project: Project) -> set[str]:
    """index 里有、HEAD 里没有的路径（与工作区无关）。"""
    out = store._git(project.root, "diff", "--cached", "--name-only", "--diff-filter=A", "--no-renames", "-z") or b""
    return {p for p in out.decode("utf-8", "replace").split("\0") if p}


def _staged_paths(project: Project) -> set[str]:
    # --no-renames：否则改名只列新路径，受保护文件的旧路径会漏查
    out = store._git(project.root, "diff", "--cached", "--name-only", "--no-renames", "-z") or b""
    return {p for p in out.decode("utf-8", "replace").split("\0") if p}


def _main_and_records(project: Project, scope: set[str], tops: tuple[str, ...]) -> tuple[list[Finding], list[str]]:
    """提交与合并都查的两项：K8；scope 涉及 tops 里的目录时，重查该目录的全部记录。"""
    touched = [t for t in tops if any(p.startswith(t + "/") for p in scope)] if project.guarded() else []
    return check_k8(project, scope), [e for t in touched for e in records.validate_dir(project, t, "index")]


def _report(project: Project, findings: list[Finding], errs: list[str], client: str, tool: str) -> int:
    blocks, warns = apply_levels(project, findings, client, tool)
    if blocks or warns:
        print(format_findings(blocks + warns), file=sys.stderr)
    if errs:
        print("\n".join([*errs, RECORDS_FIX]), file=sys.stderr)
    return 1 if blocks or errs else 0


def run_merge_check(project: Project) -> int:
    """供 pre-merge-commit。K1 只查合进需求分支的 state/，其余 K1/K2 ⛔ 不查：此时 git 还没写 MERGE_HEAD，认不出对方带来的合法记录。
    K7 要查：一边删记录、一边在文档里引用它，两边各自合法。"""
    scope = _staged_paths(project)
    findings, errs = _main_and_records(project, scope, (store.RECORDS_REL,))
    if project.guarded():
        # git merge 给每个被合并的提交设一个 GITHEAD_<sha>，钩子继承得到
        heads = [k[len("GITHEAD_"):] for k in os.environ if k.startswith("GITHEAD_")]
        with project.lock(timeout=1.0, shared=True):
            findings += [Finding("K1", v, None, MERGED_STATE) for v in store.merged_state_violations(project, heads)]
    return _report(project, findings + check_k7(project, sorted(scope), True), errs, "cli", "check --merge")


def run_check(project: Project, staged: bool, paths: list[str] | None, client: str = "cli", tool: str = "check") -> int:
    scope: set[str] | None = None
    errs: list[str] = []
    if staged:
        scope = _staged_paths(project)
    elif paths:
        scope = {os.path.relpath(os.path.join(project.root, p), project.root) for p in paths}
    findings, _ = collect(project, scope, staged=staged)
    # 不放进 collect：写到一半时每次编辑后都会报空章节
    findings += check_k7(project, sorted(scope) if scope is not None else _changed(project), staged)
    if staged and scope is not None:
        k8, errs = _main_and_records(project, scope, store.PROTECTED)
        findings += k8
    rc = _report(project, findings, errs, client, tool)
    if staged and (ids := idscan.scan_added_lines(project)):
        print(idscan.format_warning(ids), file=sys.stderr)
    return rc


SKIP_K12 = "另一个 keel 进程正在写状态，本次跳过 K1/K2（K4 照常检查）"


def collect(project: Project, scope: set[str] | None, skip_busy: bool = False,
            staged: bool = False) -> tuple[list[Finding], str]:
    """scope 为 None 时查全部与 HEAD 不同的文件和全部 K1/K2。返回（发现，附注）：
    K1/K2 在共享锁内读，避免看到别的会话写到一半的状态。1 秒内拿不到锁：skip_busy（仅 Post）跳过 K1/K2
    并在附注说明；check / pre-commit 抛 LockBusy（退出码 3），⛔ 不放行，否则占住锁就能绕过 K1/K2。"""
    files = sorted(scope) if scope is not None else _changed(project)
    findings: list[Finding] = []
    added = _staged_added(project) if staged else set()
    findings += check_k6(project, [f for f in files if f.startswith(DEVDOCS_PREFIX)
                                   and (f in added if staged else _is_new(project, f))], staged)
    for rel in files:
        if rel.startswith(DEVDOCS_PREFIX) and rel.endswith(".md"):
            data = _content(project, rel, staged)
            if data is not None:
                findings += check_k4(project, rel, data)
    if not project.guarded():
        return findings, ""
    try:
        with project.lock(timeout=1.0, shared=True):
            if staged and scope is not None:
                findings += check_staged(project, scope)
            findings += [f for f in check_k1k2(project) if scope is None or f.path.split("#")[0] in scope]
    except store.LockBusy:
        if not skip_busy:
            raise
        return findings, SKIP_K12
    return findings, ""


def gate_set(project: Project, gate: str, lv: str, reason: str) -> None:
    if gate not in DEFAULT_LEVELS:
        raise KeelError(f"{gate} 不可调：只能是 K1、K2、K4、K6–K8（K5 不可调）", 2)
    if lv not in ("block", "warn", "off"):
        raise KeelError(f"档位 {lv!r} 不对：只能是 block|warn|off", 2)
    project.require_writable()
    old = levels(project)[gate]
    rank = {"off": 0, "warn": 1, "block": 2}
    if rank[lv] < rank[old]:  # 放宽门禁须人确认，抬高或同档不用
        cmd = f'`.keel/bin/keel gate set {gate} {lv} --reason "{reason}"`'
        if read_tty(f"将把 {gate} 由 {old} 放宽为 {lv}，原因：{reason}\n确认请输入 accept：", cmd) != "accept":
            raise KeelError("未输入 accept，档位未改动", 1)
    with write_session(project, requirement=False):
        try:
            with open(os.path.join(project.root, GATES_REL), encoding="utf-8") as f:
                cur: dict[str, Any] = json.load(f)
        except FileNotFoundError:
            cur = {}
        cur[gate] = {"level": lv, "reason": reason, "set_at": time.strftime("%Y-%m-%d")}
        store.write_atomic(project, GATES_REL, dump(cur))
        log_hit(project, gate, lv, "gate-set", "cli", "gate set", GATES_REL, reason)


def report(project: Project, since: str | None) -> str:
    hits: dict[str, list[tuple[str, str]]] = {}
    recs: list[Any] = []
    try:
        fd = os.open(os.path.join(project.root, LOG_REL), os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, encoding="utf-8", errors="replace") as f:
            for x in f:
                try:
                    recs.append(json.loads(x))
                except ValueError:
                    pass  # 坏行跳过
    except FileNotFoundError:
        pass
    except OSError as e:
        raise KeelError(f"打不开 {LOG_REL}：{e}", 3) from None
    for r in recs:
        try:
            if r["result"] in ("gate-set", "accept") or (since and r["ts"][:10] < since):
                continue
            hits.setdefault(r["gate"], []).append((r["path"], r["detail"]))
        except (KeyError, TypeError):
            continue
    # 未修好的同一条违规会记多行（K1/K2 每次 Post 都记）：标题数按 (path, detail) 去重，原始次数附后
    lines = [f"{g} {len(set(hs))}（共命中 {len(hs)} 次）  {' '.join(sorted({p for p, _ in hs}))}"
             for g, hs in sorted(hits.items())]
    cnt = Counter(t["derived_from"] for t in tasks.load_all(project)[0].values() if t.get("derived_from"))
    return "\n".join(lines + ["每卡派生数"] + [f"{k} {n}" for k, n in cnt.most_common(10)])


def read_tty(prompt: str, cmd: str = store.ACCEPT_CMD) -> str:
    try:
        fd = os.open("/dev/tty", os.O_RDWR)
    except OSError:
        raise KeelError(f"打不开 /dev/tty。{store.HUMAN_ONLY} {cmd}", 3) from None
    os.write(fd, prompt.encode())  # tty 不可 seek，不能用 "r+" 的 fdopen
    with open(fd, encoding="utf-8", errors="replace") as t:
        return t.readline().strip()


def _violations(project: Project) -> list[str]:
    try:
        return store.integrity_violations(project)
    except KeelError as e:  # manifest 损坏时仍允许人工重建
        return [str(e)]


def accept(project: Project) -> None:
    if not project.guarded():  # records/meta.json 被删时 require_writable 会要求 init，而 init 又要求先 accept
        project.require_writable()
    bad, snap = _violations(project), store._current_blobs(project)
    items = "\n".join("  " + b for b in bad) or "  （当前无违规项，将重建 manifest）"
    if read_tty(f"将把以下状态接受为当前基线：\n{items}\n确认请输入 accept：") != "accept":  # 提示期间不持锁
        raise KeelError("未输入 accept，状态未改动", 1)
    with project.lock():  # 持锁后重算，确认期间状态变了就作废
        if (_violations(project), store._current_blobs(project)) != (bad, snap):
            raise KeelError("确认期间状态又变了，请重新执行", 1)
        # 读不出的文件不登记：接受后仍判违规，须先把文件修好
        cur, snap = snap, {k: v for k, v in snap.items() if v != store.UNREADABLE}
        try:
            gone = bad + [k for k, v in project.manifest().items() if v == store.DELETED]
        except KeelError:
            gone = []
        snap.update({k: store.DELETED for k in gone if k not in cur})  # 人确认过的删除，与工具删了还没提交的
        project.save_manifest(snap)
        log_hit(project, "state", "-", "accept", "cli", "state accept", store.STATE_REL, ";".join(bad))
