"""项目根、锁、原子写、manifest 与完整性校验（K1/K2 的判据）。"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from contextlib import contextmanager, suppress
from collections.abc import Iterable, Iterator
from typing import Any


STATE_REL = "docs/devdocs/state"        # 需求级记录，收尾时删除
RECORDS_REL = "docs/devdocs/records"    # 项目级记录，长期保留
PROTECTED = (STATE_REL, RECORDS_REL)
STATE_META = STATE_REL + "/meta.json"
RECORDS_META = RECORDS_REL + "/meta.json"
REQS_MD = "docs/devdocs/01-requirements.md"
CASES_MD = "docs/devdocs/03-test-cases.md"
TASKS_MD = "docs/devdocs/04-dev-tasks.md"
REPORTS = tuple(f"docs/devdocs/{n}.md" for n in (
    "verify-report", "readiness-report", "05-test-report",
    "05-refactor-audit", "05-refactor-plan", "05-refactor-rewrite", "05-refactor-report", "00-progress-report"))
REGIONS = {REQS_MD: "entries", CASES_MD: "cases", **dict.fromkeys(REPORTS, "metrics")}  # 手写与生成同在一份的文件 -> 生成区的名字
# 整份由工具生成的文件：04 和三种分页
_GENERATED_FILE = re.compile(r"docs/devdocs/(?:04-dev-tasks|(?:01-requirements|03-test-cases|04-dev-tasks)-F-[0-9]+(?:-[0-9]+)?)\.md")
GENERATED = re.compile(r"<!-- keel:generated begin (\S+)[^\n]*?-->.*?<!-- keel:generated end \1 -->", re.DOTALL)
GENERATED_MARK = re.compile(r"<!-- keel:generated (begin|end) (\S+)[^\n]*?-->")
HUMAN_ONLY = "这一步只能由人在交互终端执行：另开一个终端，在项目根目录运行"
ACCEPT_CMD = "`.keel/bin/keel state accept`"
ACCEPT_HINT = f"用 keel 命令改回，或人工确认。{HUMAN_ONLY} {ACCEPT_CMD}"
OVERWRITTEN_REL = ".keel/overwritten"
RENDER_HINT = ("生成内容只由 keel 写，跑 `.keel/bin/keel render` 从记录重新生成；手写在里面的内容会被覆盖，"
               f"原文件先存一份到 `{OVERWRITTEN_REL}/`，要保留的写进记录或手写章节")
OP_HEADS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REBASE_HEAD")  # 进行中的合并类操作：对方提交里的内容也合法
UNHIDE = "先用 `git update-index --no-assume-unchanged <文件>` 和 `--no-skip-worktree` 取消标记"
LEGACY_REL = "docs/legacy/devdocs"  # 先接入、后迁移时旧文档挪到这里
DELETED = "deleted"  # manifest 里的值：这个文件是工具删的
TWO_WAYS = ("两条路，由用户选：完整迁移，从 `keel migrate --draft` 开始；先接入、旧内容以后再搬，在短分支上执行 `keel init --legacy`")
MIGRATE_HINT = ("docs/devdocs/ 下已有 {}，却没有 records/meta.json。用旧版 keel 做过的项目：向用户说明" + TWO_WAYS + "。新项目、只是先写了这些文件：先把它们移出 docs/devdocs/，执行 keel init 和 keel req start，"
                "再用 keel doc new 建文件，把正文搬进去")
UNREADABLE = "unreadable"  # 读不出的受保护文件（悬空符号链接、无权限）：一律判违规


class KeelError(Exception):
    def __init__(self, msg: str, code: int = 1) -> None:
        super().__init__(msg)
        self.code = code


class LockBusy(KeelError):
    pass


def blob_sha(data: bytes) -> str:
    """先把 CRLF 规整成 LF：git 按 eol 设置转换后，同一份内容在工作区和 blob 里的换行可以不同。"""
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def is_protected(relpath: str) -> bool:
    return relpath.startswith(tuple(d + "/" for d in PROTECTED))


def is_generated(relpath: str) -> bool:
    return bool(_GENERATED_FILE.fullmatch(relpath))


def region_key(relpath: str) -> str:
    return f"{relpath}#{REGIONS[relpath]}"


def _git(root: str, *args: str, stdin: bytes | None = None) -> bytes | None:
    try:
        p = subprocess.run(["git", "-C", root, *args], input=stdin, capture_output=True)
    except OSError:
        return None
    return p.stdout if p.returncode == 0 else None


class Project:
    def __init__(self, root: str) -> None:
        self.root = root
        self.devdocs = os.path.join(root, "docs", "devdocs")
        self.state_dir = os.path.join(root, STATE_REL)
        self.records_dir = os.path.join(root, RECORDS_REL)
        self.keel_dir = os.path.join(root, ".keel")
        self.manifest_path = os.path.join(self.keel_dir, "manifest.json")

    @staticmethod
    def find(start: str) -> Project:
        out = _git(start, "rev-parse", "--show-toplevel")
        return Project(os.path.realpath(out.decode().strip() if out else start))

    def is_managed(self) -> bool:
        return os.path.isfile(os.path.join(self.root, RECORDS_META))

    def guarded(self) -> bool:
        """K1/K2 是否生效。⛔ 不只看工作区的 records/meta.json：HEAD 或暂存区里有就算，删掉它不能让检查关闭。"""
        return self.is_managed() or any(
            _git(self.root, "cat-file", "-e", f"{ref}:./{RECORDS_META}") is not None for ref in ("HEAD", ""))

    def _load(self, relpath: str) -> dict[str, Any] | None:
        try:
            with open(os.path.join(self.root, relpath), encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as e:
            raise KeelError(f"{relpath} 读不出：{e}", 3) from None
        if not isinstance(data, dict):
            raise KeelError(f"{relpath} 应为 JSON 对象", 3)
        return data

    def requirement(self) -> dict[str, Any] | None:
        """进行中需求的元数据；没有进行中的需求为 None。"""
        return self._load(STATE_META)

    def config(self) -> dict[str, Any]:
        cfg = self._load(RECORDS_META)
        if cfg is None:
            raise KeelError("项目未初始化，先执行 keel init", 3)
        return cfg

    def old_files(self) -> list[str]:
        """未受管的项目里已有的旧台账和需求级文件；有就不能直接初始化。"""
        if self.guarded():
            return []
        from . import migrate  # 延迟导入：旧格式只有它认识，它又依赖本模块
        return migrate.old_files(os.path.relpath(os.path.join(d, f), self.root) for d, _dirs, files in os.walk(self.devdocs) for f in files)

    def require_not_old(self) -> None:
        if old := self.old_files():
            raise KeelError(MIGRATE_HINT.format("、".join(old[:3]) + (f" 等 {len(old)} 个文件" if len(old) > 3 else "")), 3)

    def require_writable(self) -> None:
        if self.is_managed():
            return
        self.require_not_old()
        raise KeelError("项目未初始化，先执行 keel init", 3)

    def check_links(self) -> None:
        for p in (self.keel_dir, self.state_dir, self.records_dir):
            if os.path.islink(p):
                raise KeelError(f"{os.path.relpath(p, self.root)} 是符号链接，拒绝操作", 3)

    @contextmanager
    def lock(self, timeout: float = 5.0, shared: bool = False) -> Iterator[None]:
        """写方用排他锁；只读检查（Post、pre-commit）用共享锁，避免看到写到一半的状态。"""
        self.check_links()
        os.makedirs(self.keel_dir, exist_ok=True)
        try:  # O_NOFOLLOW 且不截断：lock 若是指向别处的符号链接则拒绝
            fd = os.open(os.path.join(self.keel_dir, "lock"), os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o644)
        except OSError as e:
            raise KeelError(f"打不开 .keel/lock：{e}", 3) from None
        with os.fdopen(fd, "w") as fh:
            deadline = time.monotonic() + timeout
            while True:
                try:
                    fcntl.flock(fh, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise LockBusy("拿不到 .keel/lock（另一个 keel 进程在写），稍后重试", 3) from None
                    time.sleep(0.05)
            yield  # 退出 with 关闭文件即释放 flock

    def manifest(self) -> dict[str, str]:
        try:
            with open(self.manifest_path, encoding="utf-8") as f:
                data: dict[str, str] = json.load(f)
            return data
        except FileNotFoundError:
            return {}
        except ValueError:
            raise KeelError(f".keel/manifest.json 损坏，人工确认状态文件后重建。{HUMAN_ONLY} {ACCEPT_CMD}", 3) from None

    def save_manifest(self, m: dict[str, str]) -> None:
        os.makedirs(self.keel_dir, exist_ok=True)
        _replace_file(self.manifest_path, (json.dumps(m, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def _replace_file(path: str, data: bytes) -> None:
    """mkstemp 新建同目录临时文件（不跟随符号链接）再 os.replace；临时名与 cleanup_tmp 的匹配一致。"""
    d, name = os.path.split(path)
    fd, tmp = tempfile.mkstemp(dir=d, prefix="." + name + ".", suffix=".keel-tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        with suppress(OSError):  # 清不掉也要报原来的错
            os.remove(tmp)  # cleanup_tmp 只清 state/ 和 records/
        raise


def current_branch(project: Project) -> str | None:
    """检出的分支名；游离 HEAD 或不是 git 仓库为 None。"""
    out = _git(project.root, "symbolic-ref", "-q", "HEAD")  # 不用 --short：有同名 tag 时它返回 heads/<名>
    return out.decode().strip().removeprefix("refs/heads/") if out else None


def main_branch(project: Project) -> str:
    """项目配置里的主分支名。先看 HEAD：这次提交或合并删改了配置，不能让主分支保护失效。"""
    for ref in ("HEAD", ""):
        try:
            cfg = json.loads(head_text(project, RECORDS_META, ref) or "null")
        except ValueError:
            continue
        if isinstance(cfg, dict) and isinstance(cfg.get("main_branch"), str):
            return str(cfg["main_branch"])
    return str(project.config()["main_branch"])


def main_refs(project: Project, main: str) -> list[str]:
    """本地主分支可能落后，origin 上的同名分支也算主分支。"""
    return [r for r in ("refs/heads/" + main, "refs/remotes/origin/" + main)
            if _git(project.root, "rev-parse", "--verify", "-q", r + "^{commit}") is not None]


def on_main_branch(project: Project) -> bool:
    cur = current_branch(project)
    return cur is not None and project.guarded() and cur == main_branch(project)


def _worktrees(project: Project) -> list[tuple[str, list[str]]]:
    """(路径, 其余属性行)；第一项是主检出。"""
    out = (_git(project.root, "worktree", "list", "--porcelain") or b"").decode("utf-8", "replace")
    return [(b[0].partition(" ")[2], b[1:]) for b in (x.splitlines() for x in out.split("\n\n")) if b]


def main_checkout(project: Project) -> str:
    """主检出的路径；主仓是 bare 时为 bare 仓目录，不是 git 仓库时为项目根。
    shortcut: 用 `git init --separate-git-dir` 建的仓库里 git 不记录主检出位置，返回的可能是 git 目录；有人这样用再处理。"""
    trees = _worktrees(project)
    if not trees:
        return project.root
    top = _git(trees[0][0], "rev-parse", "--show-toplevel")  # 子模块里 git 报的是 .git/modules/ 下的目录
    return top.decode().strip() if top else trees[0][0]


def branch_worktrees(project: Project) -> dict[str, str]:
    """检出着的分支 -> worktree 路径；同一分支强制检出多份时取最先登记的，主检出优先。"""
    lead = "branch refs/heads/"
    return {a[len(lead):]: path if n else main_checkout(project)
            for n, (path, attrs) in reversed(list(enumerate(_worktrees(project)))) if not any(a.startswith("prunable") for a in attrs)
            for a in attrs if a.startswith(lead)}


def branch_worktree(project: Project, branch: str) -> str | None:
    """检出该分支的 worktree 路径；没有检出为 None。"""
    return branch_worktrees(project).get(branch)


def ledger_worktree(project: Project) -> str | None:
    """检出需求分支的 worktree 路径；没有进行中的需求，或需求分支没有检出，为 None。"""
    return branch_worktree(project, str((project.requirement() or {}).get("branch")))


def on_requirement_branch(project: Project) -> bool:
    cur = current_branch(project)
    return cur is not None and cur == (project.requirement() or {}).get("branch")


def require_requirement_branch(project: Project) -> None:
    """写「寿命 = 需求」的内容前调用：只有 state/meta.json 登记的需求分支能写。"""
    if on_requirement_branch(project):
        return
    req = project.requirement()
    if req is None:
        raise KeelError("这个分支上没有进行中的需求，需求级记录无处登记；从主分支另开分支，在上面执行 `keel req start`", 3)
    want, where = req.get("branch"), ledger_worktree(project)
    raise KeelError(f"需求级记录只能在需求分支 {want} 上写，当前是 {current_branch(project) or '游离 HEAD'}。"
                    + (f"台账在 {where}：独自开发时到那里执行同一条命令，多 agent 并行时交给负责台账的会话" if where else
                       f"{want} 没有在任何工作树检出：先检出它；分支改过名就改回来"), 3)


def _blobs(out: bytes | None, column: int) -> dict[str, str]:
    """ls-tree / ls-files 的 -z 输出：路径 -> 第 column 列的 blob。"""
    res: dict[str, str] = {}
    for rec in (out or b"").decode("utf-8", "replace").split("\0"):
        meta, _, path = rec.partition("\t")
        if path:
            res[path] = meta.split()[column]
    return res


def head_blobs(project: Project, paths: tuple[str, ...], ref: str = "HEAD") -> dict[str, str]:
    return _blobs(_git(project.root, "ls-tree", "-r", "-z", ref, "--", *paths), 2)


def index_blobs(project: Project, paths: tuple[str, ...]) -> dict[str, str]:
    return _blobs(_git(project.root, "ls-files", "-s", "-z", "--", *paths), 1)


def hidden_files(project: Project, path: str) -> list[str]:
    """path 下设了 assume-unchanged 或 skip-worktree 的文件：git 不报它们的改动，删了可能取不回来。"""
    out = _git(project.root, "ls-files", "-v", "-z", "--", path)
    if out is None:
        raise KeelError("git ls-files 执行失败，未做任何改动", 3)
    return [x[2:] for x in os.fsdecode(out).split("\0") if x and x[0] != "H"]


def contents(project: Project, blobs: dict[str, str]) -> dict[str, bytes]:
    """路径 -> blob 的内容；一次读完，不逐个起 git 进程。"""
    out = _git(project.root, "cat-file", "--batch", stdin="".join(b + "\n" for b in blobs.values()).encode())
    if out is None:
        raise KeelError("读不出 git 里的台账内容", 3)
    res: dict[str, bytes] = {}
    pos = 0
    for path in blobs:  # 每条输出：<sha> blob <字节数>\n<内容>\n
        start = out.index(b"\n", pos) + 1
        head = out[pos:start].split()
        if len(head) < 3:  # `<sha> missing`：嵌套仓的指针，没有内容
            res[path], pos = b"", start
            continue
        end = start + int(head[2])
        res[path], pos = out[start:end], end + 1
    return res


def index_files(project: Project, tops: tuple[str, ...]) -> dict[str, bytes]:
    """暂存区里 tops 下全部文件的内容。"""
    return contents(project, index_blobs(project, tops))


def _comparable(project: Project, blobs: dict[str, str], cur: dict[str, str]) -> dict[str, str]:
    """git 按原始字节算 blob；与 cur 对不上的读出内容，用同一个 blob_sha 重算再比。"""
    differ = {p: b for p, b in blobs.items() if p in cur and b != cur[p]}
    return {**blobs, **{p: blob_sha(data) for p, data in contents(project, differ).items()}} if differ else blobs


def head_text(project: Project, relpath: str, ref: str = "HEAD") -> str | None:
    out = _git(project.root, "show", f"{ref}:./{relpath}")
    return None if out is None else out.decode("utf-8", "replace")


def region_text(file_text: str, name: str) -> str | None:
    """名为 name 的生成区，连同两个标记；标记缺失、重复、顺序不对，或中间夹着别的 keel 标记，返回 None。"""
    marks = [m[1] for m in GENERATED_MARK.finditer(file_text) if m[2] == name]
    found = [m[0] for m in GENERATED.finditer(file_text) if m[1] == name]
    return found[0] if marks == ["begin", "end"] and found and found[0].count("<!-- keel:") == 2 else None


def marker_error(relpath: str) -> KeelError:
    kind = re.sub(r"^[0-9]+-", "", os.path.basename(relpath)[:-3])  # 与 doc new 的类型名一致
    return KeelError(f"{relpath} 里 keel 生成区 {REGIONS[relpath]} 的标记缺失、重复或位置不对。标记是刚改坏的就从 git 还原；"
                     f"本来就没有的，先把文件移走，用 `.keel/bin/keel doc new {kind}` 重建，再把正文搬进各章节", 3)


def generated_files(project: Project) -> list[str]:
    """工作区里现有的、整份由工具生成的文件。"""
    names = os.listdir(project.devdocs) if os.path.isdir(project.devdocs) else []
    return sorted(rel for n in names if is_generated(rel := "docs/devdocs/" + n))


def check_generated_links(project: Project, relpath: str) -> None:
    parts = relpath.split("/")
    chain = [os.path.join(project.root, *parts[:n]) for n in range(1, len(parts) + 1)]
    if any(os.path.islink(c) for c in chain):
        raise KeelError(f"拒绝写入 {relpath}：它或上级目录是符号链接", 3)


def write_atomic(project: Project, relpath: str, data: bytes, *, record: bool = True) -> None:
    """调用方须已持有 project.lock()。record=False 用于不受保护的 md（正文由模型写）。"""
    project.check_links()
    raw = os.path.normpath(os.path.join(project.root, relpath))
    if raw.startswith(project.devdocs + os.sep) and raw.endswith(".md") and not is_protected(relpath):
        # 按字面路径比较；自身或上级是符号链接就会写到项目外，拒绝
        check_generated_links(project, relpath)
        path = raw
    else:
        path = os.path.realpath(raw)
        allowed = [os.path.realpath(d) for d in (project.state_dir, project.records_dir, project.keel_dir)]
        if not any(path.startswith(a + os.sep) for a in allowed):
            raise KeelError(f"拒绝写入 {relpath}：目标不在 state/、records/、.keel/ 内，也不是 docs/devdocs/ 下的 md", 3)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not record:
        _replace_file(path, data)
        return
    m, bak = project.manifest(), None
    if os.path.exists(path):
        # 先备份再写：磁盘满时恢复不需要新空间；放 .keel/ 里，恢复失败时留得住，不会被 cleanup_tmp 清掉
        bak = os.path.join(project.keel_dir, os.path.basename(path) + ".bak")
        with open(path, "rb") as f:
            _replace_file(bak, f.read())
    try:
        _replace_file(path, data)
        try:
            project.save_manifest({**m, relpath: blob_sha(data)})
        except Exception as e:
            # 内容和登记对不上，下次会被 K1 拦住，没法原样重跑
            try:
                if bak:
                    os.replace(bak, path)
                else:
                    os.remove(path)
            except OSError:
                if bak:
                    kept, bak = os.path.relpath(bak, project.root), None
                    raise KeelError(f"{relpath} 没写成，旧内容也没能换回来，备份在 {kept} ，由人拷回去。原因：{e}", 3) from e
            raise
    finally:
        if bak:
            with suppress(OSError):
                os.remove(bak)


def remove(project: Project, relpath: str) -> None:
    """删除 docs/devdocs/ 下的文件，并记下是工具删的。调用方须已持有 project.lock()。"""
    project.check_links()
    raw = os.path.normpath(os.path.join(project.root, relpath))
    path = os.path.join(os.path.realpath(os.path.dirname(raw)), os.path.basename(raw))
    if not path.startswith(project.devdocs + os.sep):
        raise KeelError(f"拒绝删除 {relpath}：目标不在 docs/devdocs/ 内", 3)
    before = project.manifest()
    project.save_manifest({**before, relpath: DELETED})
    try:
        os.remove(path)
    except OSError:
        project.save_manifest(before)
        raise


def withdraw(project: Project, rels: list[str], before: dict[str, str]) -> list[str]:
    """写到一半失败：删掉这次新建的 rels，manifest 里它们的登记退回 before；返回没删掉的。"""
    left = []
    for rel in rels:
        try:
            os.remove(os.path.join(project.root, rel))
        except FileNotFoundError:
            pass
        except OSError:
            left.append(rel)
    try:
        man = {k: v for k, v in project.manifest().items() if k not in rels or k in left}
        man.update({k: v for k, v in before.items() if k in rels and k not in left})  # 重用了刚删的编号
        project.save_manifest(man)
    except (OSError, KeelError):
        pass  # 文件已不在，残留的登记项由下次写会话的 prune_manifest 清掉
    return left


def _default_main(project: Project) -> str | None:
    out = _git(project.root, "symbolic-ref", "-q", "refs/remotes/origin/HEAD")
    if out:
        return out.decode().strip().removeprefix("refs/remotes/origin/")
    if _git(project.root, "rev-parse", "--verify", "-q", "HEAD") is None and not _git(project.root, "for-each-ref", "--count=1"):
        return current_branch(project)  # 还没有任何提交：第一次提交会落在这个分支上
    have = [b for b in ("main", "master")
            if _git(project.root, "show-ref", "--verify", "-q", "refs/heads/" + b) is not None]
    return have[0] if len(have) == 1 else None


def is_branch_name(project: Project, name: str) -> bool:
    out = _git(project.root, "check-ref-format", "--branch", name)
    return (out or b"").decode().strip() == name != ""  # 不等：@{-1} 这类写法


def init_records(project: Project, main: str | None, code_main: dict[str, str], adoption: dict[str, str],
                 migrated_from: str | None = None, legacy: str | None = None) -> None:
    """写项目配置；已初始化时只更新 code_main、adoption 里给出的仓。调用方须已持有 project.lock()。"""
    if project.is_managed():
        cfg = project.config()
        cur = cfg.get("main_branch")
        if main and main != cur:
            raise KeelError(f"项目已初始化，主分支是 {cur}，--main {main} 未生效", 2)
        if code_main or adoption:
            _write_config(project, {**cfg, "code_main": {**(cfg.get("code_main") or {}), **code_main},
                                    "adoption": {**(cfg.get("adoption") or {}), **adoption}})
        return
    if main is None:
        main = _default_main(project)
        if main is None:
            raise KeelError("判断不出主分支（没有 origin/HEAD，本地也不是恰有 main 或 master 之一），"
                            "用 `keel init --main <分支名>` 指明", 2)
    elif not is_branch_name(project, main):
        raise KeelError(f"--main {main!r} 不是合法的分支名", 2)
    _write_config(project, {"schema": "keel.project.v1", "main_branch": main, "code_main": code_main, "adoption": adoption,
                            "migrated_from": migrated_from, **({"legacy": legacy} if legacy else {})})


def _write_config(project: Project, cfg: dict[str, Any]) -> None:
    write_atomic(project, RECORDS_META, (json.dumps(cfg, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def record_generated(project: Project, key: str, text: str) -> None:
    m = project.manifest()
    m[key] = blob_sha(text.encode("utf-8"))
    project.save_manifest(m)


def _file_sha(path: str) -> str:
    try:
        with open(path, "rb") as fh:
            return blob_sha(fh.read())
    except OSError:
        return UNREADABLE


def _region_sha(file_text: str, name: str) -> str:
    """区块读不出（标记被删坏）与文件读不了同判。"""
    r = region_text(file_text, name)
    return UNREADABLE if r is None else blob_sha(r.encode("utf-8"))


def _current_blobs(project: Project) -> dict[str, str]:
    """受保护项的当前 blob：相对路径或区键 -> sha。"""
    cur: dict[str, str] = {}

    def unreadable_dir(e: OSError) -> None:  # 读不了的子目录会藏住其中文件，记为违规
        if not isinstance(e, FileNotFoundError) and e.filename:
            cur[os.path.relpath(e.filename, project.root)] = UNREADABLE

    for top in PROTECTED:
        for d, _dirs, files in os.walk(os.path.join(project.root, top), onerror=unreadable_dir):
            for f in files:
                if f.startswith(".") and f.endswith(".keel-tmp"):
                    continue
                p = os.path.join(d, f)
                cur[os.path.relpath(p, project.root)] = _file_sha(p)
    for rel in generated_files(project):
        cur[rel] = _file_sha(os.path.join(project.root, rel))
    for rel, name in REGIONS.items():
        p = os.path.join(project.root, rel)
        if os.path.lexists(p):  # 只有文件本身不在才算区块缺失
            try:
                with open(p, "rb") as fh:
                    cur[region_key(rel)] = _region_sha(fh.read().decode("utf-8", "replace"), name)
            except OSError:
                cur[region_key(rel)] = UNREADABLE
    return cur


def _legal(c: str | None, mv: str | None, heads: list[str | None]) -> bool:
    """c 等于 manifest 或任一合法提交里的版本即合法。缺失时：工具删的合法；只要有一个合法提交里也没有它就合法
    （切分支带走的、对方删掉的）；其余 HEAD 有而工作区没有的是手工删除。"""
    if c is None:
        return mv == DELETED or None in heads
    return c != UNREADABLE and c in [*heads, mv]


def _violations(project: Project, cur: dict[str, str], man: dict[str, str], refs: list[str]) -> list[str]:
    def whole(paths: Iterable[str]) -> set[str]:
        return {p for p in paths if is_protected(p) or is_generated(p)}

    trees = [head_blobs(project, ("docs/devdocs/",), r) for r in refs]
    heads = [_comparable(project, {p: t[p] for p in whole(t)}, cur) for t in trees]
    keys = whole([*cur, *heads[0], *man])
    bad = [k for k in keys if not _legal(cur.get(k), man.get(k), [h.get(k) for h in heads])]
    for rel, name in REGIONS.items():
        key = region_key(rel)
        c, mv = cur.get(key), man.get(key)
        if c is None or c == mv:  # 文件整个不在就没有生成内容可查；与 manifest 对不上时才查 HEAD
            continue
        hs: list[str | None] = []
        for r in refs:
            ht = head_text(project, rel, r)
            hr = region_text(ht, name) if ht else None
            hs.append(None if hr is None else blob_sha(hr.encode("utf-8")))
        if (mv is not None or any(hs)) and not _legal(c, mv, hs):
            bad.append(key)
    return sorted(bad)


def ops_in_progress(project: Project) -> list[str]:
    ops = [r for r in OP_HEADS if _git(project.root, "rev-parse", "--verify", "-q", r) is not None]
    if "REBASE_HEAD" in ops:  # rebase 成功后它仍会残留，目录还在才是进行中
        dirs = _git(project.root, "rev-parse", "--git-path", "rebase-merge", "--git-path", "rebase-apply") or b""
        if not any(os.path.isdir(os.path.join(project.root, d)) for d in os.fsdecode(dirs).splitlines()):
            ops.remove("REBASE_HEAD")
    return ops


def merge_from_elsewhere(project: Project, heads: list[str]) -> bool:
    """正往需求分支里合并 heads，而它们不是从别的克隆的同一分支取来的。只有需求分支能写 state/，这时对方带来的改动不可信。
    分支名从 HEAD 读：工作区里的已经是合并结果。"""
    try:
        branch = json.loads(head_text(project, STATE_META) or "{}").get("branch")
    except (ValueError, AttributeError):
        return False
    if not branch or branch != current_branch(project):
        return False
    refs = (_git(project.root, "for-each-ref", "--format=%(refname)", "refs/remotes") or b"").decode("utf-8", "replace").splitlines()
    same = [r for r in refs if r.endswith("/" + branch)] + _fetched(project, branch)
    return not heads or any(all(_git(project.root, "merge-base", "--is-ancestor", h, r) is None for r in same) for h in heads)


def _fetched(project: Project, branch: str) -> list[str]:
    """最近一次 fetch 从别的仓取来的 branch；没配远端、直接 `git pull <地址>` 时没有远端跟踪分支。不带分支名的是对方检出的那个。"""
    path = (_git(project.root, "rev-parse", "--git-path", "FETCH_HEAD") or b"").decode().strip()
    try:
        with open(os.path.join(project.root, path), encoding="utf-8", errors="replace") as f:
            rows = [ln.rstrip("\n").split("\t") for ln in f]
    except OSError:
        return []
    return [r[0] for r in rows if len(r) == 3 and (r[2].startswith(f"branch '{branch}' of ") or not re.match(r"(?:branch|tag) '", r[2]))]


def merged_state_violations(project: Project, heads: list[str]) -> list[str]:
    """合进需求分支的 state/ 改动：不是 HEAD 里的，也不是工具在这里写的。"""
    if not merge_from_elsewhere(project, heads):
        return []
    bad = _violations(project, _current_blobs(project), project.manifest(), ["HEAD"])
    return [b for b in bad if b.startswith(STATE_REL + "/")]


def integrity_violations(project: Project) -> list[str]:
    project.check_links()
    if not project.guarded():
        return []
    cur, man = _current_blobs(project), project.manifest()
    bad = _violations(project, cur, man, ["HEAD"])
    if bad:  # 只在有疑点时才查合并类操作，平常不多跑 git
        ops = ops_in_progress(project)
        if ops:
            bad = _violations(project, cur, man, ["HEAD", *ops])
            if "MERGE_HEAD" in ops:
                bad = sorted({*bad, *merged_state_violations(project, ["MERGE_HEAD"])})
    return bad


def staged_mismatches(project: Project, scope: set[str]) -> list[str]:
    """scope 里暂存内容与工作区不同的受保护项。完整性只查工作区，提交的却是暂存区，两者不同就能绕过。"""
    cur = _current_blobs(project)
    paths = {p for p in scope if is_protected(p) or is_generated(p)}
    idx = _comparable(project, index_blobs(project, ("docs/devdocs/",)), cur)
    for rel in scope & set(REGIONS):  # 手写部分允许只暂存一部分，只比生成区
        paths.add(region_key(rel))
        text = head_text(project, rel, ref="")
        if text is not None:
            idx[region_key(rel)] = _region_sha(text, REGIONS[rel])
    return sorted(p for p in paths if idx.get(p) != cur.get(p))


def prune_manifest(project: Project) -> None:
    """调用方须已持有锁且 require_intact 已通过：此时文件缺失的登记项都是合法缺失（如切分支），删掉。
    「工具删的」留到 HEAD 里也没有该文件（删除已提交）；文件又回来了就作废，免得放过下一次手工删除。"""
    m = project.manifest()
    gone = tuple(k.split("#")[0] for k, v in m.items() if v == DELETED)
    head = head_blobs(project, gone) if gone else {}

    def keep(path: str, value: str) -> bool:
        exists = os.path.lexists(os.path.join(project.root, path))
        return not exists and path in head if value == DELETED else exists

    kept = {k: v for k, v in m.items() if keep(k.split("#")[0], v)}
    if kept != m:
        project.save_manifest(kept)


def require_intact(project: Project, only_state: bool = False) -> None:
    """only_state=True 供 render：只有生成内容（K2）对不上时允许继续，由 render 从状态重新生成。"""
    bad = integrity_violations(project)
    if only_state:
        bad = [b for b in bad if is_protected(b)]
    if not bad:
        return
    for rel in bad:
        p = os.path.join(project.root, rel)
        if rel.endswith(".json") and os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as f:
                text = f.read()
            try:
                json.loads(text)
            except ValueError:
                if "<<<<<<<" in text:
                    raise KeelError(f"{rel} 有合并冲突：先手工解决冲突，再人工确认。{HUMAN_ONLY} {ACCEPT_CMD}", 3) from None
    state = [b for b in bad if is_protected(b)]
    if not state:
        cur = _current_blobs(project)
        for rel in REGIONS:
            if region_key(rel) in bad and cur.get(region_key(rel)) == UNREADABLE:  # render 也救不了
                raise marker_error(rel)
    lines = [f"{b}：状态文件被非工具改动" for b in state] + [f"{b}：生成内容被手改" for b in bad if b not in state]
    raise KeelError("\n".join(lines) + "\n" + (ACCEPT_HINT if state else RENDER_HINT), 3)


def cleanup_tmp(project: Project) -> None:
    for top in PROTECTED:
        for d, _dirs, files in os.walk(os.path.join(project.root, top)):
            for f in files:
                if f.startswith(".") and f.endswith(".keel-tmp"):
                    os.remove(os.path.join(d, f))
