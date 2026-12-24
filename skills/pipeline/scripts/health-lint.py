#!/usr/bin/env python3
"""health-lint —— health scope lint rule 的可执行实现（v1，9/11 条）。

零依赖，仅 stdlib。判定以本脚本为准；rule 清单、用法与处置见同级 ../references/health-lint-implementation.md，
该文档不复述算法。⚠️ 条数改了这里、argparse description、该文档 Rule 集表三处必须同改
（已漂移过一次，见 audits/2026-06-12-skill-ssot-audit.md A4）。

project scope（--target）：layout/unknown-path · layout/unregistered-split · layout/size-cap
skill 库 scope（--skills-dir，扫描对象是 **skill 库本身**，⛔ 不与 project scope 混用同一
target）：flag/dangling-reference · skill/dead-link · skill/name-mismatch · skill/size-cap ·
skill/retired-term · skill/spec-version-sync
v1 未实现（如实报 not_implemented，⛔ 不要当成 pass）：
         design/adr-only-revision（决策要不要落到 02 正文，得读内容判断）
         submodule/pointer-drift（仅 shell 拓扑）

v1 不含：--apply / 自动修复。

退出码：0 无违规 / 1 仅 warning / 2 有 blocker / 3 lint 自身错误
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "shared", "scripts"))
from keellib.gates import GENERATED_TOO_BIG, SIZE_BLOCK, measured_size  # noqa: E402
from keellib.layout import indexed, load_layout, match  # noqa: E402
from keellib.store import is_generated  # noqa: E402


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


# 产物文件名 → realign.md 常量名（docs/devdocs/ 顶层，不进 archive/ state/）
DRIFT_ARTIFACTS = [
    (re.compile(r"01-requirements.*\.md$"), "req"),
    (re.compile(r"02-system-design.*\.md$"), "design"),
    (re.compile(r"03-test-.*\.md$"), "test"),
    (re.compile(r"04-dev-tasks.*\.md$"), "tasks"),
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
                cands.append((f, name, is_generated("docs/devdocs/" + f)))  # 整份由工具生成的没有版本字段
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

    跳过顶层 archive/：历史归档不是活跃布局，报它是噪音。
    """
    out = []
    for root, dirs, files in os.walk(devdocs):
        if root == devdocs:
            dirs[:] = [d for d in dirs if d != "archive"]
        for f in sorted(files):
            out.append(os.path.join(root, f))
    return sorted(out)


def find(rule, sev, file, line, msg, actual=None, threshold=None, ctx=None, fix="manual_decision"):
    return dict(rule_id=rule, severity=sev, file=file, line=line, actual=actual,
                threshold=threshold, message=msg, context=ctx, fix_suggestion=fix)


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
        for k in ("severity", "file", "line", "actual", "threshold", "message", "context", "fix_suggestion"):
            v = f[k]
            if v is None:
                print(f"  {k}: null")
            elif k in ("message", "context"):
                print(f"  {k}: " + json.dumps(str(v).replace("\n", " "), ensure_ascii=False))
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
    (r"用户故事", "需求中间层已改为需求条目 REQ"),
    (r"作为 ?<角色>", "用户故事句式已退役，需求写成一句话，动机写在 F"),
    (r"prd-brainstorm|prd-parser|--from-prd|docs/prd/|(?<![\w/-])/prd(?![\w-])", "prd 已并入 requirements"),
    (r"devdocs-state|00-context|(?<![A-Za-z-])onboard(?![A-Za-z-])", "onboard 已并入 agent-memory；旧上下文产物已删除，进度看台账"),
    (r"state/(total-size-cap|line-length-cap|forbidden-content|max-id-stale)", "该组规则已随旧状态文件删除"),
    (r"(?<![\w/-])/feature(?![\w-])|\.\./feature/|skill: feature", "已并入 pipeline 的功能流程"),
    (r"testing-guide|doc-organization|code-quality", "已并入或改名为 standards（代码 / 测试 / 技术文档规范）"),
    (r"\[新增\]|\[现状\]", "constraints 的两类标记已删除"),
    (r"--next-id|auto_fixable|size_gate|archive-rules", "编号查询、自动修复字段、体积门字段与归档机制已删除"),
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
                fix="在 skills/shared/devdocs-layout.json 登记该路径模式；"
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
                with open(path, "rb") as fh:
                    size = measured_size(rel, fh.read())
            except OSError:
                size = 0
            if size > SIZE_BLOCK:
                if is_generated(rel):
                    sug = GENERATED_TOO_BIG
                else:
                    sug = "按该 skill 的拆分规则拆；⛔ 本 scope 不减量"
                findings.append(find(
                    "layout/size-cap", "warning", rel, None,
                    f"{rel_dd} 已 {size} bytes（拦截线 {SIZE_BLOCK}）",
                    actual=size, threshold=SIZE_BLOCK, fix=sug))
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
        open(os.path.join(dd, "01.md"), "w").write("## F-1 x\n")
        # 归档不是活跃布局，layout 一律不报
        open(os.path.join(dd, "archive", "old.md"), "w").write("# 旧\n")
        # --- layout 夹具 ---
        os.makedirs(os.path.join(dd, "audit"))
        open(os.path.join(dd, "audit", "T-01-external-review.yaml"), "w").write("k: v\n")
        open(os.path.join(dd, "99-mystery.md"), "w").write("# 不在清单里\n")
        open(os.path.join(dd, "04-dev-tasks.md"), "w").write(
            "# 任务\n分册：[04-dev-tasks-p1.md](04-dev-tasks-p1.md)\n")
        open(os.path.join(dd, "04-dev-tasks-p1.md"), "w").write("# P1\n")   # 已登记 → 不报
        open(os.path.join(dd, "04-dev-tasks-p2.md"), "w").write("# P2\n")   # 未登记 → 报
        open(os.path.join(dd, "backlog.md"), "w").write("B\n" * 60000)   # ~120 KB
        open(os.path.join(dd, "02-system-design.md"), "w").write("D\n" * 60000)  # ~120 KB，其余
        # --- 布局清单解析 ---
        lay = os.path.join(t, "devdocs-layout.json")
        with open(lay, "w", encoding="utf-8") as f:
            json.dump([{"path": p, "owner": o, "parent": par, "lifetime": "需求"}
                       for p, o, par in (
                           ("01.md", "requirements", None),
                           ("03-test-{unit,integration,e2e}.md", "test-cases", "03-test-cases.md"),
                           ("04-dev-tasks-p<N>.md", "dev-tasks", "04-dev-tasks.md"),
                           ("patterns/<slug>.md", "sync", None),
                           ("audit/**/<slug>.yaml", "dev-workflow", None))], f)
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
            print("FAIL load_layout: parent 解析错", file=sys.stderr)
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
            "skill/name-mismatch": 2,     # bad 名不符 + empty 无 SKILL.md
            "skill/size-cap": 2,
            "skill/dead-link": 1,
            "skill/retired-term": 3,      # patch_id 命中；同行的 ext_review_state 不算
            "flag/dangling-reference": 1,
            "layout/unknown-path": 4,     # 99-mystery.md + 04-dev-tasks.md 不在清单（清单第三
                                           # 行模式是 `04-dev-tasks-p<N>.md`，不含 04-dev-tasks.md
                                           # 本身）；-p1/-p2 都匹配该模式，不算未知；audit/*.yaml 在清单
                                           # + backlog.md、02-system-design.md 也不在清单里
                                           # （size-cap 夹具复用，两者本身也未登记路径模式）
            "layout/unregistered-split": 1,   # p2 未在主文件出现；p1 已出现
            "layout/size-cap": 2,         # backlog + 02
        }
        got = {}
        lay_rows = load_layout(lay)
        for f in (scan_layout(t, dd, lay_rows) + scan_skill_flags(sk) + scan_skill_repo(sk)):
            got[f["rule_id"]] = got.get(f["rule_id"], 0) + 1
        # --- 计数夹具覆盖不到的静默失效，直接断言 ---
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
        r = subprocess.run([sys.executable, me, "--report", "drift", "--skills-dir", t], capture_output=True, text=True)
        if r.returncode != 2:
            print("FAIL --report 与 --skills-dir 应互斥退出 2", file=sys.stderr)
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
        def outside(text):
            ls = text.splitlines()
            return [ln for ln, skip in zip(ls, strip_code_blocks(ls)) if not skip]

        got_out = outside("~~~\nA\n~~~\nB\n````\n```\nC\n```\nD\n````\nE\n")
        if got_out != ["B", "E"]:
            print(f"FAIL 围栏: {got_out}", file=sys.stderr)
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
        for text, want_out in (("    ~~~\n\nB\n", ["    ~~~", "", "B"]), ("~~~\n    ~~~\nA\n~~~\nB\n", ["B"])):
            if outside(text) != want_out:
                print(f"FAIL 四空格 ~~~ 不是围栏: {outside(text)}", file=sys.stderr)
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
    ap = argparse.ArgumentParser(description="health-lint v1 (9/11 rules)")
    ap.add_argument("--target", default=".", help="项目根（含 docs/devdocs/）")
    ap.add_argument("--fix", metavar="RULE_ID", help="仅运行指定 rule")
    ap.add_argument("--selftest", action="store_true", help="跑内置夹具自检")
    ap.add_argument("--skills-dir", metavar="DIR",
                    help="改扫 skill 库，跑 flag/dangling-reference 与 skill/* 五条（⛔ 与 --target 的 project-scope rule 互斥）")
    ap.add_argument("--report", choices=["drift"],
                    help="查询模式：spec_version 四态（current/drift/legacy/ahead），YAML；全 current 退出 0 否则 1（⛔ 与 --skills-dir 互斥）")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if args.report is not None and args.skills_dir is not None:
        print("--report、--skills-dir 互斥", file=sys.stderr)
        return 2

    if args.report:
        plugin_skills = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        rep = drift_report(os.path.abspath(args.target), plugin_skills)
        sys.stdout.write(drift_yaml(rep))
        c = rep["counts"]
        return 0 if c["drift"] + c["legacy"] + c["ahead"] == 0 else 1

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

    try:
        findings = scan_layout(root, devdocs, load_layout())
    except RuntimeError as e:
        print(f"layout/clause-unavailable: {e}", file=sys.stderr)
        return 3

    if args.fix:
        findings = [f for f in findings if f["rule_id"] == args.fix]

    emit(findings)

    sys.stdout.flush()
    blockers = sum(1 for f in findings if f["severity"] == "blocker")
    warnings = len(findings) - blockers
    print(f"\n# project scan | blocker={blockers} warning={warnings}", file=sys.stderr)
    print("# not_implemented(v1): design/adr-only-revision, submodule/pointer-drift", file=sys.stderr)
    return 2 if blockers else (1 if warnings else 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"lint error: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(3)
