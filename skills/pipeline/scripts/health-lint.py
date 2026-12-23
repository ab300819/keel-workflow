#!/usr/bin/env python3
"""health-lint —— health scope lint rule 的可执行实现（v1，11/13 条）。

零依赖，仅 stdlib。判定以本脚本为准；rule 清单、用法与处置见同级 ../references/health-lint-implementation.md，
该文档不复述算法。⚠️ 条数改了这里、argparse description、该文档 Rule 集表三处必须同改
（已漂移过一次，见 audits/2026-06-12-skill-ssot-audit.md A4）。

project scope（--target）：health/dead-link · id/unknown-prefix
         layout/unknown-path · layout/unregistered-split · layout/size-cap
skill 库 scope（--skills-dir，扫描对象是 **skill 库本身**，⛔ 不与 project scope 混用同一
target）：flag/dangling-reference · skill/dead-link · skill/name-mismatch · skill/size-cap ·
skill/retired-term · skill/spec-version-sync
v1 未实现（如实报 not_implemented，⛔ 不要当成 pass）：
         design/adr-only-revision（需 git diff 行范围 × heading map）
         submodule/pointer-drift（仅 shell 拓扑）

v1 不含：--apply / 自动修复。baseline 见 --baseline-init / --since-baseline。

退出码：0 无违规 / 1 仅 warning / 2 有 blocker / 3 lint 自身错误
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "scripts"))
from keellib.gates import SIZE_BLOCK  # noqa: E402
from keellib.layout import indexed, load_layout, match  # noqa: E402

WHITELIST = ["T-RF", "Journey", "ADR", "BUG", "CON", "E2E", "INS", "AC", "US", "REQ", "IT", "UT", "F", "T"]
ID_RE = re.compile(r"(?<![\w-])(" + "|".join(WHITELIST) + r")-(\d+)([a-z]?)(?![\w-])")
RANGE_RE = re.compile(r"(?<![\w-])(" + "|".join(WHITELIST) + r")-(\d+)~(?:(?:" + "|".join(WHITELIST) + r")-)?(\d+)(?![\w-])")
PREFIX_RE = re.compile(r"(?<![\w-])([A-Z][A-Za-z0-9]{0,5})-\d{1,4}[a-z]?(?![\w-])")
PREFIX_SKIP = set(WHITELIST) | {"M", "FR", "NFR"}

DEF_HEADING = re.compile(r"^#{1,4}\s+(" + "|".join(WHITELIST) + r")-(\d+)([a-z]?)\b")
DEF_TABLE = re.compile(r"^\|\s*[*`]{0,3}(" + "|".join(WHITELIST) + r")-(\d+)([a-z]?)[*`]{0,3}(?:\s+[^\w|]*)?\s*\|")
DEF_LIST = re.compile(r"^\s*[-*]\s+\*{0,2}(" + "|".join(WHITELIST) + r")-(\d+)([a-z]?)\b")
KEY_RE = re.compile(r"^(.+)-(\d+)([a-z]?)$")


def key_parts(k):
    """归一化键 → (类型, 数字)。字母后缀参与身份、不参与数值上界。"""
    m = KEY_RE.match(k)
    return m.group(1), int(m.group(2))


URLPATH_RE = re.compile(r"https?://\S+|`[^`]*/[^`]*`")


def strip_code_blocks(lines):
    """返回与 lines 等长的 mask：True = 该行在围栏内（含围栏行），扫描时跳过。

    围栏按 CommonMark：0–3 个前导空格，起始为 ≥3 个反引号或波浪线；仅当同字符、不短于起始、其后无其他内容的行才结束。"""
    mask, fence = [], None
    for ln in lines:
        m = re.match(r" {0,3}(`{3,}|~{3,})(.*)$", ln)
        if fence is None:
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                fence = m.group(1)
            mask.append(m is not None and fence is not None)
        else:
            mask.append(True)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
    return mask


def collect_files(devdocs):
    """喂编号定义索引的文件集。含 archive/：已归档的编号仍算已定义，
    否则活跃文档引用它们会全部误报 dead-link。archive/ 自身的违规由
    scan_project() 跳过不报。"""
    out = []
    for root, _dirs, files in os.walk(devdocs):
        for f in sorted(files):
            if f.endswith(".md") and f not in (".realign-plan.md", ".health-report.md"):
                out.append(os.path.join(root, f))
    return sorted(out)


NEXT_ID_PREFIX_RE = re.compile(r"[A-Z][A-Za-z0-9]*$")


def next_ids(files, prefixes):
    """各前缀的 (最大号, 下一个号)；从未出现则 (0, 1)。续编号的唯一配方。

    手写 grep 的两个陷阱，本函数都避开：
    - 前缀字面包含：`UT-001` / `IT-001` 内含 `T-001`，`AC-001` 内含 `C-001`，
      裸 grep 会产出幻影编号 → 必须整词（前后不是 `\\w` 或 `-`）。
    - 字典序 ≠ 数值序：`sort | tail -1` 会判 `T-9 > T-106` → 数值比较。
    前后单边界写法（`(^|[^[:alnum:]_])T-[0-9]+(...)`）会消耗边界字符，
    `T-01,T-02,T-03` 漏掉 `T-02`，也不可用。围栏代码块内不算；`[a-z]?` 后缀不参与数值。
    """
    pats = {p: re.compile(r"(?<![\w-])" + re.escape(p) + r"-(\d+)[a-z]?(?![\w-])") for p in prefixes}
    top = {p: 0 for p in prefixes}
    for fp in files:
        with open(fp, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
        for ln, skip in zip(lines, strip_code_blocks(lines)):
            if skip:
                continue
            for p, pat in pats.items():
                for m in pat.finditer(ln):
                    top[p] = max(top[p], int(m.group(1)))
    return {p: (n, n + 1) for p, n in top.items()}


# 产物文件名 → realign.md 常量名（docs/devdocs/ 顶层，不进 archive/ state/）
DRIFT_ARTIFACTS = [
    (re.compile(r"01-requirements.*\.md$"), "req"),
    (re.compile(r"02-system-design.*\.md$"), "design"),
    (re.compile(r"03-test-.*\.md$"), "test"),
    (re.compile(r"04-dev-tasks.*\.md$"), "tasks"),
    (re.compile(r"05-insights\.md$"), "ins"),
    (re.compile(r"00-baseline\.md$"), "baseline"),
    (re.compile(r"backlog\.md$"), "backlog"),
]
_CONST_RE = re.compile(r"\*\*`(\w+)\.v(\d+)`\*\*")


def _fm_scalar(fm, key):
    """frontmatter 顶层标量的完整值：去行尾 YAML 注释与两侧引号、空白；无该键返回 None。"""
    m = re.search(rf"^{key}:[ \t]*(.*)$", fm, re.M)
    if m is None:
        return None
    return re.sub(r"(^|\s)#.*$", "", m.group(1)).strip().strip("\"'").strip()


_VER_RE = re.compile(r"(\w+)\.v(\d+)$")
# 产物出处：模板正文与 keellib 字符串里的 `spec_version: name.vN`（不要求行首，容忍前后引号）
_SPEC_SRC_RE = re.compile(r"spec_version:\s*[\"']?([\w-]+)\.v(\d+)")


def load_constants(skills_dir):
    """各 references/**/realign.md 里 **`name.vN`** → {name: N}。"""
    out = {}
    for base, _d, fs in os.walk(skills_dir):
        if "references" in base.split(os.sep) and "realign.md" in fs:
            with open(os.path.join(base, "realign.md"), encoding="utf-8") as fh:
                for m in _CONST_RE.finditer(fh.read()):
                    out[m.group(1)] = int(m.group(2))
    return out


def _frontmatter(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        t = fh.read()
    m = re.match(r"---\n(.*?)\n---", t, re.S)
    return m.group(1) if m else ""


def drift_report(root, skills_dir):
    """spec_version 四态：current / drift / legacy（无字段）/ ahead（项目版本高于常量）。"""
    consts = load_constants(skills_dir)
    devdocs = os.path.join(root, "docs", "devdocs")
    arts = []
    cands = []  # (相对 devdocs 的路径, 常量名, 无版本字段是否跳过)
    for f in sorted(os.listdir(devdocs)) if os.path.isdir(devdocs) else []:
        for pat, name in DRIFT_ARTIFACTS:
            if pat.match(f):
                cands.append((f, name, False))
                break
    bdir = os.path.join(devdocs, "backlog")
    for f in sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []:
        if f.endswith(".md"):  # 旧版分册；详情页无版本字段，不是台账产物
            cands.append((f"backlog/{f}", "backlog", True))
    for f, name, skip_bare in cands:
        if name not in consts:
            continue
        act = _fm_scalar(_frontmatter(os.path.join(devdocs, f)), "spec_version")
        if act is None and skip_bare:
            continue
        exp = f"{name}.v{consts[name]}"
        vm = _VER_RE.match(act) if act else None
        if vm is None or vm.group(1) != name:
            st = "legacy"  # 无字段、无法解析或前缀不同
        elif int(vm.group(2)) == consts[name]:
            st = "current"
        elif int(vm.group(2)) > consts[name]:
            st = "ahead"
        else:
            st = "drift"
        arts.append({"file": f"docs/devdocs/{f}", "expected": exp, "actual": act, "state": st})
    counts = {k: sum(a["state"] == k for a in arts) for k in ("current", "drift", "legacy", "ahead")}
    den = counts["current"] + counts["drift"] + counts["legacy"]
    score = counts["current"] / den if den else (None if counts["ahead"] else 1.0)
    rep = {"artifacts": arts, "counts": counts, "drift_score": score}
    ci = os.path.join(root, "docs", "codebase-insight.md")
    if os.path.isfile(ci):  # 独立机制，只比 schema_version，不计入 counts
        act = _fm_scalar(_frontmatter(ci), "schema_version")
        exp = None  # 真源：retrofit 的 codebase-insight.md 模板；读不到记 null，不回退
        spec = os.path.join(skills_dir, "retrofit", "references", "codebase-insight.md")
        if os.path.isfile(spec):
            with open(spec, encoding="utf-8") as fh:
                em = re.search(r"^schema_version:\s*[\"']([^\"']+)[\"']", fh.read(), re.M)
            exp = em.group(1) if em else None
        rep["codebase_insight"] = {"file": "docs/codebase-insight.md", "expected": exp,
                                   "actual": act,
                                   "state": "legacy" if act is None else ("current" if act == exp else "drift")}
    return rep


def _yq(v):
    return "null" if v is None else json.dumps(v, ensure_ascii=False)  # JSON 双引号串是合法 YAML


def drift_yaml(rep):
    out = ["artifacts:" if rep["artifacts"] else "artifacts: []"]
    for a in rep["artifacts"]:
        out += [f"  - file: {_yq(a['file'])}", f"    expected: {_yq(a['expected'])}",
                f"    actual: {_yq(a['actual'])}", f"    state: {_yq(a['state'])}"]
    c = rep["counts"]
    out.append("counts: {" + ", ".join(f"{k}: {c[k]}" for k in c) + "}")
    out.append(f"drift_score: {'null' if rep['drift_score'] is None else repr(rep['drift_score'])}")  # 不舍入，展示方自取
    ci = rep.get("codebase_insight")
    if ci:
        out += ["codebase_insight:", f"  file: {_yq(ci['file'])}", f"  expected: {_yq(ci['expected'])}",
                f"  actual: {_yq(ci['actual'])}", f"  state: {_yq(ci['state'])}"]
    return "\n".join(out) + "\n"


def collect_all(devdocs):
    """layout 规则的扫描面：devdocs 下**全部文件**，⛔ 不过滤扩展名。

    跳过顶层 archive/（历史归档不是活跃布局，报它是噪音）——collect_files()
    不跳，因为归档编号要进定义索引；本函数也不过滤扩展名，含 .yaml / .txt / 无扩展名；
    另外 collect_files() 还按文件名排除 .realign-plan.md / .health-report.md，
    本函数不排除。

    ⛔ 与 collect_files() 分开：后者喂编号定义索引，塞进 .yaml/.txt 会改变
    health/dead-link 行为（见 commit 35a4da8 修的那类误报）。
    """
    out = []
    for root, dirs, files in os.walk(devdocs):
        if root == devdocs:
            dirs[:] = [d for d in dirs if d != "archive"]
        for f in sorted(files):
            out.append(os.path.join(root, f))
    return sorted(out)


def changed_set(root):
    """--changed-only 的变更集，返回 realpath 集合（调用方也须按 realpath 比对）。

    ⛔ 任何失败一律抛异常 —— 调用方必须 exit 3。这三条红线是同一个失效模式
    （静默全漏扫 + exit 0）的三个方向，⛔ 补其一时必须回头查另两个：
      1. git 调用失败 ⇒ 不得当成「没有变更」
      2. git 输出是**仓根**相对路径，不是 root 相对 —— root 为子目录时直接
         join(root, x) 会全部对不上，集合成空
      3. `diff --name-only` **不含未跟踪文件** —— 新建的文档会整份漏扫
    """
    def git(*a):
        out = subprocess.run(["git", "-C", root, *a], capture_output=True, text=True, timeout=10)
        if out.returncode != 0:
            raise RuntimeError(out.stderr.strip() or f"git {' '.join(a)} exit {out.returncode}")
        return out.stdout.splitlines()   # ⛔ 不用 split()：文件名可能含空格
    top = git("rev-parse", "--show-toplevel")[0]
    # ⛔ ls-files 默认输出**相对 CWD**，与 diff 的仓根相对不同基准 —— 必须 --full-name
    names = git("diff", "--name-only", "HEAD") + git("ls-files", "--others", "--exclude-standard", "--full-name")
    return {os.path.realpath(os.path.join(top, x)) for x in names}


def find(rule, sev, file, line, msg, actual=None, threshold=None, ctx=None, fix="manual_decision", auto=False):
    return dict(rule_id=rule, severity=sev, file=file, line=line, actual=actual,
                threshold=threshold, message=msg, context=ctx, fix_suggestion=fix, auto_fixable=auto)


DISABLE = "health-lint-disable-line flag/dangling-reference"
FLAGREF_RE = re.compile(r"/([a-z][a-z0-9-]{2,})\s+(--[a-z][a-z-]*)")


def scan_skill_flags(skills_dir):
    """flag/dangling-reference：skill 互相引用的 `--flag` 在目标 skill 目录里是否存在。

    根因参见 audits/2026-09-11-devdocs-flow-backlog.md §4.1：子指令没有解析器，
    生产方删了 flag、消费方不知道，静默通过。

    ⚠️ 已知盲区：判据是「flag 在目标 skill 目录内能否搜到」，所以**skill 引用自己的
    flag 必然自证通过** —— `verify/SKILL.md` 里写 `/verify --foo` 抓不到。
    实测出的 6 处漂移全是跨 skill 的（消费方与生产方不同目录），故 v1 接受该盲区。
    """
    names = {d.name for d in os.scandir(skills_dir) if d.is_dir()}
    owned = {}  # skill -> 该目录下全部文本（用于判 flag 是否存在）
    degraded = set()  # 目录内有 .md 读失败 → 内容不全，⛔ 不得据此判 flag 不存在
    fs = []
    for root, dirs, files in os.walk(skills_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fn in sorted(files):
            if not fn.endswith(".md"):
                continue
            path = os.path.join(root, fn)
            try:
                lines = open(path, encoding="utf-8", errors="replace").read().split("\n")
            except OSError:
                continue
            mask = strip_code_blocks(lines)
            for i, ln in enumerate(lines):
                if mask[i] or DISABLE in ln:
                    continue
                for m in FLAGREF_RE.finditer(ln):
                    target, flag = m.group(1), m.group(2)
                    if target not in names:
                        continue
                    if target not in owned:
                        buf = []
                        for r2, _d2, f2 in os.walk(os.path.join(skills_dir, target)):
                            for n2 in f2:
                                if n2.endswith(".md"):
                                    try:
                                        buf.append(open(os.path.join(r2, n2), encoding="utf-8", errors="replace").read())
                                    except OSError as e:
                                        # ⛔ 不得静默：内容读不全会让「搜不到 flag」变成误报
                                        print(f"lint error: {os.path.join(r2, n2)}: {e}", file=sys.stderr)
                                        degraded.add(target)
                        owned[target] = "\n".join(buf)
                    if target in degraded:
                        continue          # 内容不全，判不了，⛔ 宁可漏报不误报
                    if flag not in owned[target]:
                        fs.append(find("flag/dangling-reference", "warning",
                                       os.path.relpath(path, skills_dir), i + 1,
                                       f"/{target} {flag} —— 目标 skill 目录内搜不到该 flag",
                                       ctx=ln.strip()[:120],
                                       fix=f"改为 /{target} 的真实入口；若为反例请加 <!-- {DISABLE} -->"))
    return fs


def emit(findings):
    """Finding 输出 schema。"""
    for f in findings:
        print(f"- rule_id: {f['rule_id']}")
        for k in ("severity", "file", "line", "actual", "threshold", "message", "context", "fix_suggestion", "auto_fixable"):
            v = f[k]
            if v is None:
                print(f"  {k}: null")
            elif k in ("message", "context"):
                print(f"  {k}: " + json.dumps(str(v).replace("\n", " "), ensure_ascii=False))
            elif isinstance(v, bool):
                print(f"  {k}: {str(v).lower()}")
            else:
                print(f"  {k}: {v}")


SKILL_LINE_CAP = 500
SKILL_BODY_BYTES_CAP = 24000  # 部分客户端只加载 SKILL.md 正文前 24000 字节
REL_LINK_RE = re.compile(r"\]\((\.{1,2}/[^)\s]*)\)")
# 已删除机制的说法。⛔ 只收「仓内已无任何出现」的词——还留着墓碑说明的（如 @satisfies）不收，
# 否则要给每处墓碑加豁免。删一个机制时把它的专有词加进来，防止被后续改动写回去。
RETIRED_TERMS = [
    (r"devdocs_frontmatter|initialized_at", "agent-memory 的 devdocs frontmatter 写入已删除"),
    (r"backlog_candidates", "backlog 候选输出接口已删除，入池只走显式 keel backlog park"),
    (r"harness_depth", "pipeline 回报字段已改名 feature_mode"),
    (r"postcheck_pending", "该标签已删除；暂缓追溯校验用 skip_trace_reason"),
    (r"scope=prd-mapping", "realign 的 prd-mapping scope 已删除"),
    (r"layer3-only", "system-design realign 的取值是 layer3"),
    (r"patch_id|(?<![a-z_])review_state", "任务台账已无该字段，见 constraints.md § 任务台账协议"),
    (r"用户故事", "需求中间层已改为需求条目 REQ，见 requirements 模板 §3"),
    (r"作为 ?<角色>", "用户故事句式已退役，需求写成一句话，动机写在 F"),
    (r"prd-brainstorm|prd-parser|--from-prd|docs/prd/|(?<![\w/-])/prd(?![\w-])", "prd 已并入 requirements"),
    (r"devdocs-state|00-context|(?<![A-Za-z-])onboard(?![A-Za-z-])", "onboard 已并入 agent-memory；旧上下文产物已删除，进度看台账"),
    (r"state/(total-size-cap|line-length-cap|forbidden-content|max-id-stale)", "该组规则已随旧状态文件删除"),
    (r"(?<![\w/-])/feature(?![\w-])|\.\./feature/|skill: feature", "已并入 pipeline 的功能流程"),
    (r"testing-guide|doc-organization|code-quality", "已并入或改名为 standards（代码 / 测试 / 技术文档规范）"),
    (r"\[新增\]|\[现状\]", "constraints 的两类标记已删除"),
]
RETIRED_RE = [(re.compile(p), why) for p, why in RETIRED_TERMS]


def scan_skill_repo(skills_dir):
    """skill 库自检 5 条 —— AGENTS.md 已声明但此前零人执行的约束。

    skill/size-cap      SKILL.md ≤ 500 行（AGENTS.md 硬约束）；正文 ≤ 24000 字节（warning）
    skill/name-mismatch 目录名 ≡ frontmatter name（安装按 name 复制整个目录）
    skill/dead-link     仓内相对链接目标存在
    skill/retired-term  已删除机制的说法没有被写回来（词表见 RETIRED_TERMS）
    skill/spec-version-sync 模板与 keellib 里写出的 spec_version 与 realign.md 常量一致
    """
    fs = []
    for d in sorted(os.scandir(skills_dir), key=lambda e: e.name):
        # shared/ 是共享资源目录（constraints.md 等），不是 skill
        if not d.is_dir() or d.name.startswith(".") or d.name == "shared":
            continue
        sk = os.path.join(d.path, "SKILL.md")
        if not os.path.isfile(sk):
            fs.append(find("skill/name-mismatch", "blocker", d.name, None,
                           f"目录 {d.name}/ 没有 SKILL.md", fix="补 SKILL.md 或删除空目录"))
            continue
        text = open(sk, encoding="utf-8", errors="replace").read()
        lines = text.splitlines()
        n = len(lines)
        if n > SKILL_LINE_CAP:
            fs.append(find("skill/size-cap", "blocker", f"{d.name}/SKILL.md", None,
                           f"{n} 行 > {SKILL_LINE_CAP}（AGENTS.md 硬约束）", n, SKILL_LINE_CAP,
                           fix="把细节下沉到 references/"))
        body = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S)
        nb = len(body.encode("utf-8"))
        if nb > SKILL_BODY_BYTES_CAP:
            fs.append(find("skill/size-cap", "warning", f"{d.name}/SKILL.md", None,
                           f"正文 {nb} 字节 > {SKILL_BODY_BYTES_CAP}（部分客户端只加载正文前 24000 字节）",
                           nb, SKILL_BODY_BYTES_CAP, fix="把细节下沉到 references/"))
        name = next((ln[5:].strip() for ln in lines[:20] if ln.startswith("name:")), None)
        if name != d.name:
            fs.append(find("skill/name-mismatch", "blocker", f"{d.name}/SKILL.md", None,
                           f"目录名 {d.name!r} != frontmatter name {name!r}；"
                           f"安装按 name 复制整个目录，跨 skill 相对引用依赖该约定",
                           fix="改 frontmatter name 或重命名目录（两者须一致）"))

    # dead-link：⛔ 只查真实相对链接（./ 或 ../ 开头），⛔ 不用裸正则一刀切。
    #
    # ⛔ **跳过 templates/** —— 模板会被复制进用户项目，其中的相对路径是按
    # **产物落点**算的，不是仓内路径。实测：prd/templates 的
    # `../../codebase-insight.md` 在仓内不存在，但模板落到用户项目
    # `docs/prd/requirements/index.md` 后正好解析到 `docs/codebase-insight.md`，
    # 完全正确。按仓内文件系统校验模板 = 必然误报。
    # 这是 repo-governance 1.2 明确警告过的那一类。
    for root, dirs, files in os.walk(skills_dir):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x != "fixtures"]  # 测试夹具是迁移输入，故意保留旧说法
        for fn in sorted(f for f in files if f.endswith(".md")):
            path = os.path.join(root, fn)
            for i, ln in enumerate(open(path, encoding="utf-8", errors="replace").read().split("\n")):
                if "health-lint-disable-line skill/retired-term" in ln:
                    continue
                for rx, why in RETIRED_RE:
                    m = rx.search(ln)
                    if m:
                        fs.append(find("skill/retired-term", "warning",
                                       os.path.relpath(path, skills_dir), i + 1,
                                       f"已删除的说法 {m.group(0)!r}：{why}", ctx=ln.strip()[:100],
                                       fix="删掉这句或改成现役说法"))
    for root, dirs, files in os.walk(skills_dir):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x != "templates"]
        for fn in sorted(f for f in files if f.endswith(".md")):
            path = os.path.join(root, fn)
            lines = open(path, encoding="utf-8", errors="replace").read().split("\n")
            mask = strip_code_blocks(lines)
            for i, ln in enumerate(lines):
                if mask[i] or "health-lint-disable-line skill/dead-link" in ln:
                    continue
                for m in REL_LINK_RE.finditer(ln):
                    tgt = m.group(1).split("#")[0]
                    if not tgt or os.path.exists(os.path.join(root, tgt)):
                        continue
                    fs.append(find("skill/dead-link", "warning",
                                   os.path.relpath(path, skills_dir), i + 1,
                                   f"相对链接目标不存在：{tgt}", ctx=ln.strip()[:100],
                                   fix="修正路径；若为示例请加 <!-- health-lint-disable-line skill/dead-link -->"))
    consts = load_constants(skills_dir)
    for root, dirs, files in os.walk(skills_dir):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("fixtures", "tests")]
        parts = os.path.relpath(root, skills_dir).split(os.sep)
        for fn in sorted(files):
            if not ((fn.endswith(".md") and "templates" in parts) or (fn.endswith(".py") and parts[-1] == "keellib")):
                continue
            path = os.path.join(root, fn)
            for i, ln in enumerate(open(path, encoding="utf-8", errors="replace").read().split("\n")):
                for m in _SPEC_SRC_RE.finditer(ln):
                    name, ver = m.group(1), int(m.group(2))
                    if name in consts and ver != consts[name]:
                        fs.append(find("skill/spec-version-sync", "blocker", os.path.relpath(path, skills_dir), i + 1,
                                       f"{name}.v{ver} 与 realign.md 当前常量 {name}.v{consts[name]} 不一致",
                                       ver, consts[name], ctx=ln.strip()[:100],
                                       fix=f"产物出处改成 {name}.v{consts[name]}，或先在 realign.md 升常量"))
    return fs


ELEM_QUOTED = re.compile(r'^"[^"]*"$')
ELEM_BARE = re.compile(r"^[A-Za-z0-9_-]+$")
BASELINE_REL = os.path.join(".claude", "rules", ".health-baseline.yml")
BASELINE_SCHEMA = "health-baseline.v1"


def _git(root, *a):
    try:
        r = subprocess.run(["git", "-C", root, *a], capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def write_baseline(root, findings):
    """按规格「Baseline 文件」的结构写盘。⛔ 只记 delta 规则用得到的字段。"""
    dl = sorted({f["message"].split(" ")[0] for f in findings if f["rule_id"] == "health/dead-link"})
    px = sorted({f["message"].split("：")[0].replace("未知前缀 ", "")
                 for f in findings if f["rule_id"] == "id/unknown-prefix"})
    path = os.path.join(root, BASELINE_REL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import datetime
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(f"schema: {BASELINE_SCHEMA}\n")
        fh.write(f"generated_at: {datetime.datetime.now().astimezone().isoformat()}\n")
        fh.write(f"source_git_commit: {_git(root, 'rev-parse', 'HEAD') or 'unknown'}\n")
        fh.write("baseline_findings:\n")
        fh.write("  health/dead-link:\n")
        fh.write(f"    count: {len(dl)}\n")
        fh.write("    refs: [" + ", ".join(f'"{x}"' for x in dl) + "]\n")
        fh.write("  id/unknown-prefix:\n")
        fh.write("    prefixes: [" + ", ".join(px) + "]\n")
        fh.write("notes: |\n  首次扫描快照；新增违规以此为基线计算 delta。\n"
                 "  ⛔ 本文件只是本机噪声抑制，不是语义审批；推荐 gitignore。\n")
    return path


def read_baseline(root):
    """⛔ 不是通用 YAML 解析器——只读本脚本自己写的固定结构。

    手改后格式不符会报 health/baseline-corrupt，这是有意的：baseline 是机器快照，
    不是给人编辑的配置。
    """
    path = os.path.join(root, BASELINE_REL)
    if not os.path.isfile(path):
        return None, "health/baseline-missing"
    try:
        txt = open(path, encoding="utf-8").read()
        if not re.match(r"^schema:\s*" + re.escape(BASELINE_SCHEMA) + r"\s*$", txt.split("\n")[0]):
            return None, "health/baseline-corrupt"
        def lst(key, quoted=True):
            m = re.search(r"^\s+" + re.escape(key) + r":\s*\[(.*?)\]\s*$", txt, re.M)
            if not m:
                raise ValueError(f"缺字段或列表未闭合：{key}")
            body = m.group(1).strip()
            if not body:
                return set()
            # ⛔ 逐元素比对写入器的形状：`["a", "b"]`（引号）/ `[D, X]`（裸词）。
            # 只验方括号闭合不够——`["AC-001]` 也能过，strip('"') 会把它洗成合法值，
            # 于是坏掉的 baseline 静默压制掉真实违规。
            rx = ELEM_QUOTED if quoted else ELEM_BARE
            parts = [x.strip() for x in body.split(",")]
            for x in parts:
                if not rx.match(x):
                    raise ValueError(f"元素格式不符：{key} → {x}")
            return {x.strip('"') for x in parts}
        # 旧版快照多出的状态文件两段（体积、行号列表）忽略，⛔ 不判 corrupt
        return {"dead": lst("refs"), "prefixes": lst("prefixes", quoted=False)}, None
    except Exception:
        return None, "health/baseline-corrupt"


def apply_baseline(findings, bl):
    """按规格「Delta 计算规则」过滤。⛔ 规格未定义 delta 的 rule 一律不过滤。"""
    out = []
    for f in findings:
        r = f["rule_id"]
        if r == "health/dead-link":
            if f["message"].split(" ")[0] in bl["dead"]:
                continue
        elif r == "id/unknown-prefix":
            if f["message"].split("：")[0].replace("未知前缀 ", "") in bl["prefixes"]:
                continue
        out.append(f)
    return out


# 四类双形态资源的集中文件 → 超阈值建议转资源目录（devdocs-layout.md「双形态存储」）
DUAL_FORM_CENTRAL = {
    "05-bugfix-log.md": "bugs/BUG-<N>.md",
    "05-insights.md": "insights/INS-<N>.md",
    "backlog.md": "backlog/<slug>.md",
    "02-system-design.md": None,        # ADR 的集中形态是它的 ADR 节，⛔ 整文件不等于 ADR
}


def scan_layout(root, devdocs, layout_rows):
    """layout/* 三条规则。全部 warning，⛔ 无 blocker。"""
    findings = []
    for path in collect_all(devdocs):
        rel_dd = os.path.relpath(path, devdocs)
        rel = os.path.relpath(path, root)
        row = match(layout_rows, rel_dd)
        if row is None:
            findings.append(find(
                "layout/unknown-path", "warning", rel, None,
                f"{rel_dd} 不在布局清单中 —— 待分类，⛔ 非「非法」",
                fix="在 skills/shared/devdocs-layout.md 登记该路径模式；"
                    "若属临时产物则移出 docs/devdocs/"))
        elif row.parent is not None:        # 与 keel K6 同一条判据：取第一条匹配行
            ppath = os.path.join(devdocs, row.parent)
            try:
                ptext = open(ppath, encoding="utf-8", errors="replace").read()
            except OSError:
                ptext = None                # 主文件不存在是另一类问题，⛔ 不在本规则报
            if ptext is not None and not indexed(ptext, rel_dd):
                findings.append(find(
                    "layout/unregistered-split", "warning", rel, None,
                    f"分册 {os.path.basename(rel_dd)} 未在主文件 {row.parent} 正文出现",
                    ctx=f"parent: {row.parent}",
                    fix=f"在 {row.parent} 的分册目录里加一行指向本文件；"
                        "⛔ 本规则只保证可发现性下限，不校验链接目标"))
        if rel_dd.endswith(".md"):
            try:
                size = os.path.getsize(path)
            except OSError:
                size = 0
            if size > SIZE_BLOCK:
                target = DUAL_FORM_CENTRAL.get(rel_dd)
                if target:
                    sug = f"建议转资源目录 {target} + 索引；⛔ 转换是内容迁移，需用户确认后手动执行"
                else:
                    sug = ("历史内容 → 请 sync 归档；活跃内容 → 该 skill 的拆分规则；"
                           "⛔ 本 scope 不减量")
                findings.append(find(
                    "layout/size-cap", "warning", rel, None,
                    f"{rel_dd} 已 {size} bytes（拦截线 {SIZE_BLOCK}）",
                    actual=size, threshold=SIZE_BLOCK, fix=sug))
    return findings


def scan_project(root, files=None, ref_only=None):
    """project scope 的 2 条 rule（health/dead-link、id/unknown-prefix）。files=None 时自行遍历 docs/devdocs/。

    ⛔ ref_only 只收窄「报告哪些文件的引用」，定义索引恒取 files 全量——
    增量扫描若同时缩定义索引，引用未改动文件里的合法编号会误报 dead-link。
    """
    devdocs = os.path.join(root, 'docs', 'devdocs')
    if not os.path.isdir(devdocs):
        return []
    if files is None:
        files = collect_files(devdocs)

    def rel(p):
        return os.path.relpath(p, root)

    arch = os.path.join(devdocs, "archive") + os.sep
    # 不报违规的文件：归档（只贡献定义）+ 增量扫描范围外
    def quiet(f):
        return f.startswith(arch) or (ref_only is not None and f not in ref_only)

    docs = {}
    for f in files:
        try:
            lines = open(f, encoding="utf-8", errors="replace").read().split("\n")
        except OSError as e:
            print(f"lint error: {f}: {e}", file=sys.stderr)
            continue
        docs[f] = (lines, strip_code_blocks(lines))

    # ---- Phase A：定义索引 ----
    defined, def_end = set(), {}
    for f, (lines, mask) in docs.items():
        for i, ln in enumerate(lines):
            if mask[i]:
                continue
            for rx in (DEF_HEADING, DEF_TABLE, DEF_LIST):
                m = rx.match(ln)
                if m:
                    defined.add(f"{m.group(1)}-{int(m.group(2))}{m.group(3)}")
                    def_end[(f, i)] = m.end()
                    break
    derived_caps = {}
    for d in defined:
        t, n = key_parts(d)
        derived_caps[t] = max(derived_caps.get(t, 0), n)

    findings = []

    # ---- Phase B：引用扫描 ----
    dead = {}
    for f, (lines, mask) in docs.items():
        if quiet(f):
            continue
        for i, ln in enumerate(lines):
            if mask[i]:
                continue
            # ⛔ 只排除定义 occurrence 本身，不排整行——追溯矩阵
            # `| F-001 | US-001 | AC-001 |` 的首列是定义，其余列是必须查的引用
            dend = def_end.get((f, i), 0)
            refs = []  # (归一化 key, 文件里的原始拼写)
            for m in RANGE_RE.finditer(ln):
                if m.start() < dend:
                    continue
                t, a, b = m.group(1), int(m.group(2)), int(m.group(3))
                if b >= a and b - a <= 500:
                    w = len(m.group(2))
                    refs += [(f"{t}-{n}", f"{t}-{n:0{w}d}") for n in range(a, b + 1)]
            for m in ID_RE.finditer(ln):
                if m.start() < dend:
                    continue
                refs.append((f"{m.group(1)}-{int(m.group(2))}{m.group(3)}", m.group(0)))
            for r, raw in refs:
                if r in defined:
                    continue
                t, n = key_parts(r)
                sub = "out-of-range" if n > derived_caps.get(t, 0) else "missing-definition"
                dead.setdefault((rel(f), raw, sub), []).append(i + 1)
    for (fp, r, sub), occ in sorted(dead.items()):
        hint = ("超出资源文件中该类型的最大已定义编号，可能是未来引用或拼写错误"
                if sub == "out-of-range" else "编号在声明范围内但找不到定义；可能拼写错误 / 未创建 / 已删除")
        findings.append(find("health/dead-link", "blocker", fp, occ[0],
                             f"{r} 无定义（{sub}）：{hint}", ctx=f"occurrences: {occ[:10]}", auto=False))

    # ---- id/unknown-prefix：按 prefix 聚合，⛔ 只报不判 ----
    agg = {}
    for f, (lines, mask) in docs.items():
        if quiet(f):
            continue
        for i, ln in enumerate(lines):
            if mask[i]:
                continue
            clean = URLPATH_RE.sub(" ", ln)
            for m in PREFIX_RE.finditer(clean):
                p = m.group(1)
                if p in PREFIX_SKIP:
                    continue
                a = agg.setdefault(p, {"n": 0, "s": []})
                a["n"] += 1
                if len(a["s"]) < 5:
                    a["s"].append(f"{rel(f)}:{i + 1}")
    for p, a in sorted(agg.items(), key=lambda kv: -kv[1]["n"]):
        fp, lno = a["s"][0].rsplit(":", 1)
        findings.append(find("id/unknown-prefix", "warning", fp, int(lno),
                             f"未知前缀 {p}：{a['n']} 次 occurrence，不在 dead-link 白名单内",
                             a["n"], None, ", ".join(a["s"])))

    return findings


def selftest():
    """最小可跑自检：造夹具 → 断言每条 rule 都命中/不命中。

    ⛔ 不是完整测试套件。它只保证"规格改了脚本没跟上"时会响。
    """
    import io
    import tempfile
    import shutil
    import subprocess
    t = tempfile.mkdtemp()
    try:
        # --- project scope 夹具 ---
        dd = os.path.join(t, "docs", "devdocs")
        os.makedirs(os.path.join(dd, "archive"))
        os.makedirs(os.path.join(t, ".claude", "rules"))
        open(os.path.join(dd, "01.md"), "w").write(
            "## F-001 x\n- AC-001 a\n- AC-002 b\n  - **AC-010** 缩进列表定义，⛔ 不得报无定义\n"
            "引用 AC-003 与范围 AC-001~002。决策 D-014。外部单号 SIDM-71103。\n"
            "引用已归档的 AC-555，⛔ 不得报无定义\n"
            "## AC-004a 后缀定义\n引用 AC-004b\n"          # 后缀参与身份

            "| F-001 | AC-009 | 追溯矩阵行 |\n"              # 首列定义，同行引用仍须查
            "| `UT-001` | 反引号定义 |\n| **CON-001** 🔴 | 加粗加装饰符定义 |\n"
            "| AC-011 落点 | 首格带文字仍是引用 |\n"
            "```\nAC-777 代码块内不算\n```\n"
            "| REQ-001 | 功能 | 定义 |\n引用 REQ-001 与 REQ-002\n")
        # 归档：编号进定义索引，自身的死链 / 未知前缀 / layout 一律不报
        open(os.path.join(dd, "archive", "old.md"), "w").write(
            "## AC-555 已归档\n引用 AC-556。旧单号 OLDX-123。\n")
        # --- layout 夹具 ---
        os.makedirs(os.path.join(dd, "audit"))
        open(os.path.join(dd, "audit", "T-01-external-review.yaml"), "w").write("k: v\n")
        open(os.path.join(dd, "99-mystery.md"), "w").write("# 不在清单里\n")
        open(os.path.join(dd, "04-dev-tasks.md"), "w").write(
            "# 任务\n分册：[04-dev-tasks-p1.md](04-dev-tasks-p1.md)\n")
        open(os.path.join(dd, "04-dev-tasks-p1.md"), "w").write("# P1\n")   # 已登记 → 不报
        open(os.path.join(dd, "04-dev-tasks-p2.md"), "w").write("# P2\n")   # 未登记 → 报
        open(os.path.join(dd, "05-bugfix-log.md"), "w").write("B\n" * 60000)   # ~120 KB，四类之一
        open(os.path.join(dd, "02-system-design.md"), "w").write("D\n" * 60000)  # ~120 KB，其余
        # --- 布局清单解析 ---
        lay = os.path.join(t, "devdocs-layout.md")
        open(lay, "w").write(
            "# 布局清单\n\n"
            "## 清单\n\n"
            "| 相对路径模式 | owner | 主文件 |\n"
            "|---|---|---|\n"
            "| `01.md` | requirements | — |\n"
            "| `03-test-{unit,integration,e2e}.md` | test-cases | `03-test-cases.md` |\n"
            "| `04-dev-tasks-p<N>.md` | dev-tasks | `04-dev-tasks.md` |\n"
            "| `patterns/<slug>.md` | sync | — |\n"
            "| `audit/**/<slug>.yaml` | dev-workflow | — |\n")
        rows = load_layout(lay)
        if len(rows) != 5:
            print(f"FAIL load_layout: 期望 5 行，实得 {len(rows)}", file=sys.stderr)
            return 1
        cases = [("01.md", 0), ("03-test-e2e.md", 1),
                 ("04-dev-tasks-p12.md", 2), ("patterns/sqlite-wal.md", 3),
                 ("audit/x/y/T-01-external-review.yaml", 4)]
        for relpath, idx in cases:
            if not rows[idx][0].fullmatch(relpath):
                print(f"FAIL load_layout: 模式 {idx} 匹配不到 {relpath}", file=sys.stderr)
                return 1
        if rows[1][2] != "03-test-cases.md" or rows[0][2] is not None:
            print("FAIL load_layout: 主文件列解析错（— 应为 None）", file=sys.stderr)
            return 1
        try:
            load_layout(os.path.join(t, "nope.md"))
        except RuntimeError:
            pass
        else:
            print("FAIL load_layout: 清单缺失应抛 RuntimeError，静默空表会把所有文件判成待分类",
                  file=sys.stderr)
            return 1
        lay_nosection = os.path.join(t, "devdocs-layout-nosection.md")
        open(lay_nosection, "w").write(
            "# 布局清单\n\n"
            "| 相对路径模式 | owner | 主文件 |\n"
            "|---|---|---|\n"
            "| `01-requirements.md` | requirements | — |\n")
        try:
            load_layout(lay_nosection)
        except RuntimeError:
            pass
        else:
            print("FAIL load_layout: 有表格但缺「## 清单」节应抛 RuntimeError，"
                  "否则重构改名/拆走标题会静默退回全文扫描", file=sys.stderr)
            return 1
        lay_bogus = os.path.join(t, "devdocs-layout-bogus.md")
        open(lay_bogus, "w").write(
            "## 清单\n\n"
            "| 相对路径模式 | owner | 主文件 |\n"
            "|---|---|---|\n"
            "| `x-<bogus>.md` | requirements | — |\n")
        try:
            load_layout(lay_bogus)
        except RuntimeError:
            pass
        else:
            print("FAIL pat_to_re: 未知记法 <bogus> 应抛 RuntimeError，不该静默兜底成 [^/]+",
                  file=sys.stderr)
            return 1
        lay_unclosed = os.path.join(t, "devdocs-layout-unclosed.md")
        open(lay_unclosed, "w").write(
            "## 清单\n\n"
            "| 相对路径模式 | owner | 主文件 |\n"
            "|---|---|---|\n"
            "| `x-{a,b.md` | requirements | — |\n")
        try:
            load_layout(lay_unclosed)
        except RuntimeError:
            pass
        else:
            print("FAIL pat_to_re: { 未闭合应抛 RuntimeError，不该让裸 ValueError 冒出去",
                  file=sys.stderr)
            return 1
        # --- skills scope 夹具 ---
        sk = os.path.join(t, "sk")
        os.makedirs(os.path.join(sk, "good"))
        os.makedirs(os.path.join(sk, "bad"))
        os.makedirs(os.path.join(sk, "empty"))
        open(os.path.join(sk, "good", "SKILL.md"), "w").write("---\nname: good\n---\n引用 [x](../bad/SKILL.md)\n台账写 ext_review_state 和 patch_id\n写 用户故事 与 prd-parser\n")
        os.makedirs(os.path.join(sk, "edge"))
        open(os.path.join(sk, "edge", "SKILL.md"), "w").write(
            "---\nname: edge\n---\n" + "行\n" * 497)     # 恰好 500 行 == 上限，合规
        os.makedirs(os.path.join(sk, "big"))
        open(os.path.join(sk, "big", "SKILL.md"), "w").write(
            "---\nname: big\n---\n" + "x" * 24000 + "\n")   # 正文 24001 字节，超
        os.makedirs(os.path.join(sk, "exact"))
        open(os.path.join(sk, "exact", "SKILL.md"), "w").write(
            "---\nname: exact\n---\n" + "x" * 23999 + "\n")  # 正文恰好 24000，合规
        open(os.path.join(sk, "bad", "SKILL.md"), "w").write(
            "---\nname: WRONG\n---\n" + "行\n" * 501 + "死链 [y](../nope/SKILL.md)\n调 `/good --ghost`\n")

        want = {
            "health/dead-link": 5,        # AC-003 + AC-004b（后缀）+ AC-009（定义行同行）+ AC-011（首格带文字）
            "id/unknown-prefix": 1,       # D（SIDM 限位数排除）
            "skill/name-mismatch": 2,     # bad 名不符 + empty 无 SKILL.md
            "skill/size-cap": 2,
            "skill/dead-link": 1,
            "skill/retired-term": 3,      # patch_id 命中；同行的 ext_review_state 不算
            "flag/dangling-reference": 1,
            "layout/unknown-path": 4,     # 99-mystery.md + 04-dev-tasks.md 不在清单（清单第三
                                           # 行模式是 `04-dev-tasks-p<N>.md`，不含 04-dev-tasks.md
                                           # 本身）；-p1/-p2 都匹配该模式，不算未知；audit/*.yaml 在清单
                                           # + 05-bugfix-log.md、02-system-design.md 也不在清单里
                                           # （size-cap 夹具复用，两者本身也未登记路径模式）
            "layout/unregistered-split": 1,   # p2 未在主文件出现；p1 已出现
            "layout/size-cap": 2,         # 05-bugfix-log(建议转资源目录) + 02(建议归档/拆分)
        }
        got = {}
        lay_rows = load_layout(lay)
        for f in (scan_project(t) + scan_layout(t, dd, lay_rows)
                  + scan_skill_flags(sk) + scan_skill_repo(sk)):
            got[f["rule_id"]] = got.get(f["rule_id"], 0) + 1
        # --- 计数夹具覆盖不到的两条静默失效，直接断言 ---
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            emit([find("x/y", "warning", "f.md", 1, 'msg', ctx='含 "引号" 与 \\ 反斜杠')])
        ctx_line = next(ln for ln in buf.getvalue().split("\n") if ln.startswith("  context: "))
        try:
            json.loads(ctx_line[len("  context: "):])   # YAML 双引号标量 ≡ JSON 字符串
        except ValueError:
            print(f"FAIL emit: context 未转义，产出非法 YAML：{ctx_line}", file=sys.stderr)
            return 1
        # changed_set 的三条红线：静默全漏扫 + exit 0，是本脚本最难发现的失效
        # （不崩溃、CI 绿）。已在此栽过两次，故三个方向各钉一条。git 缺失时跳过。
        if shutil.which("git"):
            g = os.path.join(t, "gitfix")
            os.makedirs(os.path.join(g, "sub", "docs", "devdocs"))
            tracked = os.path.join(g, "sub", "docs", "devdocs", "01.md")
            open(tracked, "w").write("## F-001 x\n")
            def run(*a):
                return subprocess.run(["git", "-C", g, *a], capture_output=True, text=True)

            run("init", "-q")
            run("add", "-A")
            run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init")
            open(tracked, "a").write("引用 AC-007\n")                      # 已跟踪文件的改动
            untracked = os.path.join(g, "sub", "docs", "devdocs", "02.md")
            open(untracked, "w").write("## F-002 y\n")                     # 未跟踪的新文件
            cs = changed_set(os.path.join(g, "sub"))                        # ⛔ target 是子目录
            for path, why in ((tracked, "仓根相对路径未按 toplevel 归一 → 子目录 target 全对不上"),
                              (untracked, "未跟踪文件缺失 → 新建文档整份漏扫")):
                if os.path.realpath(path) not in cs:
                    print(f"FAIL changed_set: {os.path.basename(path)} 不在变更集（{why}）", file=sys.stderr)
                    return 1
            # 方向 1 的判例选「已 add 未 commit」而不是「非 git 目录」：后者会在
            # rev-parse 取下标时偶然抛 IndexError，断言看似通过、实则没验到红线。
            # 这里 rev-parse 正常而 `diff HEAD` 失败（无 HEAD），已暂存文件正是会被漏掉的那批。
            ng = os.path.join(t, "nocommit")
            os.makedirs(ng)
            open(os.path.join(ng, "a.md"), "w").write("x\n")
            subprocess.run(["git", "-C", ng, "init", "-q"], capture_output=True)
            subprocess.run(["git", "-C", ng, "add", "-A"], capture_output=True)
            try:
                changed_set(ng)
            except Exception:
                pass
            else:
                print("FAIL changed_set: git diff 失败未抛 → 已暂存文件会被当成「没有变更」静默漏扫",
                      file=sys.stderr)
                return 1

        bp = os.path.join(t, ".claude", "rules", os.path.basename(BASELINE_REL))
        for bad_bl, why in (
            (f"schema: {BASELINE_SCHEMA}\n  devdocs_state_size_bytes: 1\n  refs: [AC-001\n", "缺字段/列表未闭合"),
            (f"schema: {BASELINE_SCHEMA}\n  devdocs_state_size_bytes: 1\n"
             '  lines: []\n  refs: ["AC-001]\n  prefixes: []\n', "元素引号未闭合"),
        ):
            open(bp, "w").write(bad_bl)
            if read_baseline(t)[1] != "health/baseline-corrupt":
                print(f"FAIL read_baseline: 畸形 baseline({why}) 未判 corrupt", file=sys.stderr)
                return 1
        open(bp, "w").write(f"schema: {BASELINE_SCHEMA}\nbaseline_findings:\n"   # 旧版快照多两个状态文件字段
                            "    devdocs_state_size_bytes: 1\n    lines: []\n"
                            '  health/dead-link:\n    count: 1\n    refs: ["AC-003"]\n'
                            "  id/unknown-prefix:\n    prefixes: []\n")
        old_bl, err = read_baseline(t)
        if err or old_bl is None or old_bl["dead"] != {"AC-003"}:
            print(f"FAIL read_baseline: 旧格式有效 baseline 应可读（{err}）", file=sys.stderr)
            return 1
        os.remove(bp)

        # --- --next-id：续编号查询 ---
        nt = os.path.join(t, "nid")
        nd = os.path.join(nt, "docs", "devdocs")
        os.makedirs(os.path.join(nd, "archive"))
        open(os.path.join(nd, "01.md"), "w").write(
            "## AC-009 定义\n- UT-9 a\n- UT-10 b\n- E2E-009 c\n- IT-001 d\n"
            "```\nAC-099 代码块内不算\n```\n")
        open(os.path.join(nd, "01-extra.md"), "w").write("只引用 AC-012，F-001a。\n")
        open(os.path.join(nd, "archive", "old.md"), "w").write("## AC-010 已归档\n")
        want_ids = {"AC": (12, 13), "UT": (10, 11), "E2E": (9, 10), "T": (0, 1), "BUG": (0, 1)}
        got_ids = next_ids(collect_files(nd), list(want_ids))
        if got_ids != want_ids:
            print(f"FAIL next_ids: 期望 {want_ids}，实得 {got_ids}", file=sys.stderr)
            return 1
        # T 不被 UT-/IT- 幻影污染且不由本工具分配；缺 devdocs 全部从 1 起
        if next_ids([], ["AC"]) != {"AC": (0, 1)}:
            print("FAIL next_ids: 无文件应得 (0, 1)", file=sys.stderr)
            return 1
        me = os.path.abspath(__file__)
        for pfx, rc in (("T", 2), ("t", 2), ("AC,T", 2), ("AC", 0)):
            r = subprocess.run([sys.executable, me, "--next-id", pfx, "--target", nt],
                               capture_output=True, text=True)
            if r.returncode != rc:
                print(f"FAIL --next-id {pfx}: 退出码 {r.returncode}，期望 {rc}", file=sys.stderr)
                return 1
        if "AC 最大 12 下一个 13" not in r.stdout:
            print(f"FAIL --next-id 输出: {r.stdout!r}", file=sys.stderr)
            return 1
        r = subprocess.run([sys.executable, me, "--next-id", "T", "--target", nt],
                           capture_output=True, text=True)
        if "keel task add" not in r.stderr:
            print("FAIL --next-id T 应提示 keel task add", file=sys.stderr)
            return 1

        # --- --report drift：四态 ---
        ds = os.path.join(t, "dskills")
        for sk, txt in (("system-design", "- 设计（02）**`design.v3`**\n- 拆任务（04）**`tasks.v3`**\n"),
                        ("requirements", "**`req.v4`**\n"), ("verify", "**`test.v2`**\n"),
                        ("retrofit", "**`baseline.v1`**\n")):
            os.makedirs(os.path.join(ds, sk, "references"))
            open(os.path.join(ds, sk, "references", "realign.md"), "w").write(txt)
        os.makedirs(os.path.join(ds, "retrofit", "references"), exist_ok=True)
        open(os.path.join(ds, "retrofit", "references", "codebase-insight.md"), "w").write('schema_version: "1.0"\n')
        if load_constants(ds) != {"design": 3, "tasks": 3, "req": 4, "test": 2, "baseline": 1}:
            print(f"FAIL load_constants: {load_constants(ds)}", file=sys.stderr)
            return 1

        def drift_case(name, files):
            dd = os.path.join(t, name, "docs", "devdocs")
            os.makedirs(dd)
            for fn, ver in files.items():
                open(os.path.join(dd, fn), "w").write("---\n" + (f"spec_version: {ver}\n" if ver else "") + "---\n# x\n")
            return drift_report(os.path.join(t, name), ds)

        for name, files, want_c, want_s in (
            ("drift-four-states",
             {"01-requirements.md": "req.v4", "02-system-design.md": "design.v2",
              "03-test-cases.md": None, "04-dev-tasks.md": "tasks.v9"},
             {"current": 1, "drift": 1, "legacy": 1, "ahead": 1}, 1 / 3),
            ("drift-numeric", {"02-system-design.md": "design.v10", "03-test-cases.md": "test.v1"},
             {"current": 0, "drift": 1, "legacy": 0, "ahead": 1}, 0.0),
            ("drift-only-ahead", {"02-system-design.md": "design.v10"},
             {"current": 0, "drift": 0, "legacy": 0, "ahead": 1}, None),
            ("drift-none", {}, {"current": 0, "drift": 0, "legacy": 0, "ahead": 0}, 1.0),
        ):
            rep = drift_case(name, files)
            if rep["counts"] != want_c or rep["drift_score"] != want_s:
                print(f"FAIL {name}: {rep['counts']} score={rep['drift_score']}", file=sys.stderr)
                return 1
        if "drift_score: null" not in drift_yaml(drift_case("drift-only-ahead2", {"02-system-design.md": "design.v10"})):
            print("FAIL drift_yaml: only-ahead 应输出 drift_score: null", file=sys.stderr)
            return 1
        ci_dir = os.path.join(t, "drift-none", "docs")
        for ver, want_ci in (("1.0", ("1.0", "current")), ("0.9", ("1.0", "drift")),
                                ("1.0 draft", ("1.0", "drift"))):
            open(os.path.join(ci_dir, "codebase-insight.md"), "w").write(f'---\nschema_version: "{ver}"\n---\n')
            ci = drift_report(os.path.join(t, "drift-none"), ds)["codebase_insight"]
            if (ci["expected"], ci["state"]) != want_ci:
                print(f"FAIL codebase_insight {ver}: {ci}", file=sys.stderr)
                return 1
        os.remove(os.path.join(ds, "retrofit", "references", "codebase-insight.md"))
        if drift_report(os.path.join(t, "drift-none"), ds)["codebase_insight"]["expected"] is not None:
            print("FAIL codebase_insight: 真源缺失应 expected=null", file=sys.stderr)
            return 1
        open(os.path.join(ci_dir, "codebase-insight.md"), "w").write("---\n---\n")
        if drift_report(os.path.join(t, "drift-none"), ds)["codebase_insight"]["state"] != "legacy":
            print("FAIL codebase_insight: 产物缺 schema_version 应判 legacy（两边 null 不得 current）", file=sys.stderr)
            return 1
        open(os.path.join(ci_dir, "codebase-insight.md"), "w").write('---\nschema_version: "1.0"\n---\n')
        if drift_report(os.path.join(t, "drift-none"), ds)["codebase_insight"]["state"] != "drift":
            print("FAIL codebase_insight: 真源缺失但产物有版本应判 drift", file=sys.stderr)
            return 1
        os.remove(os.path.join(ci_dir, "codebase-insight.md"))
        me = os.path.abspath(__file__)
        for name, rc in (("drift-four-states", 1), ("drift-none", 0)):
            r = subprocess.run([sys.executable, me, "--report", "drift", "--target", os.path.join(t, name)],
                               capture_output=True, text=True)
            if r.returncode != rc or "counts:" not in r.stdout:
                print(f"FAIL --report drift {name}: rc={r.returncode}", file=sys.stderr)
                return 1
        r = subprocess.run([sys.executable, me, "--report", "drift", "--next-id", "AC"], capture_output=True, text=True)
        if r.returncode != 2:
            print("FAIL --report 与 --next-id 应互斥退出 2", file=sys.stderr)
            return 1

        # --- 段审修复夹具 ---
        # 1 前缀不一致 → legacy；2 backlog/ 分册只收带 spec_version 的；3 YAML 文本；
        os.makedirs(os.path.join(ds, "backlog", "references"))
        open(os.path.join(ds, "backlog", "references", "realign.md"), "w").write("**`backlog.v3`**\n")
        rep = drift_case("drift-prefix", {"02-system-design.md": "req.v4"})
        if rep["artifacts"][0]["state"] != "legacy" or rep["counts"] != {"current": 0, "drift": 0, "legacy": 1, "ahead": 0}:
            print(f"FAIL drift-prefix: 前缀不同应判 legacy: {rep}", file=sys.stderr)
            return 1
        bdir = os.path.join(t, "drift-backlog-dir", "docs", "devdocs", "backlog")
        os.makedirs(bdir)
        open(os.path.join(bdir, "x.md"), "w").write("---\nspec_version: backlog.v2\n---\n")
        open(os.path.join(bdir, "y.md"), "w").write("无 frontmatter 的详情页\n")
        rep = drift_report(os.path.join(t, "drift-backlog-dir"), ds)
        if rep["counts"] != {"current": 0, "drift": 1, "legacy": 0, "ahead": 0} or len(rep["artifacts"]) != 1:
            print(f"FAIL drift-backlog-dir: {rep}", file=sys.stderr)
            return 1
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--report", "drift",
                            "--target", os.path.join(t, "drift-backlog-dir")], capture_output=True, text=True)
        if r.returncode != 1:
            print(f"FAIL drift-backlog-dir: 退出码 {r.returncode}，期望 1", file=sys.stderr)
            return 1
        ds2 = os.path.join(t, "dskills2")  # 无 retrofit 真源 → codebase_insight expected 为 null
        for sk, txt in (("system-design", "**`design.v3`**\n**`tasks.v3`**\n"), ("requirements", "**`req.v4`**\n")):
            os.makedirs(os.path.join(ds2, sk, "references"))
            open(os.path.join(ds2, sk, "references", "realign.md"), "w").write(txt)
        drift_case("drift-yaml", {"01-requirements.md": "req.v4", "02-system-design.md": "design.v3",
                                  "04-dev-tasks.md": "tasks.v1"})
        open(os.path.join(t, "drift-yaml", "docs", "codebase-insight.md"), "w").write('---\nschema_version: "1.0"\n---\n')
        ytxt = drift_yaml(drift_report(os.path.join(t, "drift-yaml"), ds2))
        for need in ("expected: null", 'actual: "1.0"', 'state: "drift"', 'file: "docs/devdocs/01-requirements.md"',
                     f"drift_score: {2 / 3!r}"):
            if need not in ytxt:
                print(f"FAIL drift_yaml 文本缺 {need!r}:\n{ytxt}", file=sys.stderr)
                return 1
        # 4 围栏：波浪线、长围栏内的短围栏行不提前结束
        ft = os.path.join(t, "fence.md")
        open(ft, "w").write("~~~\nAC-090\n~~~\nAC-012\n"
                            "````\n```\nAC-091\n```\nAC-092\n````\nAC-013\n")
        if next_ids([ft], ["AC"]) != {"AC": (13, 14)}:
            print(f"FAIL 围栏: {next_ids([ft], ['AC'])}（期望最大 13：090/091/092 都在围栏内）", file=sys.stderr)
            return 1

        # 判 drift 须同名前缀 + 可解析版本号更低；其余一律 legacy
        for bad in ("other.vX", "design.vX", "design", "design.v3x"):
            rep = drift_case("drift-bad-" + bad, {"02-system-design.md": bad})
            if rep["artifacts"][0]["state"] != "legacy":
                print(f"FAIL drift-bad {bad}: {rep['artifacts'][0]['state']}，期望 legacy", file=sys.stderr)
                return 1
        rep = drift_case("drift-trailing-word", {"01-requirements.md": "req.v4 draft"})
        if rep["artifacts"][0]["state"] != "legacy":
            print(f"FAIL drift-trailing-word: 完整标量 `req.v4 draft` 应判 legacy: {rep['artifacts'][0]['state']}", file=sys.stderr)
            return 1
        rep = drift_case("drift-comment", {"01-requirements.md": 'req.v4 # 版本'})
        if rep["artifacts"][0]["state"] != "current":
            print(f"FAIL drift-comment: 行尾注释应判 current: {rep['artifacts'][0]['state']}", file=sys.stderr)
            return 1
        # 围栏起止行只许 0–3 个前导空格：四空格是缩进代码
        f4 = os.path.join(t, "fence4.md")
        open(f4, "w").write("    ~~~\n\nAC-012\n")
        if next_ids([f4], ["AC"]) != {"AC": (12, 13)}:
            print(f"FAIL 四空格 ~~~ 不是围栏: {next_ids([f4], ['AC'])}", file=sys.stderr)
            return 1
        open(f4, "w").write("~~~\n    ~~~\nAC-090\n~~~\nAC-012\n")
        if next_ids([f4], ["AC"]) != {"AC": (12, 13)}:
            print(f"FAIL 四空格伪结束行不得关闭围栏: {next_ids([f4], ['AC'])}", file=sys.stderr)
            return 1

        # --- skill/spec-version-sync ---
        def sync_case(name, rel, text, const="**`req.v4`**\n"):
            sd = os.path.join(t, name)
            os.makedirs(os.path.join(sd, "requirements", "references"))
            open(os.path.join(sd, "requirements", "references", "realign.md"), "w").write(const)
            os.makedirs(os.path.join(sd, os.path.dirname(rel)), exist_ok=True)
            open(os.path.join(sd, rel), "w").write(text)
            return [x for x in scan_skill_repo(sd) if x["rule_id"] == "skill/spec-version-sync"]

        for name, rel, text, want_n in (
            ("spec-sync-mismatch", "requirements/templates/t.md", "---\nspec_version: req.v3\n---\n", 1),
            ("spec-sync-py-quoted", "shared/scripts/keellib/r.py", 'x = "spec_version: req.v3"\n', 1),
            ("spec-sync-match", "requirements/templates/t.md", "spec_version: req.v4\n", 0),
            ("spec-sync-skip", "requirements/templates/t.md", "spec_version: workspace-topology.v2\n", 0),
            ("spec-sync-references-ignored", "requirements/references/x.md", "spec_version: req.v2\n", 0),
        ):
            n = len(sync_case(name, rel, text))
            if n != want_n:
                print(f"FAIL {name}: {n} 条，期望 {want_n}", file=sys.stderr)
                return 1

        bad = [(k, want[k], got.get(k, 0)) for k in want if got.get(k, 0) != want[k]]
        extra = sorted(set(got) - set(want))
        for k, w, g in bad:
            print(f"FAIL {k}: 期望 {w} 条，实得 {g}", file=sys.stderr)
        for k in extra:
            print(f"FAIL 未预期的 rule: {k} ({got[k]} 条)", file=sys.stderr)
        if bad or extra:
            return 1
        print(f"selftest OK —— {len(want)} 条 rule 全部命中预期", file=sys.stderr)
        return 0
    finally:
        shutil.rmtree(t, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="health-lint v1 (11/13 rules)")
    ap.add_argument("--target", default=".", help="项目根（含 docs/devdocs/）")
    ap.add_argument("--changed-only", action="store_true", help="仅扫 git diff HEAD 变更的文件")
    ap.add_argument("--fix", metavar="RULE_ID", help="仅运行指定 rule")
    ap.add_argument("--selftest", action="store_true", help="跑内置夹具自检")
    ap.add_argument("--baseline-init", action="store_true", help="写 baseline 快照，不报告违规")
    ap.add_argument("--since-baseline", action="store_true", help="只报告 baseline 之后新增的违规")
    ap.add_argument("--next-id", metavar="P1,P2",
                    help="查询模式：各前缀的最大号与下一个号（⛔ 与 --skills-dir/--report 互斥；T 由 keel task add 分配）")
    ap.add_argument("--skills-dir", metavar="DIR",
                    help="改扫 skill 库，跑 flag/dangling-reference 与 skill/* 五条（⛔ 与 --target 的 project-scope rule 互斥）")
    ap.add_argument("--report", choices=["drift"],
                    help="查询模式：spec_version 四态（current/drift/legacy/ahead），YAML；全 current 退出 0 否则 1（⛔ 与 --next-id/--skills-dir 互斥）")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if sum(x is not None for x in (args.next_id, args.report, args.skills_dir)) > 1:
        print("--next-id、--report、--skills-dir 互斥", file=sys.stderr)
        return 2

    if args.report:
        plugin_skills = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        rep = drift_report(os.path.abspath(args.target), plugin_skills)
        sys.stdout.write(drift_yaml(rep))
        c = rep["counts"]
        return 0 if c["drift"] + c["legacy"] + c["ahead"] == 0 else 1

    if args.next_id is not None:
        prefixes = args.next_id.split(",")
        for p in prefixes:
            if p == "T":
                print("T 编号由 `.keel/bin/keel task add` 分配，--next-id 不查 T", file=sys.stderr)
                return 2
            if not NEXT_ID_PREFIX_RE.match(p):
                print(f"前缀 {p!r} 不合法，须匹配 [A-Z][A-Za-z0-9]*", file=sys.stderr)
                return 2
        devdocs = os.path.join(os.path.abspath(args.target), "docs", "devdocs")
        files = collect_files(devdocs) if os.path.isdir(devdocs) else []
        for p, (mx, nx) in next_ids(files, prefixes).items():
            print(f"{p} 最大 {mx} 下一个 {nx}")
        return 0

    if args.skills_dir:
        sd = os.path.abspath(args.skills_dir)
        if not os.path.isdir(sd):
            print(f"lint error: {sd} 不存在", file=sys.stderr)
            return 3
        fs = scan_skill_flags(sd) + scan_skill_repo(sd)
        fs.sort(key=lambda f: (f["file"], f["line"] or 0))
        if args.fix:
            fs = [f for f in fs if f["rule_id"] == args.fix]
        emit(fs)
        sys.stdout.flush()
        bl = sum(1 for f in fs if f["severity"] == "blocker")
        print(f"\n# skills-dir scan | blocker={bl} warning={len(fs) - bl}", file=sys.stderr)
        return 2 if bl else (1 if fs else 0)

    root = os.path.abspath(args.target)
    devdocs = os.path.join(root, "docs", "devdocs")
    if not os.path.isdir(devdocs):
        print(f"not_applicable: {devdocs} 不存在", file=sys.stderr)
        return 0

    files = collect_files(devdocs)
    ref_only = None
    if args.changed_only:
        try:
            changed = changed_set(root)
        except Exception as e:
            print(f"health/git-unavailable: {e}", file=sys.stderr)
            return 3
        ref_only = {f for f in files if os.path.realpath(f) in changed}
    findings = scan_project(root, files, ref_only)
    try:
        findings += scan_layout(root, devdocs, load_layout())
    except RuntimeError as e:
        emit(findings)
        print(f"layout/clause-unavailable: {e}", file=sys.stderr)
        return 3

    if args.baseline_init:
        path = write_baseline(root, findings)
        print(f"# baseline 已写入 {os.path.relpath(path, root)}"
              f"（{len(findings)} 条现状快照，⛔ 未报告违规）\n"
              f"# 建议 gitignore —— 它是本机噪声抑制，不是语义审批", file=sys.stderr)
        return 0

    if args.since_baseline:
        bl, err = read_baseline(root)
        if err:
            print(f"{err}: {os.path.join(root, BASELINE_REL)}", file=sys.stderr)
            return 3
        before = len(findings)
        findings = apply_baseline(findings, bl)
        print(f"# since-baseline: {before} → {len(findings)} 条"
              f"（抑制 {before - len(findings)} 条存量）", file=sys.stderr)

    if args.fix:
        findings = [f for f in findings if f["rule_id"] == args.fix]

    emit(findings)

    sys.stdout.flush()
    blockers = sum(1 for f in findings if f["severity"] == "blocker")
    warnings = len(findings) - blockers
    print(f"\n# scanned {len(files)} files | blocker={blockers} warning={warnings}", file=sys.stderr)
    print("# not_implemented(v1): design/adr-only-revision, submodule/pointer-drift", file=sys.stderr)
    return 2 if blockers else (1 if warnings else 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"lint error: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(3)
