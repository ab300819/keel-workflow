"""垫片 .keel/bin/keel、git 钩子串接与合并配置。"""
from __future__ import annotations

import os
import shlex
import stat

from . import store
from .store import KeelError, Project

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # keel.py 所在目录
PLUGIN_DIR = os.path.abspath(os.path.join(SCRIPTS, "..", "..", ".."))
MARK = "# keel pre-commit"
RETRUST = "客户端升级插件后要求重新信任钩子的，先去信任（如 /hooks）"
NOT_READY = 4  # 垫片自检失败（缺 python3 或 keel.py）：钩子只对它放行


def _gate_hook(name: str, mark: str, check: str, what: str) -> str:
    return f"""#!/bin/bash
{mark}：先跑 keel 门禁，再执行被串接的旧 hook
# 垫片不进 git，新开的 worktree 里没有：依次试自己的和同一仓其他检出的，查的都是当前工作树
done= last=
while IFS= read -r d; do
  K="$d/.keel/bin/keel"
  [ -x "$K" ] || continue
  [ "$d" != . ] && [ "$d" -ef . ] && continue
  "$K" check {check} </dev/null; rc=$?
  case $rc in
    0) done=1; break ;;
    {NOT_READY}|126|127) last=$rc ;;
    *) exit 1 ;;  # 1 被门拦下；3 检查启动了却完成不了（状态读不出、manifest 损坏）：同样拒绝
  esac
done < <(echo .; git worktree list --porcelain | sed -n 's/^worktree //p')
if [ -n "$done" ]; then :
elif [ -n "$last" ]; then echo "keel 不可用（退出码 ${{last}}），本次{what}未检查；开新会话会重写垫片（{RETRUST}）" >&2
else echo "keel：.keel/bin/keel 不存在，跳过状态检查（开一次装了 keel 插件的会话即可生成）" >&2
fi
C="$(dirname "$0")/{name}.keel-chained"
if [ -x "$C" ]; then exec "$C" "$@"; fi
exit 0
"""


HOOK = _gate_hook("pre-commit", MARK, "--staged", "提交")
MERGE_MARK = "# keel pre-merge-commit"
MERGE_HOOK = _gate_hook("pre-merge-commit", MERGE_MARK, "--merge", "合并")
MSG_MARK = "# keel commit-msg"
MSG_HOOK = f"""#!/bin/bash
{MSG_MARK}：提醒提交信息里的 keel 编号（任何结果都不拦），再执行被串接的旧 hook
K=./.keel/bin/keel
[ -x "$K" ] && {{ "$K" check --msg "$1" || true; }}
C="$(dirname "$0")/commit-msg.keel-chained"
if [ -x "$C" ]; then exec "$C" "$@"; fi
exit 0
"""
HOOKS = (("pre-commit", MARK, HOOK), ("commit-msg", MSG_MARK, MSG_HOOK),
         ("pre-merge-commit", MERGE_MARK, MERGE_HOOK))
SHIM = """#!/bin/bash
T={target}
command -v python3 >/dev/null 2>&1 || {{ echo "keel 工具未就绪：缺 python3" >&2; exit {rc}; }}
[ -f "$T" ] || {{ echo "keel 工具未就绪：缺 ${{T}}（插件已升级或卸载；开一次装了 keel 插件的会话即可重写垫片，""" + RETRUST + """）" >&2; exit {rc}; }}
exec python3 "$T" "$@"
"""
UNMIGRATED = ("keel：本项目台账尚未迁移，写台账和 backlog 的命令会拒绝执行，任务卡、完成门和状态文件的检查都没有生效，"
              "现在做的开发没有工具把关；"
              "向用户说明" + store.TWO_WAYS + "；新项目只是先写了文档的，照命令的提示处理")


def git_path(project: Project, rel: str) -> str | None:
    """⛔ 不拼 $ROOT/.git：worktree、子模块里 .git 是文件，core.hooksPath 也会改 hooks 位置。"""
    out = store._git(project.root, "rev-parse", "--git-path", rel)
    return None if out is None else os.path.join(project.root, out.decode().strip())


def install_shim(project: Project, plugin_root: str) -> str:
    project.check_links()
    bindir = os.path.join(project.keel_dir, "bin")
    if os.path.islink(bindir):
        raise KeelError(".keel/bin 是符号链接，拒绝写垫片", 3)
    os.makedirs(bindir, exist_ok=True)
    target = os.path.join(os.path.abspath(plugin_root), "skills", "shared", "scripts", "keel.py")
    shim = os.path.join(bindir, "keel")
    store._replace_file(shim, SHIM.format(target=shlex.quote(target), rc=NOT_READY).encode())
    os.chmod(shim, 0o755)
    ex = git_path(project, "info/exclude")
    if ex is not None:
        try:
            with open(ex, encoding="utf-8") as f:
                old = f.read()
        except FileNotFoundError:
            old = ""
        if ".keel/" not in old.splitlines():
            os.makedirs(os.path.dirname(ex), exist_ok=True)
            with open(ex, "a", encoding="utf-8") as f:
                f.write(("" if old.endswith("\n") or not old else "\n") + ".keel/\n")
    return UNMIGRATED if project.old_files() else ""


def _make_executable(path: str) -> None:
    """给能读的用户类别补执行位，不放宽原有的读写权限。"""
    mode = stat.S_IMODE(os.stat(path).st_mode)
    os.chmod(path, mode | (mode & 0o444) >> 2)


def _install_hook(d: str, name: str, mark: str, text: str) -> list[str]:
    hook, chained = os.path.join(d, name), os.path.join(d, name + ".keel-chained")
    old = None
    if os.path.lexists(hook):
        with open(hook, encoding="utf-8", errors="replace") as f:
            old = f.read()
    if old == text:
        if os.access(hook, os.X_OK):
            return [f"{hook} 已是 keel hook，未改动"]
        _make_executable(hook)
        return [f"{hook} 没有执行位，git 会跳过它；已补上执行位"]
    msgs = []
    if old is not None and mark not in old:  # 旧版 keel hook 直接覆盖升级；别人的 hook 串接
        if os.path.lexists(chained):
            raise KeelError(f"{chained} 已存在，先人工合并两个 hook 再重试", 3)
        os.rename(hook, chained)
        msgs.append(f"原 {name} 改名为 {chained}，由 keel hook 串接执行")
    with open(hook, "w", encoding="utf-8") as f:
        f.write(text)
    _make_executable(hook)
    return msgs + [f"已写入 {hook}"]


def _config(project: Project, key: str) -> str | None:
    """各层级合起来生效的值；没设过为 None。"""
    out = store._git(project.root, "config", "--get", key)
    return None if out is None else out.decode("utf-8", "replace").strip()


def _set_config(project: Project, key: str, value: str) -> str:
    # --replace-all：同名多值时 git 只认最后一个，前面的本来就不生效
    if store._git(project.root, "config", "--local", "--replace-all", key, value) is None:
        raise KeelError(f"写不了仓库的 git 配置 {key}", 3)
    return f"已写仓库配置 {key} = {value}"


def configure_merge(project: Project, requirement: str | None) -> list[str]:
    """快进合并不触发任何能拦截的钩子，所以让合入主分支和需求分支一定产生合并提交。只写仓库级配置。"""
    if not project.guarded():
        return ["项目未初始化，合并配置未写；`keel init` 后再执行一次 git-hook install"]
    msgs = []
    for branch in filter(None, (store.main_branch(project), requirement)):
        key = f"branch.{branch}.mergeOptions"
        opts = (_config(project, key) or "").split()
        # 互斥选项以最后一个为准；--squash 不移动分支，且与 --no-ff 同用会报错
        if "--squash" not in opts and [o for o in opts if o in ("--ff", "--no-ff", "--ff-only")][-1:] != ["--no-ff"]:
            msgs.append(_set_config(project, key, " ".join([*opts, "--no-ff"]))
                        + f"（在 {branch} 上用 `git merge --squash` 时要同时加 --ff）")
    if _config(project, "pull.ff") is None and _config(project, "pull.rebase") is None:
        # 没设 pull.ff 时 git pull 听 merge.ff 的，照抄它才不改变用户原来的习惯
        msgs.append(_set_config(project, "pull.ff", _config(project, "merge.ff") or "true") + "（让 git pull 不受上一项影响）")
    return msgs


def _prepare_main_checkout(project: Project, plugin_root: str, hooks_dir: str) -> list[str]:
    """合入主分支在检出它的工作树里做，那里要有垫片，钩子才查得了。没有检出时用主检出。"""
    path = (store.branch_worktree(project, store.main_branch(project)) if project.guarded() else None) or store.main_checkout(project)
    if store._git(path, "rev-parse", "--is-inside-work-tree") != b"true\n":  # bare 仓没有工作树
        return []
    there = Project(os.path.realpath(path))
    install_shim(there, plugin_root)
    msgs = [f"已写入 {os.path.join(path, '.keel', 'bin', 'keel')}"]
    # 钩子目录不同，说明 core.hooksPath 是相对路径。⛔ 不替那边写：钩子文件通常被跟踪，会弄脏工作区并让合并冲突
    d = git_path(there, "hooks")
    if d is not None and os.path.realpath(d) != os.path.realpath(hooks_dir) and not _has_merge_hook(d):
        msgs.append(f"⚠️ 主分支那边还没有合并检查（core.hooksPath 是相对路径，每个工作树各用各的钩子）：先到 {path}，确认检出的是主分支，执行下面的命令，再把它写的钩子文件单独提交\n"
                    f"  cd {shlex.quote(path)} && .keel/bin/keel git-hook install")
    return msgs


def _has_merge_hook(hooks_dir: str) -> bool:
    """keel 的钩子在且可执行；没有执行位的 git 会跳过。"""
    path = os.path.join(hooks_dir, "pre-merge-commit")
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return MERGE_MARK in f.read() and os.access(path, os.X_OK)
    except OSError:
        return False


def git_hook_install(project: Project, plugin_root: str, requirement: str | None = None) -> str:
    """requirement：正要开始的需求的分支；不给时取已登记的。"""
    d = git_path(project, "hooks")
    if d is None:
        raise KeelError("不是 git 仓库，无法安装 git 钩子", 3)
    msgs = []
    rel = os.path.relpath(os.path.realpath(d), project.root)
    if not rel.startswith("..") and rel.split(os.sep)[0] != ".git":
        msgs.append(f"注意：hooks 目录 {rel} 在工作区内（core.hooksPath），本次改动的是与团队共享的受控文件")
    os.makedirs(d, exist_ok=True)
    for name, mark, text in HOOKS:
        msgs += _install_hook(d, name, mark, text)
    msgs += _prepare_main_checkout(project, plugin_root, d)
    msgs += configure_merge(project, requirement or (project.requirement() or {}).get("branch"))
    return "\n".join(msgs + ["提交前跑 .keel/bin/keel check --staged，合并前跑 check --merge，提交信息里的 keel 编号会提醒"])
