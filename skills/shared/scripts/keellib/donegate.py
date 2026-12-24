"""完成门：任务进入已完成 / review_pending 前，按登记的提交检查测试顺序、测试冻结、注错记录、纯移动与是否已合入。"""
from __future__ import annotations

import fnmatch
import os
import re
import subprocess
from collections.abc import Callable
from typing import Any

from . import movecheck, schema, store
from .store import KeelError, Project, _default_main, main_checkout

DONE_STATES = ("已完成", "review_pending")
# 测试提交里只冻结测试文件（同提交的骨架不冻结）：任一目录段在 TEST_DIRS 里，或文件名匹配 TEST_PATH_PATTERNS
TEST_DIRS = ("test", "tests", "__tests__", "spec", "specs")
TEST_PATH_PATTERNS = ("test_*", "*_test.*", "*.test.*", "*.spec.*", "*Test.*", "*Tests.*", "*_spec.*")
_FM_RE = re.compile(r"\A---\n(.*?)\n---", re.S)


def _git(d: str, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(["git", "-C", d, "-c", "core.fsmonitor=false", *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace")
    except OSError as e:
        raise KeelError(f"git 无法运行：{e}", 1) from e


def _inside(base: str, rel: str) -> str | None:
    """rel 来自任务文件：只认 base 内的相对路径，免得读项目外的目录或在外部仓库跑 git（及其 diff 配置）。"""
    root = os.path.realpath(base)
    full = os.path.realpath(os.path.join(root, rel))
    if os.path.isabs(rel) or ".." in rel.replace("\\", "/").split("/") or os.path.commonpath([root, full]) != root:
        return None
    return full


def audit_path(project: Project, rel: str) -> str | None:
    """rel 须从项目根算起、落在 docs/devdocs/audit/ 之下，否则为 None。"""
    full = _inside(project.root, rel)
    return full if full and full.startswith(os.path.join(project.devdocs, "audit") + os.sep) else None


def _clean(v: str) -> str:
    v = re.sub(r"\s+#.*$", "", v).strip()
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'" else v


def declaration(project: Project) -> tuple[str, dict[str, str]] | None:
    """AGENTS.md frontmatter 的 workspace 块 -> (mode, {代码根 name: path})；没有该块返回 None。
    只认 mode 与 code_roots 的 name / path（字符串项、对象项、行内列表），不是通用 YAML 解析。"""
    try:
        with open(os.path.join(project.root, "AGENTS.md"), encoding="utf-8", errors="replace") as f:
            m = _FM_RE.match(f.read(65536))
    except OSError:
        return None
    lines = m.group(1).split("\n") if m else []
    start = next((k for k, ln in enumerate(lines) if ln.rstrip() == "workspace:"), None)
    if start is None:
        return None
    items: list[dict[str, str]] = []
    mode, in_roots, key_indent = "", False, 0
    for raw in lines[start + 1:]:
        t = raw.strip()
        if not t or t.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        if indent == 0:
            break
        if in_roots and (t.startswith("-") or indent > key_indent):
            if t.startswith("-"):
                t = t[1:].strip()
                items.append({})
                if ":" not in t:  # 字符串项 foo 等价于 {name: foo}
                    items[-1]["name"] = _clean(t)
                    continue
            k, _, v = t.partition(":")
            if items and k.strip() in ("name", "path"):
                items[-1][k.strip()] = _clean(v)
            continue
        in_roots = False
        k, _, v = t.partition(":")
        if k.strip() == "mode":
            mode = _clean(v)
        elif k.strip() == "code_roots":
            v = _clean(v)
            key_indent, in_roots = indent, not v
            items += [{"name": _clean(n)} for n in v.strip("[]").split(",") if _clean(n)]
    return mode, {i["name"]: i.get("path", "") for i in items if i.get("name")}


def _code_repo(project: Project, d: str) -> str | None:
    """d 所在仓的根（代码根可以是别的仓的子目录；bare 仓为 d 本身）。d 属于文档仓时为 None：
    空目录（如未初始化的子模块）里跑 git 会向上找到文档仓，它的提交不能顶替。"""
    def common(x: str) -> str | None:  # 同一个仓的各 worktree 共用一个
        p = _git(x, "rev-parse", "--git-common-dir")
        return os.path.realpath(os.path.join(x, p.stdout.rstrip("\n"))) if p.returncode == 0 else None
    here = common(d)
    if here is not None and here == common(project.root):
        return None
    top = _git(d, "rev-parse", "--show-toplevel")  # 要回到根：冻结检查按仓根起算的路径比较
    return top.stdout.rstrip("\n") if top.returncode == 0 else d


def _repo_dirs(project: Project, repo: str, decl: tuple[str, dict[str, str]] | None) -> tuple[list[str], str]:
    """(候选仓目录, 都解析不到时的提示)。有声明时只认声明，不猜同名目录（可能是另一个仓）。
    相对路径从主检出算起：worktree 可以放在任何地方，里面也不初始化子模块。"""
    main = main_checkout(project)
    in_docs = "{} 落在文档仓里，子模块没初始化或代码根声明错了"
    if decl is None:
        return ([d for d in (project.root, _inside(main, repo)) if d],
                f"在项目根和 <根>/{repo} 下都解析不到：核对 sha；shell / linked 布局先用 /workspace-topology 落声明")
    mode, roots = decl
    if mode == "shell":
        p = _git(project.root, "config", "-f", ".gitmodules", f"submodule.{repo}.path")
        sub = p.stdout.strip() if p.returncode == 0 else ""
        if sub:
            d = _inside(main, sub)
            if d and os.path.isdir(d):
                d = _code_repo(project, d)
                if d is None:
                    return [], in_docs.format(os.path.join(main, sub)) + f"：初始化在主检出 {main} 里跑 git submodule update --init"
            return ([d] if d else []), f"在主检出 {main} 的子模块 {repo}（{sub}）里解析不到：先在那里 git submodule update，或核对 sha"
    if mode == "linked" and roots.get(repo):
        d = os.path.realpath(os.path.join(main, os.path.expanduser(roots[repo])))
        if not os.path.isdir(d):
            return [], f"声明的代码根 {repo} 路径 {roots[repo]} 不存在：用 /workspace-topology reconcile 修声明"
        top = _code_repo(project, d)
        if top is None:
            return [], in_docs.format(d) + "：用 /workspace-topology reconcile 修声明"
        return [top], f"在代码根 {repo}（{d}）里解析不到：核对 sha，或先把提交取到这个仓"
    if mode in ("shell", "linked") and repo in roots:  # 不能退回文档仓：它的提交会顶替代码仓的
        lack = f".gitmodules 里没有名为 {repo} 的子模块" if mode == "shell" else "代码根没写 path"
        return [], f"声明不全：{repo}，{lack}；用 /workspace-topology reconcile 修声明"
    return [project.root], "在项目根解析不到：核对 sha 与仓名（仓名须是声明里的代码根 name，或本仓自己）"


STALE_SHA_RECOVERY = ("sha 因 rebase / squash 失效时：由人删掉任务状态文件里失效的 commits 条目，"
                      "在交互终端运行 .keel/bin/keel state accept 确认，再重新登记落地后的 sha")


def _repo_dir(project: Project, repo: str, sha: str, decl: tuple[str, dict[str, str]] | None) -> tuple[str, str] | str:
    """返回 (仓目录, 完整 sha)，解析不到返回提示；短 sha 展开后才能比较是否同一提交。"""
    dirs, hint = _repo_dirs(project, repo, decl)
    for d in dirs:
        if os.path.isdir(d):
            p = _git(d, "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}")
            if p.returncode == 0:
                return d, p.stdout.strip()
    return hint


def is_test_path(path: str) -> bool:
    *dirs, base = path.split("/")
    return any(d in TEST_DIRS for d in dirs) or any(fnmatch.fnmatchcase(base, p) for p in TEST_PATH_PATTERNS)


def _is_ancestor(d: str, a: str, b: str) -> bool:
    p = _git(d, "merge-base", "--is-ancestor", a, b)
    if p.returncode > 1:
        raise KeelError(f"git merge-base 失败：{p.stderr.strip()}", 1)
    return p.returncode == 0


def _latest(d: str, shas: list[str]) -> str:
    """拓扑上最晚的那个（其余都是它的祖先），不看登记顺序；分叉时退回最后登记的。"""
    for s in shas:
        if all(o == s or _is_ancestor(d, o, s) for o in shas):
            return s
    return shas[-1]


def _names(p: subprocess.CompletedProcess[str]) -> list[str]:
    return [n for n in p.stdout.split("\0") if n]


def _main_name(project: Project, repo: str, d: str) -> str | None:
    """代码仓的主分支名：先看项目配置，再按仓推断；代码就在本仓时即项目的主分支。"""
    if name := (project.config().get("code_main") or {}).get(repo):
        return str(name)
    return store.main_branch(project) if _code_repo(project, d) is None else _default_main(Project(d))


def _only_from_main(d: str, tlast: str, c: str, shas: list[str], files: list[str], main: str | None) -> bool:
    """这些测试文件的变化全是合并主分支带来的，合并时也没有人工改动。拿不准的一律当作不是。"""
    mains = store.main_refs(Project(d), main or "")
    if not mains or any(_is_ancestor(d, c, m) for m in mains):
        return False
    for e in dict.fromkeys(shas):
        if not _is_ancestor(d, c, e):
            continue
        span = [f"{tlast}..{e}", "--not", *mains]
        own = _git(d, "--literal-pathspecs", "log", "--no-merges", "--format=%H", *span, "--", *files)
        merges = _git(d, "rev-list", "--merges", "--parents", *span)
        if own.returncode or merges.returncode or own.stdout.strip():
            return False
        for line in merges.stdout.splitlines():
            m, *parents = line.split()
            if len(parents) > 2:  # git 不重做多亲合并，看不出有没有人工改动
                return False
            p = _git(d, "--literal-pathspecs", "show", "--remerge-diff", "--no-ext-diff", "--no-textconv", "--format=", m, "--", *files)
            if p.returncode or p.stdout.strip():
                return False
    return True


def precheck(repo_dir: str, tests: list[str], codes: list[str], main: str | None = None) -> list[str]:
    """一个仓内的顺序与冻结：测试先于代码，之后没改过测试。提交须是完整 sha。"""
    errs: list[str] = []
    tfiles: dict[str, list[str]] = {}
    for t in tests:
        p = _git(repo_dir, "diff-tree", "--no-ext-diff", "--no-textconv", "--root", "--no-commit-id",
                 "--name-only", "-r", "-z", t)
        if p.returncode != 0:
            errs.append(f"读不到测试提交 {t} 的文件：{p.stderr.strip()}")
            continue
        tfiles[t] = [n for n in _names(p) if is_test_path(n)]
        if not tfiles[t]:
            errs.append(f"测试提交 {t} 里没有识别出测试文件（按路径规则）")
    for c in codes:
        before = [t for t in tests if t != c and _is_ancestor(repo_dir, t, c)]
        if not before:
            errs.append(f"代码提交 {c} 之前没有测试提交（是否压缩合并了？）")
            continue
        # 冻结：C 之前各测试提交的测试文件，从其中拓扑最晚的那个起，到 C 及 C 之后登记的每个提交都不得再改；
        # 不只比最后一个：代码提交分叉时没有唯一的最后，结果会随登记顺序变。后一个测试提交可改前一个的，前提是两者之间没有代码提交
        files = sorted({f for t in before for f in tfiles.get(t, [])})
        if not files:
            continue
        tlast = _latest(repo_dir, before)
        changed: set[str] = set()
        for e in dict.fromkeys(tests + codes):
            if _is_ancestor(repo_dir, c, e):
                p = _git(repo_dir, "--literal-pathspecs", "diff", "--no-ext-diff", "--no-textconv", "--name-only", "-z",
                         tlast, e, "--", *files)
                changed.update(_names(p) if p.returncode == 0 else [p.stderr.strip()])
        if changed and not _only_from_main(repo_dir, tlast, c, tests + codes, files, main):
            errs.append(f"测试提交 {tlast} 之后改了测试：{'、'.join(sorted(changed))}")
    return errs


def check(project: Project, task: dict[str, Any]) -> list[str]:
    if task.get("status") == "已完成" and task.get("review_profile") in ("guarded", "audit") and not task.get("ext_review_state"):
        return [f"{task['id']} 是 {task['review_profile']} 卡，没填 --ext-review-state：{schema.EXT_REVIEW_FIX}"]
    commits = task.get("commits") or []
    has_test = any(c.get("kind") == "test" for c in commits)
    move_done = task.get("review_profile") == "move" and task.get("status") == "已完成"
    exempt = task.get("review_profile") == "move" or task.get("exploration_mode") or str(task.get("test_exempt_reason") or "").strip()
    if not has_test and not exempt:
        return [f"{task['id']} 没有登记测试提交（kind=test）：先写测试做 Commit T，用 task commit … --kind test 登记；"
                "无可测行为时用 task set <id> --test-exempt-reason \"<原因>\" 登记免测理由"]
    if not commits:  # 免测且没登记提交：不碰 git；move 转已完成须有代码提交才能做纯移动检查
        return [f"{task['id']} move 卡没有登记代码提交"] if move_done else []
    errs: list[str] = []
    decl = declaration(project)
    groups: dict[str, tuple[str, list[str], list[str]]] = {}  # repo -> (目录, 测试提交, 代码提交)
    for c in commits:
        repo, sha = c["ref"].split("@", 1)
        r = _repo_dir(project, repo, sha, decl)
        if isinstance(r, str):
            errs.append(f"{c['ref']} {r}。{STALE_SHA_RECOVERY}")
            continue
        g = groups.setdefault(repo, (r[0], [], []))
        (g[1] if c.get("kind") == "test" else g[2]).append(r[1])
    if errs:
        return errs
    if has_test and not any(g[2] for g in groups.values()):
        return [f"{task['id']} 只登记了测试提交，没有代码提交：实现后做 Commit 1 并用 task commit 登记"]
    for repo, (d, tests, codes) in groups.items():
        if tests:  # 只有代码提交的仓（如配置仓）不查顺序与冻结
            errs += precheck(d, tests, codes, _main_name(project, repo, d))
    errs += _unmerged(project, groups)
    if has_test:
        rec = task.get("record")
        full = audit_path(project, rec) if rec else None
        if not full or not os.path.exists(full):
            errs.append("有测试提交但没有注错记录：先写 docs/devdocs/audit/<id>/ 并 --record")
    if move_done:
        if not any(codes for _, _, codes in groups.values()):
            errs.append("move 卡没有登记代码提交")
        for d, _, codes in groups.values():
            if not codes:
                continue
            _, glue = movecheck.run(d, f"{codes[0]}^..{codes[-1]}", [])
            logic = [f"{g.path}:{g.line} {g.sign} {g.text}" for g in glue if g.logic]
            if logic:
                errs.append("搬移夹带改逻辑的行（列出前 5 条）：改 --profile guarded 走 review_pending\n"
                            + "\n".join(logic[:5]))
    return errs


def requirement_branch(project: Project, repo: str) -> str:
    """该仓的需求代码分支：state/meta.json 的 code 登记的；没登记就是与需求分支同名的分支。"""
    req = project.requirement() or {}
    return str((req.get("code") or {}).get(repo) or req.get("branch"))


def _unmerged(project: Project, groups: dict[str, tuple[str, list[str], list[str]]]) -> list[str]:
    """本卡的测试 / 代码提交须在该仓的需求代码分支上，与仓库当前检出哪个分支无关。"""
    errs: list[str] = []
    listed = (project.requirement() or {}).get("code") or {}
    for repo, (d, tests, codes) in groups.items():
        branch = requirement_branch(project, repo)
        p = _git(d, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}^{{commit}}")
        if p.returncode != 0:
            why = "登记的是它，分支改过名就改回来" if repo in listed else f"没登记 {repo}，按需求分支同名查"
            errs.append(f"{repo} 里没有需求代码分支 {branch}：state/meta.json 的 code {why}；"
                        f"没有就在该仓建这个分支，把代码合进去")
            continue
        miss = [x[:12] for x in dict.fromkeys(tests + codes) if not _is_ancestor(d, x, p.stdout.strip())]
        if miss:
            errs.append(f"代码还没合入：{'、'.join(miss)} 不在 {repo} 的需求代码分支 {branch} 上。先合并进去（不要 squash）。"
                        # 工具分不清「还没合」与「已改写后落地」（两者旧 sha 都不在落地历史上），两条出路都列
                        f"若已 rebase / squash 后落地，{STALE_SHA_RECOVERY}")
    return errs


def _undone(d: str, tip: str, sha: str) -> bool:
    """tip 的历史里有 git revert 撤掉了 sha，而且那次撤销没有又被撤销。"""
    p = _git(d, "log", "--format=%H", "--fixed-strings", f"--grep=This reverts commit {sha}", tip)
    return any(not _undone(d, tip, r) for r in p.stdout.split())


def resolver(project: Project) -> Callable[[str], tuple[str, str] | None]:
    """把登记的 <仓>@<sha> 换成 (仓目录, 完整 sha)，长短 sha 才认得出是同一个提交；解析不到为 None。"""
    decl = declaration(project)

    def resolve(ref: str) -> tuple[str, str] | None:
        repo, rev = ref.split("@", 1)
        r = _repo_dir(project, repo, rev, decl)
        return None if isinstance(r, str) else r
    return resolve


def leftover(project: Project, gone: list[dict[str, Any]], takers: list[dict[str, Any]]) -> list[str]:
    """gone（不做了的卡）登记的提交还会随分支合入的：没撤掉，也没登记在 takers 里。"""
    resolve = resolver(project)
    kept = {resolve(c["ref"]) for t in takers for c in t.get("commits") or []}
    errs: list[str] = []
    for t in gone:
        left = []
        for c in t.get("commits") or []:
            if c.get("kind") == "test":  # 常是复用的旧测试；只留下测试没有实现，合入前跑测试就会变红
                continue
            found = resolve(c["ref"])
            if found is None or found in kept:  # 解析不到的没有合进来
                continue
            d, sha = found
            repo = c["ref"].split("@", 1)[0]
            on_main = [m for m in store.main_refs(Project(d), _main_name(project, repo, d) or "") if _is_ancestor(d, sha, m)]
            if on_main and _code_repo(project, d) is None:  # 同仓时本来就在主分支上，不是这个需求带来的
                continue
            branch = "refs/heads/" + requirement_branch(project, repo)
            here = _git(d, "rev-parse", "--verify", "--quiet", branch).returncode == 0 and _is_ancestor(d, sha, branch)
            newest = on_main[-1] if on_main and _is_ancestor(d, on_main[0], on_main[-1]) else next(iter(on_main), None)  # 本地落后就看远端
            tip = newest or (branch if here else None)  # 已经合进主分支的，撤没撤看主分支
            if tip and not _undone(d, tip, sha):
                left.append(f"{c['ref']}（{tip.split('/', 2)[2]}）")
        if left:
            errs.append(f"{t['id']} 不做了，但它的提交还在分支上，会跟着合入：{'、'.join(left)}。要这些代码，就做完并审查这张卡；"
                        f"不要，就用 git revert 撤掉；由别的没完成的卡接手，就用 task commit 登记到那张卡上随它审查")
    return errs


def unlanded(project: Project, cards: list[dict[str, Any]]) -> list[str]:
    """代码在别的仓时，cards 登记的提交须已进该仓的主分支。与文档仓同仓的不查：它们随需求分支一起合入。"""
    errs: list[str] = []
    decl = declaration(project)
    groups: dict[tuple[str, str], list[tuple[str, str]]] = {}  # (仓名, 目录) -> [(卡号, 完整 sha)]
    for t in cards:
        for c in t.get("commits") or []:
            repo, sha = c["ref"].split("@", 1)
            r = _repo_dir(project, repo, sha, decl)
            if isinstance(r, str):
                errs.append(f"{t['id']} 登记的 {c['ref']} {r}。{STALE_SHA_RECOVERY}")
            elif _code_repo(project, r[0]) is not None:
                groups.setdefault((repo, r[0]), []).append((t["id"], r[1]))
    for (repo, d), commits in groups.items():
        main = _main_name(project, repo, d)
        if main is None:
            errs.append(f"判断不出 {repo} 的主分支：用 .keel/bin/keel init --code-main {repo}=<分支> 登记，并提交 records/meta.json")
            continue
        p = _git(d, "rev-parse", "--verify", "--quiet", f"refs/heads/{main}^{{commit}}")
        if p.returncode != 0:
            errs.append(f"{repo} 里没有本地主分支 {main}：在 {d} 里跑 git fetch origin {main}:{main} 取下来；"
                        f"主分支名不对就用 .keel/bin/keel init --code-main {repo}=<分支> 改")
            continue
        miss = [f"{tid} 的 {sha[:12]}" for tid, sha in commits if not _is_ancestor(d, sha, p.stdout.strip())]
        if miss:
            errs.append(f"{'、'.join(miss)} 不在 {repo} 的本地主分支 {main} 上：先把需求代码分支合进去（不要 squash）；"
                        f"已在远端合入的，在 {d} 里更新本地 {main}。若已 rebase / squash 后落地，{STALE_SHA_RECOVERY}")
    return errs
