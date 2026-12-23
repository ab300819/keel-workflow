# skill 合并（替代原 M2 精简）

> 状态：已实施（3.13.0–3.16.0，constraints v29–v31）· 2026-12-23 · 基线 HEAD 4243db8（分支 refactor/skill-merge）· 设计 Codex 五轮 PASS；4 段实施各经 Codex 审 diff 两轮 PASS，全分支终审 1 条已修；段 3 入口按用户决定改名 standards
> 本稿只写设计，不改 skill、脚本。改动位置一律用「函数名 / 章节标题 / 表行的 rule_id / 原文片段」定位；括注的行号以 4243db8 为准，只作参考，前一段删改后会漂。

## 为什么

用户原话（逐字）：

> 1. 拆分任务，排计划或设计里程碑，要根据MVP原则
> 2. 确定的逻辑和规则使用工具保证，而不是依赖模型解释执行
> 3. 单一职责，同一件事或同一类事不能由两个几以上的skill操作，否则会打架

并问「真的还需要这么多 skill？」。M1（消除打架）已合入（3.12.0，constraints v28）。本稿替代原 M2（精简）：能合并的 skill 合并，合并时顺手瘦身。M3（交工具）不在本稿范围。

## 目标 / 非目标 / 反目标

**目标**

- skill 数 21 → 17：删 `onboard`、`feature`、`testing-guide`、`doc-organization` 四个目录（`ls skills | grep -v shared | wc -l` 现为 21）。
- 删 `docs/devdocs/00-context.md` 与 `.claude/rules/devdocs-state.md` 两个产物及其全部配套机制；「一眼看到进度」改由 SessionStart hook 从台账现算注入。
- 合并后每个被删名字在现役文件里只剩下文逐条核准的行，并由 health-lint `skill/retired-term` 词表守住 skill 库，不靠人记。
- 完成剩余精简项 S-02、S-03、S-04、S-05、S-06、S-08、S-09、S-10、S-11、P3-15。

**非目标**

- 不合并写代码这一组 skill（dev-workflow、dev-flow、bugfix、refactor），只让 bugfix、refactor 的执行部分引用 `skills/shared/card-flow.md`。
- `code-self-describe`、`backlog` 保留不并。
- 不做 M3（`--next-id` 等新工具）；编号推导命令只搬家，不改写成工具；不新增仓库内的检查工具（链接检查用验证节里的一次性命令）。
- 历史文档不改：`docs/superpowers/**`（3b 设计稿一句补注除外）、`agents/tasks/**`、`docs/audits/**`、`spec/**`、`docs/architecture.md` 的「## 决策记录索引」节与「### 6 大治理原则 —— 达成盘点（2026-08-31 复盘）」节。

**反目标**（能跑但算失败）

- 合并后同一规则又出现两处：功能档位判定表在 pipeline SKILL.md 与 `feature-flow.md` 各写一份；测试阈值数字在 `standards/references/testing.md` 之外的非模板文件里出现；bugfix 简单流程的插槽取值同时写在 card-flow 与 bugfix。
- 任一 SKILL.md > 500 行或正文 > 24000 字节（`skill/size-cap` 报出）。合并后的 `standards/SKILL.md` 若把三个维度正文都塞进来必超（现 code-quality 正文 20,214 字节、testing-guide 8,677、doc-organization 4,526）。
- 留旧名别名 skill、留「原 xxx 已并入」的历史散文在规格正文里（README 的改名说明一行除外）。
- 为补删除留下的空而往规格里加新规则文字；为遗留文件处理新造 hook 事件或检测通道（只在现有 `session_start` 里加一行，见 1.3）。
- 进度摘要变成第二份台账：hook 写文件、缓存结果、或自定状态口径；台账读不全时照样报进度。
- 搬迁文件后留断链或断锚点。

## 约束

- 遵守 AGENTS.md：一条规则只写一处，先收回真源再删副本；过程保证靠工具；外科式；SKILL.md ≤ 500 行且正文 ≤ 24000 字节。
- 每段单独提交、单独升版本（`.claude-plugin/plugin.json` 与根 `plugin.json` 的 `version` 同步）、单独请 Codex 审 diff。
- 改 `*.py` 后跑 `bash scripts/check-python.sh`；改 `skills/shared/scripts/checks/` 或 `adapters/` 后跑 `bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh` 与各 `adapters/<client>/test.*`。
- `constraints.md` 的规则内容有增删时升 `spec_version`；只改指针（链接路径、skill 名）不升。`spec_version_notes` 不写退役词原文（否则被本段新增的 `skill/retired-term` 词条报出）。

## Approaches

| 方案 | 做法 | 取舍 |
|---|---|---|
| **A（选定）** | 一份设计稿覆盖全部，实施分 4 段 | 组间交叉点（`full-mode-steps.md` 段 2 搬家、段 3 改它的测试规范引用；refactor 阈值在段 3 迁、段 4 只压篇幅；S-05 锚点段 2 后换文件）在一处定清；每段 diff 可审 |
| B | 每组各出设计 | 组间交叉易各定各的，同一文件被两份设计稿给出不同改法 |
| C | 一次性实施 | diff 过大，Codex 审不透，出错难定位到组 |

## 已定决策

用户拍板：

1. 推进方式：方案 A，4 段，每段单独提交、升版本、Codex 审 diff。
2. 段 1：onboard 并入 agent-memory；删 `00-context.md` 与 `devdocs-state.md` 及全部配套机制（health-lint 4 条 `state/*` 规则、hook 探针、K3/K4 载体登记、`readonly/onboard-update-mode`、agent-memory 写状态文件的步骤与模板、pipeline/retrofit 的窄例外、布局清单登记、retrofit 模板里指向 00-context 的部分）；编号推导命令搬到 `skills/requirements/references/incremental-mode.md`；constraints 升 v29；3b 设计稿补一句。
3. 段 1 追加：用现有 SessionStart hook（`keellib/events.py` 的 `session_start`）从任务台账现算并注入一行进度摘要，复用 `task list` / `--ready` 的逻辑；无 devdocs 或无可报内容时不输出；OpenCode 维持现状；错误静默。进度的唯一权威仍是台账。
4. 段 2：feature 并入 pipeline；`full-mode-steps.md`、`feature-log-template.md` 迁入 pipeline；allowed-tools 取并集；pipeline description 覆盖原 feature 用途；全仓 `/feature` 改指 pipeline 的功能流程。
5. 段 3：规范知识统一入口改名为 `standards`（`skills/code-quality` 目录改名，用户 2026-12-23 决定，取代原「沿用 code-quality」），吸收 testing-guide 与 doc-organization；入口只作索引，SKILL.md 只放路由与跨维度共用内容（反馈分级等），代码、测试、技术文档三个维度各一份 reference 按需加载；description 写明「规范」（代码、测试、技术文档）；以后新增规范维度时加一份 reference 加一行路由，本次不预建空维度；删 testing-guide 通用模板，保留约 1,000–1,500 行。
6. 段 4：bugfix、refactor 执行部分改为引用 card-flow；做 S-02、S-03、S-04、S-05、S-06、S-10、S-11、P3-15（S-01 由段 1 解决，S-07 已并入 M1，S-08/S-09 归段 3）。
7. 不留旧名别名 skill；合并后 description 写清原用途。

协调者决定（代用户定，已告知用户）：

8. agent-memory 读取模式读 AGENTS.md、其「详细文档」节指向的 02 「## 2. 架构概览」节（存在时）、`.keel/bin/keel task list`。原 00-context 的架构 / 核心模块 / 核心接口 / 目录结构不丢：keel 项目归 02 系统设计，非 keel 项目归模块级 CLAUDE.md（code-self-describe）。
9. card-flow 开头的共用方从「dev-workflow 与 dev-flow」补为四个：dev-workflow、dev-flow、bugfix、refactor（段 4）。

用户决定（2026-12-23 答复原三项待定）：

10. close 收尾最后一步由「onboard 更新上下文」改为「agent-memory 更新 AGENTS.md」（1.4 pipeline 表行）。
11. 已有项目遗留的 `docs/devdocs/00-context.md` 与 `.claude/rules/devdocs-state.md`：由 SessionStart hook 检测，存在时提示一行「旧版文件已不维护，建议删除」，不自动删，直到用户删掉；复用段 1 已改的 `session_start` 路径，不新造机制（1.3）。
12. 没拆任务卡的阶段 hook 不给进度提示，状态靠 01 / 02 文件与 git，不加代码（1.2「何时输出」）。

## 共用工具与命令

### `skill/retired-term` 词表

每段删一个名字，就在 `skills/pipeline/scripts/health-lint.py` 的 `RETIRED_TERMS` 列表末尾加一条，`health-lint --skills-dir skills` 以后会在 skill 库里报出写回来的旧名。不另写规格文字。基线：`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills` 现为 `blocker=0 warning=0`，每段结束仍须如此。

| 段 | 新增条目（正则, 理由） |
|---|---|
| 1 | `r"devdocs-state\|00-context\|(?<![A-Za-z-])onboard(?![A-Za-z-])"`, `"onboard 已并入 agent-memory；旧上下文产物已删除，进度看台账"`；`r"state/(total-size-cap\|line-length-cap\|forbidden-content\|max-id-stale)"`, `"该组规则已随旧状态文件删除"` |
| 2 | `r"(?<![\w/-])/feature(?![\w-])\|\.\./feature/\|skill: feature"`, `"已并入 pipeline 的功能流程"` |
| 3 | `r"testing-guide\|doc-organization\|code-quality"`, `"已并入或改名为 standards（代码 / 测试 / 技术文档规范）"` |
| 4 | `r"\[新增\]\|\[现状\]"`, `"constraints 的两类标记已删除"` |

skill 库 Markdown 里确需写出旧名的只有段 1 布局清单保留的 `00-context.md` 废弃登记行（见 1.3），豁免注释放在该行第二列内（`_ROW_RE` 要求行以 `|` 结尾，注释放行尾会让 `load_layout` 漏掉这一行；放第二列已在 `/tmp` 副本上实跑 `load_layout`，51 行照常解析）。Python 代码不在 `skill/retired-term` 扫描范围内（只扫 `.md`）。各段 `spec_version_notes` 只写含义，不写上表命中的原文。selftest 的 `"skill/retired-term": 3` 来自夹具，新词不在夹具里，不变。

### 现役残留检查（各段验证节引用）

现役路径固定为：`README.md AGENTS.md adapters scripts skills docs/workflows.md docs/architecture.md .claude-plugin plugin.json package.json .agents`。命中后只按内容滤掉四类已核准行：`RETIRED_TERMS` 的条目（以四个空格加 `(r"` 开头）、带 retired-term 豁免注释的行、README 里含「并入」的改名说明行、`test_gates.py` 里 `assertFalse(gates.is_carrier(".claude/rules/devdocs-state.md"))` 这条负向回归断言（段 1 保留，证明旧状态文件不再是载体）。各段给出改前、改后的期望。

### 一次性链接检查（不入库）

```bash
bash -c 'mkdir -p /tmp/keel-linkchk && cat > /tmp/keel-linkchk/linkchk.py <<"PY"
import os, re, sys
LINK = re.compile(r"\]\(([^)\s]+)\)")
def slug(h):
    h = re.sub(r"<[^>]+>", "", h.strip().lower())
    return re.sub(r"[^\w\- ]", "", h).replace(" ", "-")
def anchors(p):
    out, fence = set(), False
    for ln in open(p, encoding="utf-8"):
        if ln.lstrip().startswith("```"): fence = not fence; continue
        m = None if fence else re.match(r"#{1,6}\s+(.*?)\s*#*\s*$", ln)
        if m: out.add(slug(m.group(1)))
    return out
bad = 0
for f in sys.argv[1:]:
    fence = False
    for i, ln in enumerate(open(f, encoding="utf-8"), 1):
        if ln.lstrip().startswith("```"): fence = not fence; continue
        if fence: continue
        for t in LINK.findall(ln):
            if re.match(r"[a-z]+:", t): continue
            path, _, frag = t.partition("#")
            tgt = os.path.normpath(os.path.join(os.path.dirname(f), path)) if path else f
            if not os.path.exists(tgt): print(f"{f}:{i}: 文件不存在 {t}"); bad += 1; continue
            if frag and tgt.endswith(".md") and frag not in anchors(tgt): print(f"{f}:{i}: 锚点不存在 {t}"); bad += 1
print(f"# {bad} 处断链", file=sys.stderr); sys.exit(1 if bad else 0)
PY
cd /Users/mason/Projects/skills/keel-workflow && python3 -I /tmp/keel-linkchk/linkchk.py $(git ls-files "skills/*.md" | grep -v fixtures) README.md AGENTS.md docs/architecture.md docs/workflows.md adapters/README.md'
```

改前（4243db8 实跑）：`# 0 处断链`，退出 0。每段改后期望相同。它解析每个实际的相对 Markdown 链接与 `#锚点`（按 GitHub 规则算标题 slug），补上 `skill/dead-link` 不查锚点、跳过 templates/ 的缺口。新建文件未提交前用 `git add -N` 让 `git ls-files` 列出。

---

## 段 1：onboard 并入 agent-memory；删 00-context 与 devdocs-state；SessionStart 注入进度

版本：3.12.0 → **3.13.0**；constraints v28 → **v29**（`spec_version_notes` 顶加：「v29 = skill 合并段 1：移除旧上下文产物及其专属检查；三层分离的症状规则改指 K3 / K4」）。

### 1.1 为什么能删

| 产物里的内容 | 真源 |
|---|---|
| 项目概述、技术栈、运行命令、约定 | AGENTS.md（agent-memory 维护） |
| 架构图、核心模块、核心接口、目录结构 | keel 项目：02 系统设计「## 2. 架构概览」「## 4. 模块设计」「## 5. 核心接口」；非 keel 项目：模块级 CLAUDE.md（code-self-describe） |
| 进度、待办、下一步 | 任务台账：`.keel/bin/keel task list` / `--ready`；会话开始由 1.2 的 hook 注入一行 |
| 需求摘要 | 01 |
| 编号最大值 | 资源文件现扫（状态模板自称「不是编号权威」「允许滞后」） |
| 未提交改动、提交风格 | git |
| 文档索引 | `skills/shared/devdocs-layout.md` + `ls docs/devdocs` |

### 1.2 SessionStart 进度摘要

- **改哪里**：`keellib/tasks.py` 新增 `progress_line(project) -> str`；把 `list_lines` 里「待开发且依赖都在 `READY_DEP_STATES`」的判定抽成 `_ready(t, tasks) -> bool`，`list_lines(ready=True)` 与 `progress_line` 共用；`list_lines` 对缺失依赖打 stderr 的行为不变，`progress_line` 不打任何 stderr。`keellib/events.py` 的 `session_start` 在 `project is not None` 时调用它，放在 shim 与 devdocs-layout 提示之间：`_result(False, shim, progress, _check("devdocs-layout", root))`。
- **何时输出**：同时满足才输出——`project.is_migrated()` 为真；`tasks.load_all` 返回的 `bad` 为空（有读不了的卡就不报，台账不完整时不给可能误导的进度）；任务集非空（无卡时直接返回空串，批量断点也不报）；进行中、可开工、批量断点三类至少一类非空。否则返回空串。没拆任务卡的阶段（需求、设计期）因此不提示，状态看 01 / 02 文件与 git。
- **触发**：Claude Code 的 SessionStart 未设 matcher（`adapters/claude/hooks.json`），开会话、resume、clear、压缩后都会触发。Codex / agy / Pi 以各端为准，实施时核对；OpenCode `setup` 无注入通道，维持现状。
- **格式**（一行，≤ 200 字符，每类最多列 3 个编号，超出写「另有 N 张」，无某类时省略该分句）：

  ```text
  keel 进度（台账现算，详情 .keel/bin/keel task list）：进行中 T-3、T-7；可开工 T-9、T-12、T-15，另有 2 张；有批量断点 docs/devdocs/.batch-checkpoint.json
  ```

  批量断点只判 `docs/devdocs/.batch-checkpoint.json` 是否存在（布局清单已登记），不读内容。状态名取 `schema.TASK_STATUSES`。
- **错误**：`progress_line` 抛异常时 `session_start` 捕获，`log_error(project, "session-start", e, client)` 记 hook-error，本段为空，shim 与 layout 提示照常；整体仍由 `main()` 静默放行。
- **不做**：不写文件、不缓存。
- **测试**（`skills/shared/scripts/tests/test_events.py` 与 `test_tasks.py`）：
  1. 已迁移，T-1 进行中、T-2 待开发依赖 T-1、T-3 待开发无依赖 → message 含 `进行中 T-1`、`可开工 T-3`，不含 `T-2`。
  2. 已迁移、无任务 → message 不含 `keel 进度`。
  3. 已迁移、无任务、有 `.batch-checkpoint.json` → 不含 `keel 进度`。另一例：只有一张 `已完成` 的 T-1、有 `.batch-checkpoint.json` → 含 `批量断点`。
  4. 可开工 5 张 → 列 3 个编号并含 `另有 2 张`，该行 ≤ 200 字符。
  5. 一张好卡 + 一张内容不是 JSON 的卡 → 不含 `keel 进度`。
  6. 未迁移项目：复用 `test_session_start_writes_shim_and_layout` 的夹具（`make_unmigrated()` 后写入 `spec_version: tasks.v2` 的 04，使 `needs_migration()` 为真）+ 有 `.batch-checkpoint.json` → 含 `install.UNMIGRATED`，不含 `keel 进度`。
  7. 进程内调用 `events.session_start`，用 `unittest.mock.patch` 让 `tasks.progress_line` 抛错，项目里放 `docs/devdocs/stray.txt` 使 devdocs-layout 必有提示 → message 含 `devdocs-layout`、不含 `keel 进度`，hook-error 日志多一条。（已迁移项目 shim 正常时 `install_shim` 返回空串，所以断言 layout 提示而不是 shim。）
  8. T-1 待开发依赖不存在的 T-99：`test_tasks.py` 现有 `test_list_ready_missing_dep_reported`（`task list --ready` 的 stderr 含「不在台账」）保留不改；新增同一输入走 `keel.py event session-start`，断言进程 stderr 为空。
  - adapter：`adapters/claude/test.sh`、`adapters/codex/test.sh` 各加一例「已迁移且有进行中卡 → session-start 输出含 `keel 进度`」；`adapters/agy/test.sh` 加一例断言 `injectSteps` 内容含 `keel 进度`；`adapters/pi/test.mjs` 加一例断言 `sendMessage` 内容含 `keel 进度`。
  - 既有 session-start 用例的夹具若有可开工卡（`test_events.py` 的 `migrated()` 会建 T-1），按新行为改期望，⛔ 不改夹具绕开。
- **文档**：`adapters/README.md` 的「垫片」行下加一行「台账进度 \| 用户 keel 项目 \| session-start \| 现算进行中 / 可开工 / 批量断点，一行；台账不完整时不报」；OpenCode 说明句里「session-start 的提示（…）丢弃」括号内加「进度摘要」。

### 1.3 遗留文件（已有用户项目）

- **改哪里**：`keellib/events.py` 加模块常量 `LEGACY = ("docs/devdocs/00-context.md", ".claude/rules/devdocs-state.md")`（写在一行）与 `_legacy_line(root) -> str`：列出 `root` 下实际存在的那几个，输出「旧版文件已不维护，建议删除：<路径，用「、」连接>」；都不存在时返回空串。`session_start` 在 `project is not None` 时调用，放在进度行之后：`_result(False, shim, progress, legacy, _check("devdocs-layout", root))`。不删文件、不写标记，用户删掉后自然不再提示。
- **不叠加待分类提示**：`00-context.md` 若从布局清单删登记行，`layout/unknown-path` 会经同一个 hook 再报一次「待分类路径」。选择保留登记、改为废弃行（先例是同清单的 `.health-report.md` 行），由 `_legacy_line` 单独负责提示：清单行改为 ``| `00-context.md` | 已废弃（旧版产物，会话启动提示删除）<!-- health-lint-disable-line skill/retired-term --> | — |``。不选另一种（删登记、hook 只提示 `devdocs-state.md`）的原因：两份文件提示措辞不同，而且「待分类」会把用户引去健康回扫的归属决策，绕远。 已知边角：旧 `00-context.md` 超过布局体积上限时，layout 检查还会额外出一条 `layout/size-cap` 提示；删除文件后两条一起消失，可接受，不加代码排除。
- **测试**（`test_events.py`，用例里写路径取 `events.LEGACY[i]`，不写字面量）：
  9. 已迁移、有 `LEGACY[0]` → message 含 `旧版文件已不维护，建议删除` 与该路径，且不含 `待分类路径`（证明 layout 不重复报）。
  10. 已迁移、有 `LEGACY[1]` → message 含该提示与该路径。
  11. 已迁移、两文件都不存在 → message 不含 `旧版文件已不维护`。
- agent-memory 不再写任何遗留文件文字；README 改名说明行写「旧文件可删」。

### 1.4 改动清单

**删除**：`skills/onboard/SKILL.md`（401 行）、`skills/onboard/references/realign.md`（33 行）、`skills/agent-memory/templates/devdocs-state-template.md`（163 行；先把「## 编号最大值的推导」节的 F/REQ/AC 命令块与其后 ⛔ 裸 grep 说明搬走）。

**修改**（引用来源：现役残留检查的模式 `onboard|00-context|devdocs-state` 与 `state/(total-size-cap|line-length-cap|forbidden-content|max-id-stale)|state-size|state-forbidden`，共 26 个文件；另加 1.2、1.3 的代码与测试）

| 文件 · 位置 | 处理 |
|---|---|
| `agent-memory/SKILL.md` description | → 「创建、同步、精简或读取项目 AGENTS.md / CLAUDE.md；接手项目、交接或切换 AI 工具时读取项目上下文。模块自描述用 code-self-describe。」 |
| 同文件「## 按需参考」devdocs-state 模板一条 | 删 |
| 同文件「## 运行模式」原话分流句与模式表 | 加「读取」：原话「先看看项目」「接手」「交接」→ 读取；表行「读取 \| 读 AGENTS.md、「详细文档」节指向的 02「## 2. 架构概览」（存在时）、`.keel/bin/keel task list`（有 `docs/devdocs/` 时） \| ❌ 不写 \| 接手项目、切换工具」。「更新」行删「+ devdocs-state.md（仅 keel）」 |
| 同文件「### keel 增强提取」表「编号状态」行；「## 更新模式工作流程」步骤 2 的「编号状态」分支 | 删 |
| 同文件「## 更新模式工作流程」步骤 5、步骤 6，及其后「baseline 文件」到「设计意图」各段 | 删 |
| 同文件「### 分流规则」「编号状态」行；「## 输出文件」的「### .claude/rules/devdocs-state.md」小节；「### 内容约束」两条 devdocs-state；「### 操作约束」「不生成/不修改 00-context.md」；「## Skill 协作」整节；「## 模板引用」编号状态模板一条 | 删 |
| `agent-memory/templates/memory-template.md` 工作流路由「台账状态…」条 | 删「`00-context.md` 只经 `/onboard` 更新,不手工编辑」分句（渲染进用户 AGENTS.md） |
| `pipeline/SKILL.md` 场景表 `close` 行 | 委托列「sync（追溯与审计、沉淀经验）→ onboard 更新上下文」→「sync（追溯与审计、沉淀经验）→ agent-memory 更新 AGENTS.md」；摘要列「更新后的上下文摘要」→「AGENTS.md 差异」 |
| 同文件「### 现场检查」首句「优先用 24 小时内更新的 00-context.md…」 | 删该句 |
| 同文件「### 新项目」委托 agent-memory 一条 | 删「及 .claude/rules/devdocs-state.md」 |
| 同文件「## 下一步」 | 「请 onboard 只读加载上下文」→「请 agent-memory 读取上下文」 |
| `pipeline/references/realign.md` 分组说明与旁路顺序 | 删 onboard |
| 同文件「## Dry-run 样例」假想场景与两张表 | 示例里的 `00-context.md` 换成 `05-insights.md`（版本号写法照该节「示意」说明，不复述常量） |
| `pipeline/references/health-lint-implementation.md` 开头说明 | 「16 条 rule：11 条 project scope（devdocs-state 膨胀 / 陈旧、死链…）」→「12 条 rule：7 条 project scope（死链、自造编号前缀、布局清单一致性）」；「14 条的判定以脚本为准」→「10 条」 |
| 同文件「## Rule 集」标题与表 | 标题 →「Rule 集（12 条）」；删 rule_id 为 `state/total-size-cap`、`state/line-length-cap`、`state/forbidden-content`、`state/max-id-stale` 的四行；表后说明「不在文档健康回扫的 11 条之内」→「7 条」 |
| 同文件「## 怎么跑」 | 入口表「project scope 中脚本已实现的 9 条」→「5 条」；`--changed-only` 行「⚠️ `state/*` 与 `layout/*` 始终全量」→「⚠️ `layout/*` 始终全量」；删「`.claude/rules/devdocs-state.md` 不存在时…」一条 |
| 同文件「### `state/total-size-cap`」「### `state/line-length-cap`」「### `state/forbidden-content`」「### `state/max-id-stale`」四节 | 删 |
| 同文件「### `health/dead-link`」里「⛔ 不读 `devdocs-state.md` 的当前最大…」一句 | 删 |
| 同文件「## Baseline 与增量扫描」 | 「--since-baseline 只对下列 rule 过滤，其余（…）每次全报」括号改为「`layout/*`」；「### Delta 计算规则」删 `state/total-size-cap`、`state/forbidden-content` 两条 |
| `pipeline/references/realign-scope-health.md` 推/拉说明 | 「11 条 lint rule 中 9 条」→「7 条中 5 条」；hook 命中清单删两条 `state/*` |
| 同文件引用关系表 devdocs-state-template 行；扫描对象表 `.claude/rules/devdocs-state.md` 行 | 删 |
| 同文件维度表 c 行与其后「原维度 d…」说明 | c 行检查内容只留「布局清单体积上限」，rule 只留 `layout/size-cap`；说明里「编号文件结构 + `state/*` 症状规则部分承载」→「编号文件结构 + keel K3 / K4 部分承载」 |
| 同文件「### 执行步骤」第 4 步 `state/*` 一条；「### 报告内容」`c_oversize` 的 `rule_id` | 删该条；rule_id 改 `layout/size-cap` |
| 同文件「## AskUserQuestion 触发点」「归档目标」「state prose 修剪」两行 | 删 |
| 同文件「#### Phase 2：维度 c 自动归档（state-size / size-cap）」 | 整节删；Phase 3、4 改号为 2、3（全仓无指向 Phase 3/4 的锚点链接；指向 Phase 2 的唯一链接在将删的 `state/total-size-cap` 节里） |
| `pipeline/scripts/health-lint.py` 模块 docstring | 「（v1，14/16 条）」→「10/12」；project scope 列表删 4 个 `state/*` |
| 同文件 `FORBIDDEN`、`SIZE_WARN, SIZE_BLOCK` 常量；`scan_state` 函数（到其 `return fs, False` 为止） | 删。⛔ 紧随其后的 `DISABLE`、`FLAGREF_RE` 属 `scan_skill_flags`，保留 |
| 同文件 `SIZE_DELTA_IGNORE` | 删（只在 `apply_baseline` 的 state 分支用） |
| 同文件 `write_baseline` | 删写 `state/total-size-cap`（`devdocs_state_size_bytes`）与 `state/forbidden-content`（`count`、`lines`）两段及取值的局部变量；schema 名 `health-baseline.v1` 不变 |
| 同文件 `read_baseline` | 不再要求 `devdocs_state_size_bytes` 与 `lines`；旧文件里多出的这两段忽略，⛔ 不判 corrupt；返回值去掉 `size`、`forbidden` |
| 同文件 `apply_baseline` | 删 `state/total-size-cap`、`state/forbidden-content` 两个分支 |
| 同文件 `scan_project` | 只删末尾「# ---- state/* ----」注释与其下三行（取 `state_path`、调 `scan_state`、`findings += sf`）；⛔ 保留 `return findings` 与 `derived_caps`（死链 `out-of-range` 分类在用）；「Phase A」注释里「⛔ 不从 devdocs-state.md 取上界」括注删 |
| 同文件 `selftest` | 删 state 夹具（写 `devdocs-state.md` 那段）、`want` 里三个 `state/*` 计数、`apply_baseline` 严重度升级两例（`esc`、`noop`）；保留两条畸形 baseline 用例（它们仍因列表未闭合、引号未闭合而畸形）；新增一例「旧格式有效 baseline（含 `devdocs_state_size_bytes`、`lines`）→ `read_baseline` 不判 corrupt，`dead` 集合正确」 |
| 同文件 `main` 末尾 stderr 汇总 | 删 `devdocs-state.md: not_applicable` 分支；argparse description「(14/16 rules)」→「(10/12 rules)」 |
| 同文件顶部 `from keellib.gates import …` | 删后 ruff 报未用的名字（`LINE_CAP`、`line_too_long`）一并删，`SIZE_CAP` 保留 |
| 同文件 `RETIRED_TERMS` | 加段 1 两条 |
| `requirements/SKILL.md` 衔接段 | 删「onboard 提取背景摘要。」 |
| `requirements/references/incremental-mode.md`「## 编号扫描」 | 链接「状态模板中的 F / REQ / AC 命令」改为本节内的命令块：搬入 F/REQ/AC 推导循环与 ⛔ 裸 grep 说明；T、ADR 两行不搬（T 由 `keel task add` 分配；ADR 取号在 `system-design/templates/design-template.md` 的 ADR 节） |
| `retrofit/SKILL.md` description | 「了解项目上下文用 onboard」→「了解项目上下文用 agent-memory」 |
| 同文件基线判定说明「允许有 05-bugfix-log.md、00-context.md 等」 | 删 `00-context.md` |
| 同文件「基线只记录重扫代码无法重建的信息」段 | 「当前进度 / 待办归 `docs/devdocs/00-context.md`」→「归任务台账（`.keel/bin/keel task list`）」 |
| 同文件阶段边界约束 Write 窄例外 | 删 `.claude/rules/devdocs-state.md` 一项 |
| 同文件「⛔ 不得出现当前分支 / 未提交改动…」 | 「分支与未提交改动 → `00-context.md`」→「看 git」 |
| `retrofit/references/codebase-insight.md` 首段与消费方表 | 首段删「onboard、」；表删 onboard 行 |
| `retrofit/references/realign.md`「派生 vs 原生」句 | 删「与 `00-context.md`」 |
| `retrofit/templates/baseline-template.md` 三处指向 `00-context.md` | 「当前进度 / 待办」「当前在做什么、下一步」→ 台账；「当前分支 / 未提交改动」→ git |
| `shared/constraints.md` `readonly/onboard-read-mode`、`readonly/onboard-update-mode` | 两条删（读取模式不写由 agent-memory 模式表一处说明） |
| 同文件 §9 三层表「执行层」行 | 删 `+ .claude/rules/devdocs-state.md` |
| 同文件 §9「三层分离靠人工审查把关…」句 | 「部分退化症状由 `state/total-size-cap`、`state/line-length-cap` 捕捉」→「部分退化症状由 keel K3 / K4（状态载体超长行与超体积）当场拦」 |
| 同文件 `id-reference-check` 白名单说明 | 删「`state/max-id-stale` 不推上界」分句 |
| 同文件 keel 工具 K3 / K4 载体列表 | 删 `00-context.md`、`.claude/rules/devdocs-state.md` |
| 同文件 frontmatter | v29 + notes（见段首） |
| `shared/devdocs-layout.md` 头部消费方 | 删「`onboard` §8（生成文档索引）」 |
| 同文件清单 `00-context.md` 行 | 改为废弃行（原文见 1.3「不叠加待分类提示」） |
| 同文件「⚠️ 资源目录形态的声明来源目前只有 …devdocs-state-template.md」 | →「资源目录形态由本清单登记；四个生产方 skill（system-design / requirements / bugfix / backlog）正文未声明该形态，已知缺口，⛔ 本清单不代表生产方已支持」 |
| `shared/scripts/checks/devdocs-layout` | 删注释「本 hook 也承担原 pipeline 路由时的健康探针（devdocs-state.md 体积与超长行）」及「无 baseline 时…」注释中的体积说明；计数正则去掉 `state/total-size-cap`、`state/line-length-cap`；删 `SIZE`、`LONG` 两个计数与两条 `DETAIL` 文案 |
| `shared/scripts/checks/test-checks.sh` | 删 `state_file` 函数与依赖它的用例（「layout 无 baseline 超长行提示」「layout 待分类路径与 state 同报」「layout baseline 下存量超长行仍提示」「layout 跨 40 KiB 升级照报体积」及 st2 里那条手写 FAIL 判断）。⛔ 保留「有效 baseline 经 hook 被消费」的正向路径，改成死链：① 旧格式——项目 01 引用 `AC-999`（无定义），手写一份旧格式 baseline（含 `devdocs_state_size_bytes`、`lines: []`、`refs: ["AC-999"]`）→ 输出不含「引用的编号无定义」也不含「baseline 不可读」；再加引用 `AC-998` → 含「1 处引用的编号无定义」；② 新格式——同样项目用新代码 `--baseline-init` 写快照，断言同①。st3「baseline 损坏时按全量报出」改为放 `stray.txt`，期望「1 个待分类路径；baseline 不可读」。末行用例数按实际执行的 `check` 次数改（现文件 `check "` 12 处、末行写 20，实施时数清再写） |
| `shared/scripts/keellib/gates.py` `CARRIER_GLOBS`、`_CARRIER_RE` | 删两个文件 |
| `shared/scripts/tests/test_gates.py` `test_k3_not_carrier_and_no_head` | `assertTrue(is_carrier(".claude/rules/devdocs-state.md"))` → `assertFalse` |
| 同文件 `test_k4` | `docs/devdocs/00-context.md` 换成 `docs/devdocs/04-dev-tasks-p01.md` |
| `keellib/tasks.py`、`keellib/events.py`、`tests/test_events.py`、`tests/test_tasks.py`、4 个 adapter 测试、`adapters/README.md` | 见 1.2、1.3；`adapters/README.md` 的 `checks/devdocs-layout` 行删两条 `state/*`，「台账进度」行下再加一行「旧版文件提示 \| 用户 keel 项目 \| session-start \| 旧版上下文与状态文件仍在时提示一行建议删除，不删文件」 |
| `sync/SKILL.md` 子 Agent 摘要段 | 「沉淀后是 onboard」→「沉淀后是 agent-memory（更新）」 |
| `sync/references/compound.md` 末段 | 「下一步通常是 onboard 更新上下文」→「agent-memory 更新记忆文件」 |
| `verify/references/schema-drift.md` 产物表 `00-context.md` 行 | 删 |
| `AGENTS.md`「## 架构与分发」首条 | 举例路径删 `.claude/rules/devdocs-state.md` |
| `README.md`「共 21 个 skill」 | → 20 |
| `README.md` 选择表「接手项目，快速了解」行、例 3 的 `/onboard` 行、主入口表「项目上下文」行 | → `/agent-memory`，说「先看看项目」；主入口表该行删（agent-memory 在「自描述 / 记忆」行） |
| `README.md`「dev-tasks 并入 system-design…」行 | 追加「onboard 并入 agent-memory（`00-context.md`、`.claude/rules/devdocs-state.md` 不再生成，旧文件可删）」 |
| `docs/architecture.md`「### 治理盲区主动审查（scope=health）」维度表 c 行、其后「原维度 d…」说明、「关键设计」前两条 | c 行 → `layout/size-cap`；说明里 `state/*` 症状规则 → keel K3 / K4；「16 条中 14 条」→「12 条中 10 条」；删「`devdocs-state.md` 模板硬化…」条 |
| 同文件「#### 已收敛 / internal-only」表 | 删 `/onboard --read/--update` 行；`/agent-memory …/--bypass-state-check` 行去掉 bypass 及「一次性豁免…」；最后一行删 `/onboard --realign`、 |
| 同文件「### 综合方案落地」表第 6 行 | 删「+ devdocs-state 模板硬化」 |
| 同文件「### §9 分层记忆：维护者规则」`layered-memory/symptom-rules` | 「`state/total-size-cap`、`state/line-length-cap`（执行状态膨胀塞爆一个文件）」→「keel K3 / K4（执行状态载体超长行、超体积）」 |
| 同文件「### id/scan-word-boundary 的依据与消费方」消费方句 | 删「+ `agent-memory` devdocs-state 模板（推导命令）」与「/ `state/max-id-stale`（上界推导）」，加「requirements 编号扫描（推导命令）」 |
| 同文件「#### 已标注语义差异点」`diff/readonly-generated-output` | 删「`onboard` 同时有读取与更新两种模式，…」半句 |
| 同文件「### 门禁四层防线与 state 布局」前「另两份 —— `onboard` §8 的硬编码表…」 | 删 onboard 半句 |
| `docs/superpowers/specs/2026-12-22-review-batch3b-realign-health-design.md` 状态行后 | 加一句：「后续：本稿 hook 里的两条状态文件探针随 [skill 合并](2026-12-22-skill-merge-design.md) 段 1 删除，其余改动不回滚。」 |
| `.claude-plugin/plugin.json`、`plugin.json` | 3.13.0 |

保留：`scripts/check-adapters.sh` 对 `.claude/rules/` 的豁免（health-lint 仍写 `.claude/rules/.health-baseline.yml`）；`docs/architecture.md` 达成盘点表与决策记录里的旧名。

### 1.5 验证

```bash
bash -c 'cd /Users/mason/Projects/skills/keel-workflow
P="README.md AGENTS.md adapters scripts skills docs/workflows.md docs/architecture.md .claude-plugin plugin.json package.json .agents"
live() { git grep -n -E "$1" -- $P | grep -v -e "^skills/pipeline/scripts/health-lint.py:[0-9]*:    (r\"" -e "skill/retired-term -->" -e "^README.md:[0-9]*:.*并入" -e "^skills/shared/scripts/tests/test_gates.py:[0-9]*:.*assertFalse(gates.is_carrier(\".claude/rules/devdocs-state.md\"))"; }
echo "--A"; live "onboard|00-context|devdocs-state" | cut -c1-60
echo "--B"; live "state/(total-size-cap|line-length-cap|forbidden-content|max-id-stale)|state-size|state-forbidden" | cut -c1-60
echo "--C"; ls skills | grep -v shared | wc -l
echo "--D"; test -e skills/onboard && echo LEFT; test -e skills/agent-memory/templates/devdocs-state-template.md && echo LEFT
echo "--E"; grep -c "for k in F REQ AC" skills/requirements/references/incremental-mode.md
echo "--F"; grep -c "progress_line" skills/shared/scripts/keellib/events.py skills/shared/scripts/keellib/tasks.py
echo "--G"; grep -c "^LEGACY = " skills/shared/scripts/keellib/events.py; grep -c "^| .00-context.md. | 已废弃" skills/shared/devdocs-layout.md
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills 2>&1 | tail -1
python3 skills/pipeline/scripts/health-lint.py --selftest >/dev/null 2>&1; echo selftest=$?'
```

| 段 | 改前（4243db8 实跑） | 改后期望 |
|---|---|---|
| A | 120 行 | 恰 2 行：`docs/architecture.md` 决策记录「retrofit 逆向推导 → 建立项目基线」条；`events.py` 的 `LEGACY = ` 行 |
| B | 65 行 | 恰 1 行：`docs/architecture.md` 达成盘点表「每次迭代蒸馏」行 |
| C | 21 | 20 |
| D | `LEFT` 两行 | 无输出 |
| E | 0 | 1 |
| F | 0、0 | 各 ≥ 1 |
| G | 0、0 | 1、1 |
| skills-dir | `blocker=0 warning=0` | 同 |
| selftest | 0 | 0 |

再跑：一次性链接检查（`# 0 处断链`）；`bash scripts/check-python.sh`；`bash scripts/check-adapters.sh`；`bash skills/shared/scripts/checks/test-checks.sh`；`bash adapters/claude/test.sh`、`bash adapters/codex/test.sh`、`bash adapters/agy/test.sh`、`node adapters/pi/test.mjs`、`node adapters/opencode/test.mjs`；`git diff --check`。全部退出 0。

---

## 段 2：feature 并入 pipeline

版本：3.13.0 → **3.14.0**；constraints v29 → **v30**（notes：「v30 = skill 合并段 2：按功能定向对齐的入口改为 pipeline 功能流程」）。

### 2.1 落点

| 原文件 | 去向 |
|---|---|
| `skills/feature/SKILL.md` 正文（「# 新功能」到「## 特殊情况」表） | 新文件 `skills/pipeline/references/feature-flow.md`。节标题原样保留（锚点 `#自动模式检测三档` 等不变）。删「## 子 Agent 摘要格式」节（并入 pipeline 摘要，见下）；删「新项目从头编排可交 pipeline，修缺陷交 bugfix。」一句 |
| `skills/feature/references/full-mode-steps.md` | `skills/pipeline/references/full-mode-steps.md` |
| `skills/feature/templates/feature-log-template.md` | `skills/pipeline/templates/feature-log-template.md` |

**出链重算**（文件从 skill 根下移一层到 `references/`）：

| feature-flow.md 里的原链接 | 改为 |
|---|---|
| `../shared/…`（握手、角色与验收、台账协议、流程走向判断、义务按档计算、M 标识登记、yaml-summary） | `../../shared/…` |
| `../requirements/…`、`../verify/…`、`../system-design/…` | `../../requirements/…`、`../../verify/…`、`../../system-design/…` |
| `../pipeline/references/realign.md` | `realign.md` |
| `../pipeline/SKILL.md#开发前后交接` | `../SKILL.md#开发前后交接` |
| `references/full-mode-steps.md`、`…#开发就绪`、`…#调度原则` | `full-mode-steps.md`、`full-mode-steps.md#开发就绪`、`full-mode-steps.md#调度原则` |

`full-mode-steps.md` 同在 `references/` 一层，`../../…` 出链不变；`../templates/feature-log-template.md` 随模板搬到 `pipeline/templates/` 仍成立。`feature-log-template.md` 里的 `01-requirements.md` 等链接按用户项目落点写，不变。

pipeline frontmatter：`allowed-tools` 加 `Edit`；`metadata.patterns` → `[pipeline, inversion]`；description → 「选择并编排 keel 的初始化、为已有项目追加或迭代功能、修复、验证、收尾、洞察、设计资产更新、暂缓任务与回扫流程。仅用于 keel 工作；已指定具体 skill 时直接使用它。」

去掉合并后多余的一跳：pipeline「### 开发前后交接」末段「委托 feature 时在握手 `task` 写明『文档对齐由 pipeline 后置 verify 完成』，避免重复委托」与 full-mode-steps Step 6 末句「握手 `task` 已写明…时跳过这一步」同时删，且 Step 6「开发成功后，深度模式再单独委托 verify，task 写『文档对齐』…」整句删：深度模式的文档对齐只由场景表的后置 verify 做一次。full-mode-steps「## 调度原则」里「dev-workflow 返回 `partial` 时，feature 也返回 `partial`，原样上传…」→「dev-workflow 返回 `partial` 时按 [委托与衔接](../SKILL.md#委托与衔接) 的 partial 规则停下」。

feature 私有摘要字段：`mode` 由 pipeline 的 `feature_mode` 承载；`milestones_pending` pipeline 已处理（「## 委托与衔接」partial 条）；`step_reached`、`dev_workflow_triggered` 由 `stages_completed` 表达，删。

### 2.2 改动清单

引用来源：`git grep -n -w feature`（现役 22 个文件，其中 7 个是英文词或取值，保留）。

| 文件 · 位置 | 处理 |
|---|---|
| `skills/feature/`（3 个文件） | 按 2.1 搬迁后删目录 |
| `pipeline/references/feature-flow.md`「## 轻量模式流程」首句 | 「Step 1–4 在 feature 内直接追加」→「轻量模式的 Step 1–4 由 pipeline 直接追加」 |
| `pipeline/SKILL.md` 场景表 `feature` 行 | 「→ feature（含开发就绪和开发）」→「→ [功能流程](references/feature-flow.md)（含开发就绪和开发）」 |
| 同文件「### 现场检查」表「有 00-baseline.md 且无 01～04」行 | 「新需求走 feature」→「新需求走功能流程」 |
| 同文件「### 开发前后交接」首段与末段 | 「轻量模式由 feature 直接追加」→「轻量模式由功能流程直接追加」；末段链接改 `references/feature-flow.md#自动模式检测三档`、`references/full-mode-steps.md`，删重复委托说明（2.1） |
| 同文件字段表 `feature_mode` 行 | 链接改 `references/feature-flow.md#自动模式检测三档` |
| `pipeline/references/realign.md` 首行说明 | 「交 feature、bugfix 按功能或缺陷编号定向对齐」→「按功能（pipeline 功能流程）或缺陷（bugfix）编号定向对齐」 |
| `bugfix/SKILL.md` 开头说明 | 「新功能交 feature」→「新功能交 pipeline（功能流程）」（同句后半段 4 改） |
| `dev-workflow/references/realign.md`「只接编排层握手」条 | 「feature（按 F）」→「pipeline 功能流程（按 F）」 |
| `requirements/SKILL.md` 衔接段两处 | 「feature 和 bugfix 可委托追加需求」→「pipeline 功能流程和 bugfix 可委托追加需求」；「由 feature 发起首个需求」→「由 pipeline 功能流程发起首个需求」 |
| `requirements/references/context-mode.md`「⛔ 此时不得创建 01」 | 「由首次 `/feature` 创建」→「由首次功能流程（`/pipeline` 加功能）创建」 |
| `requirements/references/external-insights.md` 下游列举与架构变更判断 | 「下游（feature / system-design / verify）」→「下游（pipeline 功能流程 / system-design / verify）」；判定表链接改 `../../pipeline/references/feature-flow.md#自动模式检测三档` |
| `requirements/references/incremental-mode.md`「修改已有 01 条目按来源分列」 | 「board、feature 与本 skill」→「board、pipeline 功能流程与本 skill」 |
| `retrofit/SKILL.md` 五处 `/feature`（「不适合?」、基线已建终态、存量代码不编号、关键规则、Skill 协作表需求审查行） | → 「`/pipeline` 加功能」 |
| `retrofit/templates/retrofit-report-template.md` 下一步表「添加功能」行 | `/feature` → 「`/pipeline`（说「加功能」）」（渲染模板） |
| `sync/references/absorb-mode.md` 低风险建议 | 「使用 `/feature`」→「使用 `/pipeline` 加功能」 |
| `shared/constraints.md` `realign/single-entry` | 「feature 按 F」→「pipeline 功能流程按 F」；frontmatter v30 |
| `shared/devdocs-layout.md` 清单 `00-feature-log.md` 行 | owner `feature` → `pipeline` |
| `workspace-topology/SKILL.md` 编排层列表 | 删 `` `feature` / `` |
| `pipeline/scripts/health-lint.py` `RETIRED_TERMS` | 加段 2 一条 |
| `README.md`「共 20 个 skill」 | → 19 |
| `README.md` keel 流程表「新功能 / Bug」行 | → 「Bug \| `/bugfix` \| 测试先行修复」（加功能已在选择表「请 `/pipeline` 添加功能」） |
| `README.md` 改名说明行 | 追加「feature 并入 pipeline」 |
| `docs/workflows.md` 兜底问答行 | 「直接 `/feature`（其档位表…）」→「直接请 `/pipeline` 加功能（功能流程的档位表…）」 |
| `docs/architecture.md`「#### 已收敛 / internal-only」最后一行 | 「feature 按 F」→「pipeline 功能流程按 F」 |
| `.claude-plugin/plugin.json`、`plugin.json` | 3.14.0 |

保留（英文词或取值，不是 skill 名）：`retrofit/references/new-project-retrofit.md`、`retrofit/templates/baseline-template.md` 的 feature flag；`workspace-topology/SKILL.md` 的 `branch: feature-x` 与 `references/migration.md` 的「feature 分支」；`tests/test_backlog.py`、`tests/test_schema.py` 的 `target_flow` 取值 `feature`（即 pipeline 场景名，schema 不枚举）；pipeline 场景名 `feature` 与字段 `feature_mode`；README 编排器行的场景清单。

### 2.3 验证

```bash
bash -c 'cd /Users/mason/Projects/skills/keel-workflow
P="README.md AGENTS.md adapters scripts skills docs/workflows.md docs/architecture.md .claude-plugin plugin.json package.json .agents"
live() { git grep -n -E "$1" -- $P | grep -v -e "^skills/pipeline/scripts/health-lint.py:[0-9]*:    (r\"" -e "skill/retired-term -->" -e "^README.md:[0-9]*:.*并入" -e "^skills/shared/scripts/tests/test_gates.py:[0-9]*:.*assertFalse(gates.is_carrier(\".claude/rules/devdocs-state.md\"))"; }
echo "--A"; live "(^|[^A-Za-z0-9_/-])/feature([^A-Za-z0-9_-]|\$)|\.\./feature/|feature/SKILL|feature/references|skill: feature" | cut -c1-60
echo "--B"; live "交 feature|走 feature|由 feature|feature（含|feature 和 bugfix|feature、bugfix|feature 判定|feature 也|feature 内|\`feature\` /" | cut -c1-60
echo "--C"; ls skills | grep -v shared | wc -l
echo "--D"; test -e skills/feature && echo LEFT
echo "--E"; git grep -c "深度信号（任一命中" -- skills
echo "--F"; git grep -n "文档对齐由 pipeline 后置 verify 完成" -- skills | wc -l
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills 2>&1 | tail -1
wc -l < skills/pipeline/SKILL.md'
```

| 段 | 改前（4243db8 实跑） | 改后期望 |
|---|---|---|
| A | 15 行 | 恰 1 行：`docs/architecture.md` 决策记录「retrofit 逆向推导 → 建立项目基线」条 |
| B | 11 行 | 0 行 |
| C | 21（段 1 后 20） | 19 |
| D | `LEFT` 一行 | 无输出 |
| E | `skills/feature/SKILL.md:1` | `skills/pipeline/references/feature-flow.md:1` |
| F | 2 | 0 |
| skills-dir | `blocker=0 warning=0` | 同 |
| pipeline 行数 | 151 | ≤ 500 |

再跑一次性链接检查（`# 0 处断链`，覆盖 feature-flow.md 全部出链与锚点、三处指向它的入链）与 `git diff --check`。

---

## 段 3：统一规范入口 standards（code-quality 改名，吸收 testing-guide、doc-organization）

版本：3.14.0 → **3.15.0**；constraints 不升（只改一个链接），本段没有 `spec_version_notes`。旧名只写在 `RETIRED_TERMS` 条目与 README 改名说明行里（后者不在 `skill/retired-term` 扫描范围内）。

入口只作索引：`standards/SKILL.md` 放路由表与跨维度共用内容，代码、测试、技术文档三个维度各一份 reference；以后新增规范维度时加一份 reference、加一行路由，本段不预建空维度。

### 3.1 结构

`git mv skills/code-quality skills/standards`，再按下表拆分与搬入。

| 文件 | 内容 |
|---|---|
| `skills/standards/SKILL.md` | frontmatter `name: standards`；路由表（写/审代码 → `references/code.md`；写/审测试 → `references/testing.md`；写/审技术文档 → `references/documentation.md`）+ 跨维度共用：「## Code Review」节只留「### 反馈分级」（含 M1 加的 P1/P2/P3 映射，三个分级入链继续有效）、MTE 一句定义、参考资料索引。标题「# Code Quality」→「# 规范」，首段「编码和重构时的质量约束（代码质量 SSOT）…」→ 说明本 skill 是规范索引 |
| `references/code.md` | 现 SKILL.md「## 核心原则：MTE」到「## 重构指导」各节，以及「### 最小审查清单」与其后「反馈必须分级…见 review-rubric」一段（放末尾「## 最小审查清单」节，分级链接改 `../SKILL.md#反馈分级`，`references/review-rubric.md` 改同目录 `review-rubric.md`），节名原样（锚点 `#核心阈值表`、`#命名规范`、`#注释规范`、`#日志规范`、`#设计原则代码级` 不变） |
| `references/testing.md` | testing-guide SKILL.md「## 核心理念」到「## Quick Reference」各节（「### 核心阈值表」标题原样）+ core-concepts.md 里金字塔未覆盖的要点（不带数字，指本文件核心阈值表）+ 指向下列五份的索引 |
| `references/testing/unit.md`、`integration.md`、`e2e.md`、`branch-coverage.md` | 原 `templates/unit-testing.md`（227 行）、`integration-testing.md`（267）、`e2e-testing.md`（263）、`branch-coverage-analysis.md`（225）原样搬（四份没有相对链接，`git grep` 已核） |
| `references/testing/mutation.md` | 原 `templates/mutation-testing.md`（713 行）每种语言只留「安装 + 运行命令 + 最小配置」，≤ 25 行 / 语言，约 200 行。配置示例里独立决定通过 / 失败或着色的固定值（Stryker 的 `thresholds.high/low/break`、PIT 的 `mutationThreshold`/`coverageThreshold` 等，现 10 行）全部去掉数字，改为注释「按 [核心阈值表](../testing.md#核心阈值表) 填」 |
| `references/documentation.md` | doc-organization SKILL.md 正文五条原则（无相对链接）；「## 边界」里「`code-quality` 管代码，本 skill 管文档」一条删（同一 skill 内不再需要） |
| 现 `references/{mte-examples,naming-examples,refactor-signals,review-rubric}.md` | 随目录改名，文件不动，入链改见下 |

frontmatter：`allowed-tools` 三者并集即现 code-quality 的 `Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion`；description → 「编写或审查代码、测试代码、技术文档时提供规范：代码（MTE、命名、注释、日志）、测试（断言、Mock、覆盖率与变异阈值、分支覆盖）、技术文档（信息组织五条原则）。系统性重构执行用 refactor；设计 keel 用例文档用 verify；仅查 Markdown 排版用 markdown-style。」

**双向链接**（目录改名；文件从 skill 根移入 `references/` 或从 `templates/` 移入 `references/testing/`）：

| 方向 | 原链接 | 改为 |
|---|---|---|
| code.md 出链 | `references/mte-examples.md`、`references/naming-examples.md`、`references/refactor-signals.md` | 同目录 `mte-examples.md` 等 |
| code.md 出链 | `../dev-workflow/…`、`../system-design/…` | `../../dev-workflow/…`、`../../system-design/…` |
| SKILL.md 出链 | `references/review-rubric.md` 等 | 不变 |
| 入链（自家 references） | `review-rubric.md` 首段的 `../SKILL.md#核心阈值表`、`#命名规范`、`#注释规范`、`#设计原则代码级`；`naming-examples.md` 的 `../SKILL.md#命名规范`；`refactor-signals.md` 的 `../SKILL.md#核心阈值表` | `code.md#…`；不带锚点的 `../SKILL.md`（指 skill 入口）保留 |
| 入链（其他 skill） | `code-quality/SKILL.md#反馈分级` | `standards/SKILL.md#反馈分级`（留在入口） |
| 入链（其他 skill） | `code-quality/SKILL.md#核心阈值表` / `#注释规范` / `#日志规范` / `#设计原则代码级` | `standards/references/code.md#…` |
| 入链（其他 skill） | 不带锚点的 `code-quality/SKILL.md`（仅 `shared/card-flow.md` 开头一处） | 见 3.3 `shared/card-flow.md` 行 |
| 入链（其他 skill） | `testing-guide/SKILL.md…`、`doc-organization/SKILL.md` | `standards/references/testing.md…`、`standards/references/documentation.md` |
| testing.md 出链 | `templates/core-concepts.md` | 本文件内「测试质量金字塔」节（`#测试质量金字塔`） |
| testing.md 出链 | `templates/unit-testing.md`、`integration-testing.md`、`e2e-testing.md`、`branch-coverage-analysis.md`、`mutation-testing.md` | `testing/unit.md`、`testing/integration.md`、`testing/e2e.md`、`testing/branch-coverage.md`、`testing/mutation.md` |
| testing.md 出链 | `templates/ci-integration.md`、`test-examples.md`、`best-practices/*`（「## 模板索引」） | 删 |
| testing.md 出链 | `../verify/references/case-design.md#追溯矩阵` | `../../verify/references/case-design.md#追溯矩阵` |
| testing.md 出链 | `#核心阈值表` | 不变（同文件） |

### 3.2 testing-guide 去留（S-08 / S-09）

现 `skills/testing-guide/` 共 10,258 行（`find skills/testing-guide -type f | xargs cat | wc -l`，HEAD cc58d75 实跑）。

| 文件 | 行数 | 处理 | 理由 |
|---|---|---|---|
| `SKILL.md` | 240 | 正文并入 `testing.md`；删「## 模板索引」里指向已删文件的行、「## 与其他 Skills 协作」节（standards 路由表替代） | — |
| `templates/best-practices/`（8 个文件） | 6,487 | 删 | 通用框架知识，不含 keel 概念，仓内无其他 skill 引用 |
| `templates/test-examples.md` | 975 | 删 | 与 best-practices 重复 |
| `templates/ci-integration.md` | 703 | 删 | 超出「编写或审查测试」范围，写死 80% |
| `templates/core-concepts.md` | 158 | 要点并入 testing.md 后删 | 与金字塔重叠，写死 80% |
| `templates/mutation-testing.md` | 713 | 压到约 200 行 | 启用变异测试时要配置 |
| `templates/unit-testing.md`、`integration-testing.md`、`e2e-testing.md` | 757 | 原样搬 | 执行时要的写法 |
| `templates/branch-coverage-analysis.md` | 225 | 原样搬 | 含 keel 专有规则 |

保留约 1,180 行 + `testing.md` 约 200 行 ≈ 1,380 行；删除约 8,320 行，压缩约 510 行。

### 3.3 改动清单

引用来源（HEAD cc58d75 实算，现役路径见「现役残留检查」）：`git grep -n -E 'testing-guide|doc-organization'` 现役 31 行；`git grep -n code-quality` 现役 33 行 / 22 个文件（其中 `code-quality/SKILL.md` 的 `name` 行与 `doc-organization/SKILL.md`「## 边界」一行随搬迁处理，`docs/architecture.md` 决策记录「code-quality 重构为代码质量 SSOT」一行属历史保留）。`docs/superpowers/` 下的历史设计稿与计划不改。

| 文件 · 位置 | 处理 |
|---|---|
| `skills/code-quality/` | `git mv` 为 `skills/standards/`，按 3.1 拆分 |
| `skills/testing-guide/`、`skills/doc-organization/` | 按 3.1 / 3.2 搬迁后删目录 |
| `standards/SKILL.md`「## 可测试性设计」里「详细测试编写规范见 `/testing-guide`」 | 随该节进 code.md，改链 `testing.md` |
| standards 自家 references 入链 | 见 3.1 双向链接表 |
| `adversarial-review/SKILL.md` description | 「代码规范检查用 code-quality」→「代码规范检查用 standards」 |
| `bugfix/SKILL.md`「参考 `/code-quality` 约束」 | → `/standards` |
| `bugfix/SKILL.md`「### 测试约束」 | `/testing-guide` → `[测试规范](../standards/references/testing.md)` |
| `dev-flow/SKILL.md`「**收敛**」条 | `[`/code-quality` 反馈分级](../code-quality/SKILL.md#反馈分级)` → `[`/standards` 反馈分级](../standards/SKILL.md#反馈分级)` |
| `dev-flow/SKILL.md` 协作表「写代码 / 测试 / UI」行 | `` `/code-quality`、`/testing-guide`、 `` → `` `/standards`、 `` |
| `dev-workflow/references/skeleton-examples.md` 首段 | `` [`/code-quality` 注释规范](../../code-quality/SKILL.md#注释规范) `` → `` [`/standards` 注释规范](../../standards/references/code.md#注释规范) `` |
| `dev-workflow/references/ui-quality-checklist.md` 首段 | `` [`/code-quality` 反馈分级表](../../code-quality/SKILL.md#反馈分级) `` → `` [`/standards` 反馈分级表](../../standards/SKILL.md#反馈分级) `` |
| `dev-workflow/references/verification-flow.md` 逐指标谓词句 | `code-quality/SKILL.md#核心阈值表` → `standards/references/code.md#核心阈值表`；`testing-guide/SKILL.md#核心阈值表` → `standards/references/testing.md#核心阈值表`；`code-quality/SKILL.md#反馈分级` → `standards/SKILL.md#反馈分级`；链接文字里的 `/code-quality`、`/testing-guide` → `/standards` |
| `pipeline/references/full-mode-steps.md` Step 6 | 「编码遵循 code-quality 和 testing-guide」→「编码遵循 standards」 |
| `refactor/SKILL.md` description | 「一般代码规范审查用 code-quality」→「一般代码规范审查用 standards」 |
| `refactor/SKILL.md` 其余 testing-guide（7 处）与 code-quality（5 处） | `code-quality/SKILL.md#核心阈值表` → `standards/references/code.md#核心阈值表`；`testing-guide/SKILL.md#核心阈值表` → `standards/references/testing.md#核心阈值表`；其余 `/code-quality`、`/testing-guide` → `/standards`（测试相关处写「`/standards` 测试规范」）。篇幅压缩归段 4 |
| `refactor/references/devdocs-integration.md` 流程图两处 `/code-quality`、一处 `/testing-guide` | → `/standards`（测试处写「`/standards`（测试规范）」） |
| `refactor/references/rewrite-flow.md`「遵循 /code-quality MTE 原则」 | → `/standards` |
| `refactor/references/rewrite-flow.md`「重构后测试仍无法达到 80% 覆盖率」与流程图「覆盖率 ≥ 80%」 | →「达不到 standards 测试规范核心阈值表的达标值」「覆盖率达标（见核心阈值表）」（从段 4 S-02 提前到本段，本段验收要求阈值单源） |
| `refactor/references/error-handling.md` 示例「(要求 ≥80%)」两行 | →「(要求见核心阈值表达标值)」（同上提前） |
| `retrofit/templates/baseline-template.md` 归属表「泛化的编码规范…」行 | `` `/code-quality` `` → `` `/standards` `` |
| `shared/card-flow.md` 开头「写代码按…写测试按…」 | `` [`/code-quality`](../code-quality/SKILL.md) `` → `` [代码规范](../standards/references/code.md) ``；「写测试按 [`/testing-guide`](../testing-guide/SKILL.md)」→「写测试按 [测试规范](../standards/references/testing.md)」 |
| `shared/constraints.md` `confirm/explain-terms` 判据注 | 「[doc-organization 原则 5](../doc-organization/SKILL.md)」→「[文档组织原则 5](../standards/references/documentation.md)」 |
| `system-design/SKILL.md` 交付段 | `../doc-organization/SKILL.md` → `../standards/references/documentation.md` |
| `system-design/references/solid-principles-guide.md` 首段 | `` [`/code-quality` 设计原则（代码级）](../../code-quality/SKILL.md#设计原则代码级) `` → `` [`/standards` 设计原则（代码级）](../../standards/references/code.md#设计原则代码级) `` |
| `system-design/templates/log-design-guide.md` 四处 | `[code-quality 日志规范…](../../code-quality/SKILL.md#日志规范)` → `[standards 日志规范…](../../standards/references/code.md#日志规范)`（该文件链接按仓内路径写，链接检查已覆盖） |
| `system-design/templates/task-template.md` 测试约束标题与「超 `/code-quality` 核心阈值表」一条 | 「摘录自 `/testing-guide` 核心阈值表」→「摘录自 `/standards` 测试规范核心阈值表」；`/code-quality` → `/standards` |
| `verify/SKILL.md` description | 「编写测试代码用 testing-guide」→「编写测试代码用 standards」 |
| `verify/references/case-design.md` 覆盖率说明、单元测试行、命名与 Mock 一句 | 链接与名称改 `standards/references/testing.md` |
| `verify/templates/test-cases-template.md` 两处、`verify/templates/unit-test-template.md` 注释 | 「摘录自 /testing-guide 核心阈值表」→「摘录自 /standards 测试规范核心阈值表」（渲染模板，保留摘录数字） |
| `references/testing/mutation.md` 末段 | 「`/testing-guide` 核心阈值表」→「[核心阈值表](../testing.md#核心阈值表)」 |
| `pipeline/scripts/health-lint.py` `RETIRED_TERMS` | 加段 3 一条 |
| `README.md`「共 19 个 skill」 | → 17 |
| `README.md` 改名说明行 | 追加「testing-guide、doc-organization 并入 code-quality 并改名 standards」 |
| `README.md` 独立工具表 | 删「测试指导」「文档信息组织」两行；「代码质量」行 →「规范 \| `/standards` \| 代码 / 测试 / 技术文档规范：MTE、阈值、命名注释日志、断言与 Mock、覆盖与变异、文档组织五条原则、Review 分级」 |
| `docs/architecture.md` 契约适用范围说明「独立 skill（`e2e-test-flow` / `prior-art-scan` / `code-quality` / …）」 | `code-quality` → `standards` |
| `docs/workflows.md` 外部审查表「专查过度工程的审查」行 | 「`code-quality` § 避免过度设计」→「`standards` 代码规范 § 避免过度设计」 |
| `.claude-plugin/plugin.json`、`plugin.json` | `keywords` 里 `"code-quality"` → `"standards"`；`version` 3.15.0 |

### 3.4 验证

```bash
bash -c 'cd /Users/mason/Projects/skills/keel-workflow
P="README.md AGENTS.md adapters scripts skills docs/workflows.md docs/architecture.md .claude-plugin plugin.json package.json .agents"
live() { git grep -n -E "$1" -- $P | grep -v -e "^skills/pipeline/scripts/health-lint.py:[0-9]*:    (r\"" -e "skill/retired-term -->" -e "^README.md:[0-9]*:.*并入" -e "^skills/shared/scripts/tests/test_gates.py:[0-9]*:.*assertFalse(gates.is_carrier(\".claude/rules/devdocs-state.md\"))"; }
echo "--A"; live "testing-guide|doc-organization|code-quality" | cut -c1-60
echo "--B"; git grep -n -E "(code-quality|standards)/SKILL\.md#(注释规范|日志规范|设计原则代码级|核心阈值表|命名规范)" -- skills | wc -l
echo "--C"; git grep -n -E "\.\./SKILL\.md#" -- skills/code-quality/references skills/standards/references | wc -l
echo "--D"; git grep -n "80%" -- skills ":(exclude)skills/*/templates/*" ":(exclude)skills/standards/references/testing.md" | cut -c1-60
echo "--E"; ls skills | grep -v shared | wc -l
echo "--F"; test -e skills/testing-guide && echo LEFT; test -e skills/doc-organization && echo LEFT; test -e skills/code-quality && echo LEFT
echo "--G"; git grep -n -E "(high|low|break)\"?: *[0-9]|Threshold>?( *= *)?[0-9]|threshold[_-]?[a-z]* *[=:] *[0-9]|--(minimum|threshold)[a-z-]*[ =][0-9]" -- skills/testing-guide/templates/mutation-testing.md skills/standards/references/testing | wc -l
echo "--H"; git grep -c -E "standards/SKILL\.md#反馈分级" -- skills | wc -l; grep -c "^name: standards$" skills/standards/SKILL.md 2>/dev/null || echo 0
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills 2>&1 | tail -1
find skills/code-quality skills/standards -type f 2>/dev/null | xargs cat | wc -l'
```

| 段 | 改前（HEAD cc58d75 实跑） | 改后期望 |
|---|---|---|
| A | 60 行（只计 testing-guide / doc-organization 为 31 行，只计 code-quality 为 33 行，同行重叠的去重） | 恰 3 行：`docs/architecture.md` 决策记录「逐字迁自 AGENTS.md 的当前状态节」「新增 skill：doc-organization」「code-quality 重构为代码质量 SSOT」三条 |
| B | 8 | 0 |
| C | 3 行（review-rubric、naming-examples、refactor-signals 各 1 行） | 0 |
| D | 10 行（refactor 4、testing-guide 6） | 0 行（渲染模板的摘录数字在 `templates/` 下，已排除） |
| E | 19 | 17 |
| F | `LEFT` 三行 | 无输出 |
| G | 10（全在原 mutation-testing.md） | 0 |
| H | 0、0 | 3（dev-flow、ui-quality-checklist、verification-flow 各 1 个文件）、1 |
| skills-dir | `blocker=0 warning=0` | 同（含 `skill/size-cap`） |
| standards 总行数 | 633（code-quality） | 约 2,000（633 + 搬入约 1,380） |

再跑一次性链接检查（`# 0 处断链`，覆盖 code.md、testing.md 出链、改名后的全部入链）与 `git diff --check`。链接检查的文件列表由 `git ls-files "skills/*.md"` 生成，目录改名后自动覆盖 `skills/standards/`；新文件未提交前先 `git add -N`。

---

## 段 4：bugfix、refactor 执行引用 card-flow；剩余精简项

版本：3.15.0 → **3.16.0**；constraints v30 → **v31**（notes：「v31 = skill 合并段 4：删去两类内容标记与对应的三态说明；完成门只保留检查与要求」）。

### 4.1 card-flow 接入

| 文件 · 位置 | 处理 |
|---|---|
| `shared/card-flow.md` 开头「dev-workflow 与 dev-flow 共用本文，bugfix 简单流程按 … 用其中一部分」 | →「dev-workflow、dev-flow、bugfix、refactor 共用本文（bugfix 简单流程只用其中一部分，见 [§bugfix 简单流程](#bugfix-简单流程)）」 |
| `shared/card-flow.md`「## bugfix 简单流程」 | 「提交登记写进该缺陷记录的「修复提交」」补全为「提交登记写进 `05-bugfix-log.md` 该缺陷记录的「修复提交」，格式 `<repository>@<full-sha>`」。它是 bugfix 插槽取值（含登记位置与格式）的唯一一处 |
| `bugfix/SKILL.md`「## Step 3: 编写失败测试」 | 已有的「按 card-flow § bugfix 简单流程 做」保留；删「### 测试结构」示例与「### 验证测试有效性」，只留「测试名不带 BUG 编号」一句。⛔ 不在 bugfix 里复述验收依据、提交登记、免做步骤 |
| `bugfix/SKILL.md`「## Step 4: 修复代码」 | 删「### 修复约束」（card-flow 开头已指 standards）；「### 修复原则」三条保留（缺陷特有） |
| `bugfix/SKILL.md`「## Step 5: 运行测试」 | 只留「测试命令按 verify 运行测试确定」一句链接，其余由 card-flow 第 4、6 步覆盖 |
| `bugfix/SKILL.md`「## Step 7: 提交」与「### 提交约束」 | 保留 N+1 仓提交说明与「提交信息不带 keel 编号」；「追溯方向反过来：在 `05-bugfix-log.md` 的该条记录里登记修复提交…」与提交约束里「修复提交的 `<repository>@<full-sha>` 已登记进…」都改为引用「提交登记按 [card-flow § bugfix 简单流程](../shared/card-flow.md#bugfix-简单流程)，复杂修复同样登记」；删「### 提交前检查」「### 提交信息格式」代码块与「**示例**」，改一句「格式按 [commit/style](../shared/constraints.md#提交信息)」 |
| `refactor/SKILL.md`「## Step 3: 补充/新建测试」「## Step 4: 执行重构」 | 合并为一节：「每个重构项按[单卡流程](../shared/card-flow.md)做：第 2 步写表征测试（期望取自当前行为，应全绿），重构后保持全绿」，并写 refactor 的四个插槽取值（唯一一处）：验收依据 = 重构前行为（表征测试）；提交登记、注错记录 = `05-refactor-report.md` 对应重构项；冻结检查 = `git diff <Commit T> <Commit 1> -- <测试文件>` 为空。保留「#### 普通代码重构」手法表与「#### UI 代码重构」三条（refactor 独有）；删 3.1–3.4、4.1、4.3、4.4 |

### 4.2 精简项

S/P 原文在 `merged.json`（title 带「[M2 精简篇幅]」）。

| # | 文件 · 位置 | 处理 |
|---|---|---|
| S-02 | `refactor/SKILL.md`「### 重构安全原则」框图、「## Workflow」流程图、「#### 审查报告模板」、「### 2.1 检测测试覆盖率」占位 bash、「## Constraints」各小节 | 删框图与流程图；审查报告模板移到 `refactor/references/report-template.md` 末尾（该文件现只有重构报告模板）；占位 bash 删；Constraints 只留各 Step 未写过的条目。（refactor 三处 80% 已在段 3 处理） |
| S-03 | `adversarial-review/SKILL.md`「### S3 外部审查调度」「### 失败分类」「### ⛔ 截断不是审查结果」「### 额度耗尽的默认行为」；`references/external-reviewer-integration.md` 反指 SKILL「§ T1 第 5 步」处 | S3 只留降级链顺序（T1→T1b→T2→T3 各一行）+「失败分类、截断判定、JSON 校验优先级见 [集成文档](references/external-reviewer-integration.md)」；SKILL 独有的两条约束（截断不得当 PASS；额度耗尽报三项后停下）先移进集成文档对应节，再删 SKILL 原段；集成文档反指 SKILL 的那句改指本文件内节；删「原实现是…」「为什么单列这条」两段复盘与「审查循环与熔断」里「本仓实证：…」句，只留「手动多轮同样计轮次」 |
| S-04 | `sync/SKILL.md`「### 默认模式变更」「### 内部编排接口（非用户入口）」两小节、「### 文档与代码的关系」对照图与「核心原则」三条、「## 调用说明」末尾「> 默认模式已将…」 | 删两小节（`schema-drift` 去向一句并入「## 模式详解」）；对照图与核心原则删，只留「基线项目的追溯范围」规则段；删调用说明末尾那句。路由表重复 M1 已处理（`health-scoring.md` 现只有偏差检测与评分），本段不动 |
| S-05 | `shared/constraints.md` frontmatter `status`、开头「本文是 T-106 识别的…」与 `doc/two-kinds` 条（保留其中准入三条）、§4「### 三态语义」表、全部 `[新增]` / `[现状]` 标记 | `status` 改「协议层 SSOT —— 跨 skill 共性规则」；删 T-106 起源句与 `doc/two-kinds` 的两类说明，准入三条原样留在「新增规则准入」下（AGENTS.md 引用它）；§4 标题「### 三态语义」→「### 标注语义」，按 rule_id 删 `future/state-current`、`future/state-new` 两行，只留 `future/state-future`；删全部 `[新增]`/`[现状]` 标记 |
| S-05 锚点 | 带「-新增」的锚点链接 | 同提交改新锚点。现 9 处：bugfix 1、requirements 2、system-design 2、verify 1，原 feature 3 处段 2 后在 `pipeline/references/feature-flow.md` |
| S-05 消费方 | `board/SKILL.md`、`backlog/SKILL.md` 开头「遵循共享约束 SSOT：…FUTURE 三态…」 | 「FUTURE 三态」→「FUTURE 标注」 |
| S-05 旁路 | `pipeline/references/realign-scope-health.md` 引用关系表与维度表里的 [现状]/[新增]、「[新增] rule」字样 | 删标记，维度表删「状态」列 |
| S-05 文档 | `docs/architecture.md`「### 共享约束 SSOT」§4 条目、「### doc/two-kinds 的由来」节、「### §4 FUTURE 标注的写作规则」`future/use-current`、`future/use-new` 两条、「### §9 分层记忆：强制力说明」引 status 的括注、「### §11 作用域匹配」按 `doc/two-kinds` 标 [新增] 的句子 | §4 条目 →「§ 4 FUTURE 标注」；删「doc/two-kinds 的由来」节与两条 future/use-*；删引 status 的括注与「按 doc/two-kinds…故标 [新增]」句 |
| S-06 | `shared/constraints.md` `gate/two-senses`、「### 完成门（工具检查）」表后「登记的 sha 因 rebase / squash 失效…」与「已知限制：…」、`enum/no-skip-channel`、「⛔ 流程状态不写 commit 尾注」段 | `gate/two-senses` 删「此前从未写下，导致…反复出现」半句；sha 失效一条缩成「sha 失效按工具报错处理」；删已知限制一条；`enum/no-skip-channel` 只留「审查不提供跳过通道」；尾注段理由删到一句。（测试文件路径规则 M1 已处理） |
| S-10 | `bugfix/SKILL.md`「## Step 6: 记录 Bug」 | 「### 记录模板」代码块移到新文件 `skills/bugfix/templates/bugfix-log-entry.md`，「### 记录要点」表并成模板字段旁的「必填」标注；SKILL 只留「追加到 `05-bugfix-log.md`，按[记录模板](templates/bugfix-log-entry.md)」与严重程度分档一行；「### 记录约束」与模板必填标注重复的条目删 |
| S-11 | `code-self-describe/SKILL.md`「### 模块级 CLAUDE.md 模板」 | 删指针后的内联 `markdown` 代码块，只留指针 |
| P3-15 | `bugfix/SKILL.md` 开头说明「代码质量改进交 requirements（吸收外部资料）」；「### Bug 暴露设计缺陷」第 3 步「创建改进建议（可选，交 requirements 吸收外部资料）」 | 开头 →「本次不处理的改进入暂缓池（`backlog park <BUG 编号>`）」；第 3 步 →「本次不处理的改进入暂缓池」。写权按开头已有的 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)：有写权且位于主工作树时直接 `.keel/bin/keel backlog park <BUG 编号> --note "<一句话>" --by bugfix`；在 worktree 里按 [`keel/worktree`](../shared/constraints.md#keel-工具) 到主工作树执行或交给负责台账的会话；受托时把 BUG 编号与一句话写进 `summary.details` 交回，由有权会话执行 |
| — | `pipeline/scripts/health-lint.py` `RETIRED_TERMS` | 加段 4 一条 |
| — | `.claude-plugin/plugin.json`、`plugin.json` | 3.16.0 |

### 4.3 验证

```bash
bash -c 'cd /Users/mason/Projects/skills/keel-workflow
P="README.md AGENTS.md adapters scripts skills docs/workflows.md docs/architecture.md .claude-plugin plugin.json package.json .agents"
live() { git grep -n -E "$1" -- $P | grep -v -e "^skills/pipeline/scripts/health-lint.py:[0-9]*:    (r\"" -e "skill/retired-term -->" -e "^README.md:[0-9]*:.*并入" -e "^skills/shared/scripts/tests/test_gates.py:[0-9]*:.*assertFalse(gates.is_carrier(\".claude/rules/devdocs-state.md\"))"; }
echo "--A"; live "\[新增\]|\[现状\]" | wc -l
echo "--B"; live "FUTURE 三态|future/state-(current|new)|future/use-(current|new)|doc/two-kinds|T-106 识别" | wc -l
echo "--C"; git grep -n -E "constraints\.md#[^)]*新增" -- skills | wc -l
echo "--D"; git grep -n -E "原实现是|为什么单列这条|本仓实证" -- skills/adversarial-review/SKILL.md | wc -l
echo "--E"; git grep -n -E "四个子模式已合并|默认模式已将" -- skills/sync | wc -l
echo "--F"; git grep -n -E "此前从未写下|已知限制：多张卡|EXT_PENDING" -- skills/shared/constraints.md | wc -l
echo "--G"; git grep -n -E "代码质量改进交 requirements|创建改进建议" -- skills/bugfix | wc -l
echo "--H"; git grep -n "验收依据是复现条件" -- skills | cut -c1-50; git grep -n -E "登记修复提交|已登记进" -- skills/bugfix/SKILL.md | wc -l; git grep -c "full-sha" -- skills/shared/card-flow.md
echo "--I"; git grep -c "card-flow.md" -- skills/bugfix/SKILL.md skills/refactor/SKILL.md
echo "--J"; git grep -c "summary.details" -- skills/bugfix/SKILL.md
echo "--K"; test -f skills/bugfix/templates/bugfix-log-entry.md && echo OK
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills 2>&1 | tail -1
wc -c < skills/adversarial-review/SKILL.md'
```

| 段 | 改前（4243db8 实跑） | 改后期望 |
|---|---|---|
| A | 38 | 0 |
| B | 10 | 0 |
| C | 9 | 0 |
| D | 3 | 0 |
| E | 2 | 0 |
| F | 3 | 0（`EXT_PENDING` 随 `enum/no-skip-channel` 删） |
| G | 2 | 0 |
| H | card-flow 1 行；bugfix 登记规则 2 行；card-flow 无 `full-sha`（无输出） | card-flow 1 行；bugfix 0 行；card-flow `full-sha` 1 |
| I | bugfix 1、refactor 0 | 各 ≥ 1 |
| J | 2 | ≥ 3（新增交回待入池说明） |
| K | 无输出 | OK |
| skills-dir | `blocker=0 warning=0` | 同 |
| adversarial-review 字节 | 21946 | < 21946 |

再跑一次性链接检查（`# 0 处断链`，覆盖 S-05 改名后的全部 constraints 锚点）与 `git diff --check`。

---

## 汇总

| 段 | 版本 | constraints | skill 数 | 改动文件数（估） | 净行数（估） |
|---|---|---|---|---|---|
| 1 | 3.13.0 | v29 | 21 → 20 | 删 3，改约 41（26 个引用文件 + tasks.py / events.py / test_events.py / test_tasks.py / 4 个 adapter 测试 / adapters/README.md / 3b 设计稿 / 2 个 manifest 等） | 约 −1,000 |
| 2 | 3.14.0 | v30 | 20 → 19 | 删 3、新建 3（搬迁），改约 22 | 约 −20 |
| 3 | 3.15.0 | 不升 | 19 → 17 | 目录改名 1、删 16、搬 7、新建 3，改约 30 | 约 −8,800 |
| 4 | 3.16.0 | v31 | 17 | 新建 1，改约 16 | 约 −400 |

## 留给实施者的

- 1.2 `progress_line` 的具体代码与 adapter 用例夹具；Codex / agy / Pi 的 SessionStart 在压缩后是否触发，实测后写进 `adapters/README.md` 的实测表，测不到写「未实测」。
- `test-checks.sh` 末行用例数：数清实际执行的 `check` 次数再写。
- 段 3 `mutation.md` 每种语言留哪几行（上限 25 行）；`testing.md` 从 core-concepts 吸收哪些要点（不带数字）。
- 段 4 S-05 删标记后锚点会变，先跑 `git grep -h -o "constraints.md#[^)]*" -- skills | sort -u` 列出，改完用一次性链接检查确认。
- 每段提交前用 `adversarial-review` 或 `codex exec … < /dev/null` 审该段 diff，PASS 再进下一段。
