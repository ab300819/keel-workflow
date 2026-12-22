# skill 合并（替代原 M2 精简）

> 状态：待用户批准 · 2026-12-22 · 基线 HEAD 4243db8（分支 refactor/skill-merge）
> 本稿只写设计，不改 skill、脚本。行号以 4243db8 为准；前一段删改后行号会漂，按原文定位。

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
- 合并后每个被删名字在现役文件里 0 处残留，且由 health-lint `skill/retired-term` 词表守住，不靠人记。
- 完成剩余精简项 S-02、S-03、S-04、S-05、S-06、S-08、S-09、S-10、S-11、P3-15。

**非目标**

- 不合并写代码这一组 skill（dev-workflow、dev-flow、bugfix、refactor），只让 bugfix、refactor 的执行部分引用 `skills/shared/card-flow.md`。
- `code-self-describe`、`backlog` 保留不并。
- 不做 M3（`--next-id` 等新工具）；编号推导命令只搬家，不改写成工具。
- 历史文档不改：`docs/superpowers/**`（下文点名的 3b 设计稿一句补注除外）、`agents/tasks/**`、`docs/audits/**`、`spec/**`、`docs/architecture.md` 的「决策记录索引」节（:352 起）与带日期的复盘表（:43-59）。

**反目标**（能跑但算失败）

- 合并后同一规则又出现两处：例如功能档位判定表在 pipeline SKILL.md 与 `feature-flow.md` 各写一份；测试阈值在 `code-quality/references/testing.md` 之外又写数字（渲染进用户项目的模板摘录除外，见其「摘录自」标注）。
- 任一 SKILL.md > 500 行或正文 > 24000 字节（`health-lint --skills-dir` 的 `skill/size-cap` 报出）。合并后的 `code-quality/SKILL.md` 若把三个维度正文都塞进来，必超（现 code-quality 正文 20,214 字节、testing-guide 8,677、doc-organization 4,526）。
- 留旧名别名 skill、留「原 xxx 已并入」的历史散文在规格正文里（README 的一行改名说明除外，它是给老用户找新入口的）。
- 为补删除留下的空而往规格里加新规则文字；为遗留文件处理新造检测机制。
- 进度摘要变成第二份台账：hook 写文件、缓存结果、或自定一套状态口径。

## 约束

- 遵守 AGENTS.md：一条规则只写一处，先收回真源再删副本；过程保证靠工具；外科式；SKILL.md ≤ 500 行且正文 ≤ 24000 字节。
- 每段单独提交、单独升版本（`.claude-plugin/plugin.json` 与根 `plugin.json` 的 `version` 同步）、单独请 Codex 审 diff。
- 改 `*.py` 后跑 `bash scripts/check-python.sh`；改 `skills/shared/scripts/checks/` 或 `adapters/` 后跑 `bash scripts/check-adapters.sh`、`bash skills/shared/scripts/checks/test-checks.sh` 与各 `adapters/<client>/test.*`。
- `constraints.md` 的规则内容有增删时升 `spec_version`；只改指针（链接路径、skill 名）不升。

## Approaches

| 方案 | 做法 | 取舍 |
|---|---|---|
| **A（选定）** | 一份设计稿覆盖全部，实施分 4 段 | 组间交叉点（如 `full-mode-steps.md` 在段 2 搬家、段 3 再改它的 testing-guide 引用；S-05 锚点在段 2 后数量变化）在一处定清；每段 diff 可审 |
| B | 每组各出设计 | 组间交叉易各定各的，同一文件被两份设计稿给出不同改法 |
| C | 一次性实施 | diff 过大，Codex 审不透，出错难定位到组 |

## 已定决策（用户拍板，不再讨论）

1. 推进方式：方案 A，4 段，每段单独提交、升版本、Codex 审 diff。
2. 段 1：onboard 并入 agent-memory；删 `00-context.md` 与 `devdocs-state.md` 及全部配套机制（health-lint 4 条 `state/*` 规则、hook 探针、K3/K4 载体登记、`readonly/onboard-update-mode`、agent-memory 写状态文件的步骤与模板、pipeline/retrofit 的窄例外、布局清单登记、retrofit 模板里指向 00-context 的部分）；编号推导命令搬到 `skills/requirements/references/incremental-mode.md`；constraints 升 v29；3b 设计稿补一句。
3. 段 1 追加：删 `devdocs-state.md` 后，用现有 SessionStart hook（`skills/shared/scripts/keellib/events.py:95` `session_start`）从任务台账现算并注入一两行进度摘要；复用 `keel task list` / `--ready` 的逻辑；无 devdocs 或无可报内容时不输出；OpenCode 无注入通道，维持现状；错误静默。进度的唯一权威仍是台账。
4. 段 2：feature 并入 pipeline；`full-mode-steps.md`、`feature-log-template.md` 迁入 pipeline；allowed-tools 取并集；pipeline description 覆盖原 feature 用途；全仓 `/feature` 改指 pipeline 的功能流程。
5. 段 3：规范知识统一入口沿用 `code-quality`，吸收 testing-guide 与 doc-organization；SKILL.md 只放路由与跨维度共用内容，三个维度各一份 reference 按需加载；删 testing-guide 通用模板，保留约 1,000–1,500 行。
6. 段 4：bugfix、refactor 执行部分改为引用 card-flow；做 S-02、S-03、S-04、S-05、S-06、S-10、S-11、P3-15（S-01 由段 1 解决，S-07 已并入 M1，S-08/S-09 归段 3）。
7. 不留旧名别名 skill；合并后 description 写清原用途。

## 共用工具：`skill/retired-term` 词表

每段删一个名字，就在 `skills/pipeline/scripts/health-lint.py` 的 `RETIRED_TERMS`（:379-390）加一条，`health-lint --skills-dir skills` 以后会在 skill 库里报出写回来的旧名。这是本稿唯一的「防回潮」手段，不另写规格文字。基线：`python3 skills/pipeline/scripts/health-lint.py --skills-dir skills` 现为 `blocker=0 warning=0`，每段结束仍须如此。

| 段 | 新增条目（正则, 理由） |
|---|---|
| 1 | `r"devdocs-state\|00-context\|(?<![A-Za-z-])onboard(?![A-Za-z-])"` , `"onboard 已并入 agent-memory；00-context.md 与 devdocs-state.md 已删除，进度看台账"`；`r"state/(total-size-cap\|line-length-cap\|forbidden-content\|max-id-stale)"` , `"state/* 规则已随 devdocs-state.md 删除"` |
| 2 | `r"(?<![\w/-])/feature(?![\w-])\|\.\./feature/\|skill: feature"` , `"feature 已并入 pipeline 的功能流程"` |
| 3 | `r"testing-guide\|doc-organization"` , `"已并入 code-quality（testing / documentation reference）"` |
| 4 | `r"\[新增\]\|\[现状\]"` , `"constraints 的现状 / 新增标记已删除"` |

确需保留旧名的行（只有段 1 agent-memory 的遗留文件提示一行）加 `<!-- health-lint-disable-line skill/retired-term -->`。selftest 的 `"skill/retired-term": 3` 期望来自夹具，新词不在夹具里，不变。

---

## 段 1：onboard 并入 agent-memory；删 00-context 与 devdocs-state；SessionStart 注入进度

版本：3.12.0 → **3.13.0**；constraints v28 → **v29**（`spec_version_notes` 顶加：「v29 = skill 合并段 1：删 00-context.md 与 devdocs-state.md 及其配套（readonly/onboard-*、K3/K4 载体两项、§9 症状规则改指 K3/K4）」）。

### 1.1 为什么能删

两份产物每一节都有真源：

| 产物里的内容 | 真源 |
|---|---|
| 项目概述、技术栈、运行命令、约定 | AGENTS.md（agent-memory 维护） |
| 进度、待办、下一步 | 任务台账：`.keel/bin/keel task list` / `--ready` |
| 需求摘要 | 01 |
| 编号最大值 | 资源文件现扫（`devdocs-state-template.md:7` 自称「不是编号权威」，:84-86「允许滞后」） |
| 未提交改动、提交风格 | git |
| 文档索引 | `skills/shared/devdocs-layout.md` + `ls docs/devdocs` |

### 1.2 SessionStart 进度摘要（替代 `.claude/rules` 自动加载）

- **改哪里**：`skills/shared/scripts/keellib/tasks.py` 加 `progress_line(project) -> str`；`skills/shared/scripts/keellib/events.py:95` `session_start` 在 `project is not None` 时调用它，结果作为 `_result(False, shim, progress, layout)` 的一段。可开工判定与 `list_lines(ready=True)`（tasks.py:200-219）同一谓词：把 :208-216 的判定抽成 `_ready(t, tasks) -> bool`，两处共用；`list_lines` 对缺失依赖打 stderr 的行为不变，`progress_line` 不打。
- **触发**：Claude Code 的 SessionStart 未设 matcher（`adapters/claude/hooks.json:3-13`），开会话、resume、clear、压缩后都会触发。Codex / agy / Pi 以各端触发时机为准，实施时核对，不在规格里承诺。OpenCode `setup` 无注入通道（`adapters/opencode/plugin.js:96`），维持现状。
- **何时输出**：仅项目已迁移、台账可读时；进行中、可开工、批量断点三者全空则不输出。未迁移项目沿用现有 `install.UNMIGRATED` 提示，不算进度。
- **格式**（一行，≤ 200 字符，每类最多列 3 个编号，超出写「等 N 张」）：

  ```text
  keel 进度（台账现算，详情 .keel/bin/keel task list）：进行中 T-3、T-7；可开工 T-9、T-12、T-15 等 5 张；有批量断点 docs/devdocs/.batch-checkpoint.json
  ```

  无某一类时省略该分句。批量断点只判 `docs/devdocs/.batch-checkpoint.json` 是否存在（`devdocs-layout.md:76` 已登记），不读内容。
- **错误**：`progress_line` 抛异常时 `session_start` 捕获、`log_error` 记 hook-error、本段不输出，shim 与 layout 提示照常；整体仍由 `main()`（events.py:104-122）静默放行。
- **不做**：不写文件、不缓存、不自定状态口径；状态名取 `schema.TASK_STATUSES`。
- **测试**：
  - `skills/shared/scripts/tests/test_events.py`：① 已迁移项目，T-1 进行中、T-2 待开发依赖 T-1、T-3 待开发无依赖 → message 含 `进行中 T-1`、`可开工 T-3`，不含 `T-2`；② 无任务 → message 不含 `keel 进度`；③ 有 `.batch-checkpoint.json` → 含 `批量断点`；④ 可开工 5 张 → 含 `等 5 张`，行长 ≤ 200；⑤ 打桩让 `progress_line` 抛错 → 仍有 shim 输出、无 `keel 进度`、hook-error 日志多一条。
  - `adapters/claude/test.sh`、`adapters/codex/test.sh`：各加一例「session-start 有进行中卡 → 输出含 `keel 进度`」；`adapters/agy/test.sh` 加一例断言 `injectSteps` 里含 `keel 进度`；`adapters/pi/test.mjs` 加一例断言 `sendMessage` 内容含 `keel 进度`。
  - 既有期望为空串或只断言 shim 的 session-start 用例：夹具里若有待开发卡（`test_events.py:38-42` 的 `migrated()` 会建 T-1），按新行为改期望，⛔ 不改夹具绕开。
- **文档**：`adapters/README.md:47` 垫片行旁加一行「台账进度 | 用户 keel 项目 | session-start | 现算进行中 / 可开工 / 批量断点，一行」；:67 OpenCode 说明里加「进度摘要」。

### 1.3 遗留文件（已有用户项目）

- `docs/devdocs/00-context.md`：从布局清单删登记行后，`layout/unknown-path` 会把它报成待分类路径 → 现有会话启动 hook 一行提示 → 健康回扫按 `realign-scope-health.md:156` 给出「移出 devdocs」选项。全部复用现有链路，不新写代码。
- `.claude/rules/devdocs-state.md`：不在 `docs/devdocs/` 下，现有检查都看不到。只写一行文字：agent-memory 更新模式「发现 `docs/devdocs/00-context.md` 或 `.claude/rules/devdocs-state.md`（旧版产物，已不维护）时在摘要里列出并建议删除，不自动删」（该行加 retired-term 豁免注释）。README 的改名说明行同时写上。

### 1.4 改动清单

**删除**

| 文件 | 行数 |
|---|---|
| `skills/onboard/SKILL.md` | 401 |
| `skills/onboard/references/realign.md` | 33 |
| `skills/agent-memory/templates/devdocs-state-template.md` | 163（先把 :34-54 的 F/REQ/AC 推导命令与 :54 的 ⛔ 裸 grep 说明搬走） |

**修改**（引用来源：`/tmp/kg.sh -n -E 'onboard|00-context|devdocs-state|state/(total-size-cap|line-length-cap|forbidden-content|max-id-stale)|state-size|state-forbidden'`，现役范围 26 个文件；另加 1.2 的代码与测试）

| 文件:行 | 现状 | 处理 |
|---|---|---|
| `skills/agent-memory/SKILL.md:3` | description 只说创建/同步/精简 | → 「创建、同步、精简或读取项目 AGENTS.md / CLAUDE.md；接手项目、交接或切换 AI 工具时读取项目上下文。模块自描述用 code-self-describe。」 |
| `agent-memory/SKILL.md:23` | 写 devdocs-state 时加载模板 | 删 |
| `:33`、`:35-39` 模式表 | 智能检测 / 更新 / 重组 | 加「读取」行：读 AGENTS.md 与 `.keel/bin/keel task list`（有 `docs/devdocs/` 时），展示摘要，❌ 不写；原话「先看看项目」「接手」「交接」→ 读取。`:38` 更新行删「+ devdocs-state.md（仅 keel）」 |
| `:71`、`:95` | 提取「编号状态」 | 删 |
| `:111-138` | 步骤 5 写状态文件、步骤 6 健康自检、baseline / bypass 说明 | 整段删；换成一行遗留文件提示（见 1.3） |
| `:154` | 分流表「编号状态 → devdocs-state.md」 | 删 |
| `:196-200` | 输出文件节 devdocs-state | 删 |
| `:209-210` | 两条 devdocs-state 约束 | 删 |
| `:222` | 不生成/不修改 00-context.md | 删 |
| `:226-230` | Skill 协作表只有 onboard 一行 | 整节删 |
| `:234` | 委托方「pipeline init、retrofit」 | 不动 |
| `:243` | 模板引用 devdocs-state | 删 |
| `agent-memory/templates/memory-template.md:73` | 「`00-context.md` 只经 `/onboard` 更新,不手工编辑」 | 删该分句（渲染进用户 AGENTS.md 的模板） |
| `skills/pipeline/SKILL.md:26` | close：sync → onboard 更新上下文 | → 「sync（追溯与审计、沉淀经验）→ agent-memory（更新）」；摘要必含改「同步结果、沉淀文件、AGENTS.md 差异」 |
| `pipeline/SKILL.md:34` | 优先用 24 小时内的 00-context.md | 删该句 |
| `pipeline/SKILL.md:86` | 委托 agent-memory「…及 .claude/rules/devdocs-state.md」 | 删「及 …devdocs-state.md」 |
| `pipeline/SKILL.md:151` | 请 onboard 只读加载上下文 | → 「请 agent-memory 读取上下文」 |
| `pipeline/references/realign.md:38`、`:44` | B 类旁路含 onboard | 删 onboard |
| `pipeline/references/realign.md:102`、`:117`、`:141` | dry-run 示例用 00-context.md | 示例产物换成 `05-insights.md`（版本号取 `requirements/references/insights/realign.md` 现行常量） |
| `pipeline/references/health-lint-implementation.md:5-8` | 16 条 / 11 project / 14 可执行 | → 12 条 / 7 project / 10 可执行 |
| 同文件 `:18-28` Rule 集表 | 含 4 行 `state/*` | 删 4 行，标题「16 条」→「12 条」 |
| 同文件 `:39`、`:50` | 「project scope 的 11 条」「已实现的 9 条」 | → 7 条 / 5 条 |
| 同文件 `:55` | `--changed-only` 说明「`state/*` 与 `layout/*` 始终全量」 | → 「`layout/*` 始终全量」 |
| 同文件 `:61` | devdocs-state 不存在时 not_applicable | 删 |
| 同文件 `:100-122`、`:148-163` | `state/*` 四节 | 删 |
| 同文件 `:130` | 「⛔ 不读 devdocs-state.md 的当前最大」 | 删该句 |
| 同文件 `:299-308` Baseline 节 | delta 规则含 total-size-cap、forbidden-content | 删这两条；`:305` 全报清单去掉 `state/*` |
| `pipeline/references/realign-scope-health.md:24`、`:28` | 11 条 / 9 条；hook 命中 `state/*` | → 7 / 5；hook 清单去掉两条 `state/*` |
| 同文件 `:38` | 引用 devdocs-state-template | 删该行 |
| 同文件 `:47`、`:49` | 维度 c 含 state 规则；「state/* 症状规则部分承载」 | 维度 c 只剩 `layout/size-cap`；:49 改「由编号文件结构 + keel K3 / K4 部分承载」 |
| 同文件 `:78` | 扫描对象 devdocs-state.md | 删 |
| 同文件 `:87`、`:114` | 执行步骤与报告 c_oversize 的 state 规则 | :87 删；:114 rule_id 改 `layout/size-cap` |
| 同文件 `:153-154` | 两条 state 决策触发点 | 删 |
| 同文件 `:183-186` Phase 2 | 全是 state 归档 | 整节删，Phase 3/4 改号为 2/3（全仓无 `#phase-` 锚点引用，`grep -rn '#phase' skills` 只命中将删的 health-lint-implementation.md:104） |
| `pipeline/scripts/health-lint.py:2`、`:8-9`、`:1011` | 「14/16 条」与 project scope 列表 | → 10/12；列表删 4 条 `state/*` |
| 同文件 `:209-300` `scan_state` | 4 条规则实现 | 删函数 |
| 同文件 `:489-560` baseline 读写 | 写 / 要求 `devdocs_state_size_bytes`、`lines` | 写入器删 `state/*` 两段；读取器不再要求这两个字段（旧 baseline 多出的字段忽略，不判 corrupt），schema 名不变 |
| 同文件 `:563-597` `apply_baseline` | 两个 `state/*` 分支 | 删；`SIZE_DELTA_IGNORE` 若无他用一并删 |
| 同文件 `:678`、`:755-759` | 注释与 state 扫描调用 | 删；`derived_caps` 若只为 state 服务则同删 |
| 同文件 `:1089-1090` | stderr 汇总的 devdocs-state not_applicable | 删 |
| 同文件 selftest `:800`、`:901-903`、`:933-942` | state 夹具与期望 | 删 |
| 同文件 `:379-390` RETIRED_TERMS | — | 加段 1 两条 |
| `skills/requirements/SKILL.md:138` | 「onboard 提取背景摘要」 | 删该句 |
| `requirements/references/incremental-mode.md:5` | 链到状态模板的推导命令 | 把 F/REQ/AC 推导命令代码块与 ⛔ 裸 grep 说明搬到本文件「编号扫描」节，链接删。T、ADR 两行不搬（T 由 `keel task add` 分配；ADR 取号规则在 `system-design/templates/design-template.md:448`） |
| `skills/retrofit/SKILL.md:3` | 「了解项目上下文用 onboard」 | → 「了解项目上下文用 agent-memory」 |
| `retrofit/SKILL.md:147` | 「允许有 05-bugfix-log.md、00-context.md 等」 | 删 00-context.md |
| `retrofit/SKILL.md:179` | 当前进度 / 待办归 00-context.md | → 「归任务台账（`.keel/bin/keel task list`）」 |
| `retrofit/SKILL.md:223` | 窄例外含 devdocs-state.md | 删该项 |
| `retrofit/SKILL.md:245` | 分支与未提交改动 → 00-context.md | → 「分支与未提交改动看 git」 |
| `retrofit/references/codebase-insight.md:3`、`:10` | 消费方含 onboard | :3 删「onboard、」；:10 删该行 |
| `retrofit/references/realign.md:34` | 「codebase-insight.md 与 00-context.md 可被扫描重建」 | 删「与 00-context.md」 |
| `retrofit/templates/baseline-template.md:20`、`:124`、`:139` | 指向 00-context.md | :20、:124 → 台账；:139 → git |
| `skills/shared/constraints.md:257-258` | `readonly/onboard-read-mode`、`readonly/onboard-update-mode` | 两条都删（读取模式不写由 agent-memory 模式表一处说明） |
| `constraints.md:351` | 执行层载体含 devdocs-state.md | 删 |
| `constraints.md:354` | 症状由 `state/total-size-cap`、`state/line-length-cap` 捕捉 | → 「部分退化症状由 keel K3 / K4（状态载体超长行与超体积）当场拦」 |
| `constraints.md:458` | 「`state/max-id-stale` 不推上界」 | 删该分句 |
| `constraints.md:594` | K3/K4 载体列表 | 删 `00-context.md`、`.claude/rules/devdocs-state.md` |
| `constraints.md:8-10` | spec_version | v29 + notes |
| `skills/shared/devdocs-layout.md:4` | 消费方含「`onboard` §8」 | 删 |
| `devdocs-layout.md:36` | `00-context.md` 登记行 | 删（遗留文件由 `layout/unknown-path` 报出，见 1.3） |
| `devdocs-layout.md:97-99` | 资源目录形态声明来源只有状态模板 | → 「资源目录形态由本清单登记；四个生产方 skill 正文未声明该形态，已知缺口，⛔ 本清单不代表生产方已支持」 |
| `skills/shared/scripts/checks/devdocs-layout:19-21`、`:36`、`:47-48`、`:53-54` | 兼做 state 探针 | 删注释里的 state 探针说明、计数正则里两条 `state/*`、SIZE/LONG 两个计数与两条文案 |
| `checks/test-checks.sh:57-79` | st1/st2 共 4 个 state 用例；st3 第二例用 `state_file` | 删 `state_file` 函数与 4 例；st3 第二例改为放一个 `stray.txt`，期望「1 个待分类路径；baseline 不可读」；末行用例数按实际执行次数改（现脚本 `check "` 12 处、末行写 20，实施时数清再写） |
| `keellib/gates.py:19-22` | 载体 glob 与正则含两个文件 | 删 |
| `tests/test_gates.py:63` | `assertTrue(is_carrier(devdocs-state))` | 改 `assertFalse` |
| `tests/test_gates.py:78-80` | K4 用 00-context.md | 换成 `docs/devdocs/04-dev-tasks-p01.md` |
| `keellib/tasks.py`、`keellib/events.py`、`tests/test_events.py`、4 个 adapter 测试、`adapters/README.md:47`、`:50`、`:67` | — | 见 1.2；:50 devdocs-layout 行删两条 `state/*` |
| `skills/sync/SKILL.md:249` | 沉淀后是 onboard | → 「沉淀后是 agent-memory（更新）」 |
| `sync/references/compound.md:55` | 下一步 onboard 更新上下文 | → 「agent-memory 更新记忆文件」 |
| `skills/verify/references/schema-drift.md:19` | 00-context.md 行 | 删 |
| `AGENTS.md:19` | 举例路径含 `.claude/rules/devdocs-state.md` | 删该例 |
| `README.md:8` | 共 21 个 skill | → 20 |
| `README.md:85`、`:107-110`、`:131` | `/onboard` | → `/agent-memory`，说「先看看项目」 |
| `README.md:123` | 「dev-tasks 并入 system-design…」 | 追加「onboard 并入 agent-memory（`00-context.md`、`.claude/rules/devdocs-state.md` 不再生成，旧文件可删）」 |
| `docs/architecture.md:76-85` | 维度 c 与关键设计 | 维度 c 行 → `layout/size-cap`；:80 「`state/*` 症状规则」→「keel K3 / K4」；:83「16 条中 14 条」→「12 条中 10 条」；:84 删 |
| `architecture.md:123`、`:124`、`:131` | `/onboard` 行；`--bypass-state-check` | :123 删；:124 去掉 bypass 说明；:131 删 `/onboard --realign` |
| `architecture.md:144` | 「+ devdocs-state 模板硬化」 | 删该项 |
| `architecture.md:211`、`:269`、`:275`、`:335` | state 规则、状态模板消费方、onboard 读写差异、onboard §8 | :211 改 K3/K4；:269 删状态模板与 `state/max-id-stale` 两个消费方；:275 删 onboard 半句；:335 删 onboard 半句 |
| `docs/superpowers/specs/2026-12-22-review-batch3b-realign-health-design.md:3` 状态行后 | — | 加一句：「后续：`state/*` 两条探针随 [skill 合并](2026-12-22-skill-merge-design.md) 段 1 删除（devdocs-state.md 不再生成），本稿其余改动不回滚。」 |
| `.claude-plugin/plugin.json`、`plugin.json` | 3.12.0 | 3.13.0 |

保留（命中但不改）：`scripts/check-adapters.sh:9`、`:15` 对 `.claude/rules/` 的豁免（health-lint 仍写 `.claude/rules/.health-baseline.yml`）；`docs/architecture.md:55`（带日期的复盘表）。

### 1.5 验证

```bash
cd /Users/mason/Projects/skills/keel-workflow
X=':(exclude)docs/superpowers :(exclude)spec :(exclude)agents :(exclude)docs/audits'
# 期望 0 行（AGENTS.md 除外；agent-memory 遗留提示 1 行、README 改名说明 1 行为预期）
git grep -n -E 'onboard|00-context|devdocs-state' -- . $X | grep -v -e 'health-lint-disable-line skill/retired-term' -e '^README.md:.*并入' -e '^AGENTS.md' -e RETIRED
git grep -n -E 'state/(total-size-cap|line-length-cap|forbidden-content|max-id-stale)|state-size|state-forbidden' -- . $X | grep -v 'RETIRED_TERMS\|health-lint.py:3[89][0-9]'
test -e skills/onboard && echo LEFT; test -e skills/agent-memory/templates/devdocs-state-template.md && echo LEFT
# 期望 20
ls skills | grep -v shared | wc -l
# 期望各 ≥1（应保留的）
grep -c 'for k in F REQ AC' skills/requirements/references/incremental-mode.md
grep -c '读取' skills/agent-memory/SKILL.md
grep -c 'progress_line' skills/shared/scripts/keellib/events.py
# 工具
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills   # blocker=0 warning=0
python3 skills/pipeline/scripts/health-lint.py --selftest
bash scripts/check-python.sh && bash scripts/check-adapters.sh
bash skills/shared/scripts/checks/test-checks.sh
bash adapters/claude/test.sh && bash adapters/codex/test.sh && bash adapters/agy/test.sh
node adapters/pi/test.mjs && node adapters/opencode/test.mjs
git diff --check
```

---

## 段 2：feature 并入 pipeline

版本：3.13.0 → **3.14.0**；constraints v29 → **v30**（`realign/single-entry` 的定向对齐入口由 feature 改为 pipeline 功能流程，属规则内容）。

### 2.1 落点

| 原文件 | 去向 |
|---|---|
| `skills/feature/SKILL.md`（109 行）正文 :11-105 | 新文件 `skills/pipeline/references/feature-flow.md`。标题沿用原节名（「自动模式检测（三档）」「轻量模式流程」「完整与深度模式」「所有模式进入开发前」「特殊情况」），锚点 `#自动模式检测三档` 不变。删 :107-109 子 Agent 摘要（并入 pipeline 摘要，见下）；删 :39「新项目从头编排可交 pipeline」（已在 pipeline 内） |
| `skills/feature/references/full-mode-steps.md`（33 行） | `skills/pipeline/references/full-mode-steps.md`，链接层级不变（同为 `references/`）；`:26` 链 `../templates/feature-log-template.md` 不变 |
| `skills/feature/templates/feature-log-template.md`（47 行） | `skills/pipeline/templates/feature-log-template.md` |

pipeline frontmatter：`allowed-tools` 取并集，加 `Edit`；`metadata.patterns` → `[pipeline, inversion]`；description → 「选择并编排 keel 的初始化、为已有项目追加或迭代功能、修复、验证、收尾、洞察、设计资产更新、暂缓任务与回扫流程。仅用于 keel 工作；已指定具体 skill 时直接使用它。」

去掉合并后多余的一跳：原「pipeline 委托 feature 时在握手 task 写『文档对齐由 pipeline 后置 verify 完成』，feature 见到就跳过」（`pipeline/SKILL.md:100`、`full-mode-steps.md:28` 末句）。合并后功能流程总在 pipeline 内、后面总有 verify（文档对齐），两处这句删掉，深度模式的文档对齐只由场景表的后置 verify 做一次。dev-workflow 返回 partial 的透传（`full-mode-steps.md:33`）改为「pipeline 按[委托与衔接](../SKILL.md#委托与衔接)的 partial 规则停下」，不再写「feature 也返回 partial」。

### 2.2 改动清单

引用来源：`git grep -n -w feature`（现役范围 22 个文件，其中 7 个是英文词 feature flag / 分支名 / backlog `target_flow` 取值，保留）。

| 文件:行 | 处理 |
|---|---|
| `skills/feature/`（3 个文件） | 搬迁后删目录 |
| `pipeline/SKILL.md:23` | 「→ feature（含开发就绪和开发）」→「→ [功能流程](references/feature-flow.md)（含开发就绪和开发）」 |
| `pipeline/SKILL.md:41` | 「新需求走 feature」→「新需求走功能流程」 |
| `pipeline/SKILL.md:91` | 「轻量模式由 feature 直接追加」→「轻量模式由功能流程直接追加」 |
| `pipeline/SKILL.md:100` | 链接改 `references/feature-flow.md#自动模式检测三档`、`references/full-mode-steps.md`；删「委托 feature 时…避免重复委托」 |
| `pipeline/SKILL.md:142` | 链接改 `references/feature-flow.md#自动模式检测三档` |
| `pipeline/references/realign.md:3` | 「交 feature、bugfix 按…定向对齐」→「按功能（pipeline 功能流程）或缺陷（bugfix）编号定向对齐」 |
| `skills/bugfix/SKILL.md:24` | 「新功能交 feature」→「新功能交 pipeline（功能流程）」（同句后半由段 4 P3-15 改） |
| `skills/dev-workflow/references/realign.md:81` | 「feature（按 F）」→「pipeline 功能流程（按 F）」 |
| `skills/requirements/SKILL.md:138`、`:140` | 「feature 和 bugfix 可委托」→「pipeline 功能流程和 bugfix 可委托」；「由 feature 发起首个需求」→「由 pipeline 功能流程发起」 |
| `requirements/references/context-mode.md:34` | 「由首次 `/feature` 创建」→「由首次功能流程（`/pipeline` 加功能）创建」 |
| `requirements/references/external-insights.md:24`、`:73` | 「下游（feature / system-design / verify）」→「下游（pipeline 功能流程 / system-design / verify）」；:73 链接改 `../../pipeline/references/feature-flow.md#自动模式检测三档` |
| `requirements/references/incremental-mode.md:46` | 「board、feature 与本 skill」→「board、pipeline 功能流程与本 skill」 |
| `skills/retrofit/SKILL.md:27`、`:132`、`:189`、`:200`、`:213` | `/feature` → 「`/pipeline` 加功能」 |
| `retrofit/templates/retrofit-report-template.md:53` | 「添加功能 \| `/feature`」→「添加功能 \| `/pipeline`（说「加功能」）」（渲染模板） |
| `skills/sync/references/absorb-mode.md:52` | 「使用 `/feature`」→「使用 `/pipeline` 加功能」 |
| `skills/shared/constraints.md:334` | `realign/single-entry`：「feature 按 F」→「pipeline 功能流程按 F」；spec_version v30 |
| `skills/shared/devdocs-layout.md:38` | `00-feature-log.md` owner `feature` → `pipeline` |
| `skills/workspace-topology/SKILL.md:103` | 编排层列表删 `feature` |
| `pipeline/scripts/health-lint.py` RETIRED_TERMS | 加段 2 一条 |
| `README.md:8` | 20 → 19 |
| `README.md:143` | 「`/feature` / `/bugfix`」行 → 「Bug \| `/bugfix`」，加功能已在 :82「请 `/pipeline` 添加功能」 |
| `README.md:123` | 追加「feature 并入 pipeline」 |
| `docs/workflows.md:340` | 「直接 `/feature`（其档位表…）」→「直接请 `/pipeline` 加功能（功能流程的档位表…）」 |
| `docs/architecture.md:131` | 「feature 按 F」→「pipeline 功能流程按 F」 |
| `.claude-plugin/plugin.json`、`plugin.json` | 3.14.0 |

保留（英文词或取值，不是 skill 名）：`skills/retrofit/references/new-project-retrofit.md:91`、`retrofit/templates/baseline-template.md:128`（feature flag）；`workspace-topology/SKILL.md:166`、`references/migration.md:98`（分支名）；`skills/shared/scripts/tests/test_backlog.py:41`、`test_schema.py:112-113`（`target_flow` 取值 `feature`，即 pipeline 场景名，`schema.py:156` 不枚举）；`pipeline/SKILL.md:23`、`:124`、`:142` 的场景名 `feature` 与字段 `feature_mode`；`README.md:129` 场景清单。

feature 的私有摘要字段（`mode`、`step_reached`、`dev_workflow_triggered`、`milestones_pending`）：`mode` 已由 pipeline 的 `feature_mode` 承载；`milestones_pending` pipeline 已处理（`pipeline/SKILL.md:73`）；`step_reached`、`dev_workflow_triggered` 由 `stages_completed` 表达，删。

### 2.3 验证

```bash
X=':(exclude)docs/superpowers :(exclude)spec :(exclude)agents :(exclude)docs/audits'
# 期望 0 行
git grep -n -E '(^|[^A-Za-z0-9_/-])/feature([^A-Za-z0-9_-]|$)|\.\./feature/|feature/SKILL|feature/references|skill: feature' -- . $X | grep -v RETIRED
git grep -n -E '交 feature|走 feature|由 feature|feature（含|feature 按|feature、bugfix|`feature` /' -- skills
test -e skills/feature && echo LEFT
# 期望 19
ls skills | grep -v shared | wc -l
# 期望 1：判定表只在一处
git grep -c '深度信号（任一命中' -- skills
# 期望 ≥1：锚点目标存在
grep -c '^## 自动模式检测（三档）' skills/pipeline/references/feature-flow.md
grep -c '^## 开发就绪\|^## 调度原则' skills/pipeline/references/full-mode-steps.md
# 期望 0：多余握手已删
git grep -n '文档对齐由 pipeline 后置 verify 完成' -- skills
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills   # blocker=0 warning=0
wc -l skills/pipeline/SKILL.md   # ≤ 500
git diff --check
```

---

## 段 3：code-quality 统一规范入口（吸收 testing-guide、doc-organization）

版本：3.14.0 → **3.15.0**；constraints 不升（只改 :237 一个链接）。

### 3.1 结构

| 文件 | 内容 | 来源 |
|---|---|---|
| `skills/code-quality/SKILL.md` | 路由表（写/审代码 → `references/code.md`；写/审测试 → `references/testing.md`；写/审技术文档 → `references/documentation.md`）+ 跨维度共用：`## Code Review` 的「反馈分级」与 M1 加的 P1/P2/P3 映射（现 :248-276）、MTE 一句定义 | 现 SKILL.md |
| `references/code.md` | 现 SKILL.md :19-247 的代码维度正文（MTE 细则、核心阈值表、模块设计、命名、注释、日志、错误处理、安全、类型、状态、设计原则、可测试性、过度设计、设计模式、重构指导）；节名不变以保锚点 | 现 SKILL.md |
| `references/testing.md` | testing-guide SKILL.md :24-199（金字塔、核心阈值表、各类约束、分支覆盖分析、Quick Reference）+ core-concepts.md 中金字塔未覆盖的要点（数字删掉，改指本文件核心阈值表）+ 指向下列五份的索引 | testing-guide |
| `references/testing/{unit,integration,e2e}.md`、`references/testing/branch-coverage.md`、`references/testing/mutation.md` | 原 `templates/unit-testing.md`（227）、`integration-testing.md`（267）、`e2e-testing.md`（263）、`branch-coverage-analysis.md`（225）原样搬；`mutation-testing.md`（713）每种语言只留「安装 + 运行命令 + 最小配置」，≤ 25 行 / 语言 | testing-guide |
| `references/documentation.md` | doc-organization SKILL.md :7-70 五条原则 | doc-organization |
| 现 `references/{mte-examples,naming-examples,refactor-signals,review-rubric}.md` | 不动 | — |

frontmatter：`allowed-tools` 三者并集即现 code-quality 的 `Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion`（doc-organization 的是子集）；description → 「编写或审查代码、测试代码、技术文档时提供规范：代码（MTE、命名、注释、日志）、测试（断言、Mock、覆盖率与变异阈值、分支覆盖）、文档信息组织（五条原则）。系统性重构执行用 refactor；设计 keel 用例文档用 verify；仅查 Markdown 排版用 markdown-style。」

### 3.2 testing-guide 去留（S-08 / S-09）

现 `skills/testing-guide/` 共 10,258 行（`find skills/testing-guide -type f | xargs cat | wc -l`）。

| 文件 | 行数 | 处理 | 理由 |
|---|---|---|---|
| `SKILL.md` | 240 | 正文并入 `references/testing.md`，删 :200-233 模板索引中指向已删文件的行、:235-240 协作节（code-quality 路由表替代） | — |
| `templates/best-practices/`（8 个文件） | 6,487 | 删 | 通用框架知识，不含 keel 概念，仓内无其他 skill 引用 |
| `templates/test-examples.md` | 975 | 删 | 与 best-practices 重复 |
| `templates/ci-integration.md` | 703 | 删 | 超出「编写或审查测试」范围，3 处写死 80% |
| `templates/core-concepts.md` | 158 | 要点并入 testing.md 后删 | 与金字塔重叠，3 处写死 80%（:22、:33、:34） |
| `templates/mutation-testing.md` | 713 | 压到约 200 行，搬入 `references/testing/mutation.md` | 启用变异测试时要配置 |
| `templates/unit-testing.md`、`integration-testing.md`、`e2e-testing.md` | 757 | 原样搬 | 执行时要的写法 |
| `templates/branch-coverage-analysis.md` | 225 | 原样搬 | 含 keel 专有规则 |

保留合计约 1,180 行 + `testing.md` 约 200 行 ≈ 1,380 行；删除约 8,320 行，压缩约 510 行。

### 3.3 改动清单

引用来源：`git grep -n -E 'testing-guide|doc-organization|code-quality/SKILL\.md#(注释规范|日志规范|设计原则代码级|核心阈值表)'`（现役 21 个文件；其中 `onboard/SKILL.md` 已在段 1 删，`feature/references/full-mode-steps.md` 已在段 2 搬到 pipeline）。`code-quality/SKILL.md#反馈分级` 的 3 处（`dev-flow/SKILL.md:68`、`dev-workflow/references/ui-quality-checklist.md:4`、`verification-flow.md:38` 第一处）留在 SKILL.md，不改。

| 文件:行 | 处理 |
|---|---|
| `skills/testing-guide/`、`skills/doc-organization/` | 按 3.1 / 3.2 搬迁后删目录 |
| `code-quality/SKILL.md:218` | 「详细测试编写规范见 `/testing-guide`」→ 随该节进 code.md，改链 `testing.md` |
| `skills/bugfix/SKILL.md:250` | `/testing-guide` → `[测试规范](../code-quality/references/testing.md)` |
| `skills/dev-flow/SKILL.md:170` | `/testing-guide` → 删（`/code-quality` 已在同格） |
| `dev-workflow/references/skeleton-examples.md:5` | `code-quality/SKILL.md#注释规范` → `code-quality/references/code.md#注释规范` |
| `dev-workflow/references/verification-flow.md:38` | `code-quality/SKILL.md#核心阈值表` → `references/code.md#核心阈值表`；`testing-guide/SKILL.md#核心阈值表` → `code-quality/references/testing.md#核心阈值表` |
| `pipeline/references/full-mode-steps.md:28` | 「编码遵循 code-quality 和 testing-guide」→「编码遵循 code-quality」 |
| `skills/refactor/SKILL.md:29`、`:54`、`:120`、`:210`、`:238`、`:242`、`:253`、`:278` | :120 锚点改 `references/code.md#核心阈值表`；:210 改 `references/testing.md#核心阈值表`；其余 `/testing-guide` → `/code-quality` 测试规范（:236-280 整段由段 4 S-02 压缩，本段只改名，避免同一行改两次时以段 4 为准） |
| `refactor/references/devdocs-integration.md:41` | `/testing-guide` → `/code-quality`（测试规范） |
| `skills/shared/card-flow.md:5` | 「写测试按 [`/testing-guide`](../testing-guide/SKILL.md)」→「写测试按 [测试规范](../code-quality/references/testing.md)」；`/code-quality` 链接改 `references/code.md` |
| `skills/shared/constraints.md:237` | 「[doc-organization 原则 5](../doc-organization/SKILL.md)」→「[文档组织原则 5](../code-quality/references/documentation.md)」 |
| `skills/system-design/SKILL.md:60` | `../doc-organization/SKILL.md` → `../code-quality/references/documentation.md` |
| `system-design/references/solid-principles-guide.md:5` | `#设计原则代码级` 锚点改到 `references/code.md` |
| `system-design/templates/log-design-guide.md:5`、`:10`、`:14`、`:32` | `#日志规范` 锚点改到 `references/code.md`（模板内相对路径按渲染落点核对，现状若不是仓内路径则只改文字） |
| `system-design/templates/task-template.md:109` | 「摘录自 `/testing-guide` 核心阈值表」→「摘录自 `/code-quality` 测试规范的核心阈值表」 |
| `skills/verify/SKILL.md:3` | description「编写测试代码用 testing-guide」→「编写测试代码用 code-quality」 |
| `verify/references/case-design.md:150`、`:154`、`:159` | 链接与名称改 `code-quality/references/testing.md` |
| `verify/templates/test-cases-template.md:43`、`:134`；`verify/templates/unit-test-template.md:12` | 「摘录自 /testing-guide 核心阈值表」→「摘录自 /code-quality 测试规范核心阈值表」（渲染模板，保留摘录数字） |
| `references/testing/mutation.md`（原 :673） | 「`/testing-guide` 核心阈值表」→「[核心阈值表](../testing.md#核心阈值表)」 |
| `pipeline/scripts/health-lint.py` RETIRED_TERMS | 加段 3 一条 |
| `README.md:8` | 19 → 17 |
| `README.md:123` | 追加「testing-guide、doc-organization 并入 code-quality」 |
| `README.md:151`、`:152`、`:156` 独立工具表 | 删 :152、:156 两行；:151 code-quality 行用途改「代码 / 测试 / 文档组织规范：MTE、阈值、命名注释日志、断言与 Mock、覆盖与变异、五条文档原则、Review 分级」 |
| `docs/architecture.md:354`、`:374` | 决策记录，不改 |
| `.claude-plugin/plugin.json`、`plugin.json` | 3.15.0 |

### 3.4 验证

```bash
X=':(exclude)docs/superpowers :(exclude)spec :(exclude)agents :(exclude)docs/audits'
# 期望只剩 docs/architecture.md:354、:374 两行（决策记录）
git grep -n -E 'testing-guide|doc-organization' -- . $X | grep -v RETIRED
# 期望 0：旧锚点
git grep -n -E 'code-quality/SKILL\.md#(注释规范|日志规范|设计原则代码级|核心阈值表)' -- skills
test -e skills/testing-guide && echo LEFT; test -e skills/doc-organization && echo LEFT
ls skills | grep -v shared | wc -l   # 17
# 期望 ≥1：锚点目标存在
grep -c '^## 核心阈值表\|^### 核心阈值表' skills/code-quality/references/code.md skills/code-quality/references/testing.md
grep -c '^## 注释规范\|^## 日志规范\|^## 设计原则（代码级）' skills/code-quality/references/code.md
grep -c '^## 反馈分级\|^### 反馈分级' skills/code-quality/SKILL.md
# 期望 0：testing reference 之外不写阈值数字（渲染模板的「摘录自」行除外）
git grep -n '≥ *80%' -- skills ':(exclude)skills/code-quality/references/testing.md' | grep -v '摘录自'
# 体积
find skills/code-quality -type f | xargs cat | wc -l    # 约 1,380 + 现 633 - 已搬出的 SKILL 正文
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills   # blocker=0 warning=0（含 size-cap）
git diff --check
```

---

## 段 4：bugfix、refactor 执行引用 card-flow；剩余精简项

版本：3.15.0 → **3.16.0**；constraints v30 → **v31**（S-05 删 `doc/two-kinds` 与两类标记、S-06 删完成门细节，均为规则内容）。

### 4.1 card-flow 接入

| skill | 改动 | 插槽取值（宿主须定义，写在宿主 SKILL.md 一处） |
|---|---|---|
| bugfix（`SKILL.md:81-122`、`:185-222`） | Step 3「编写失败测试」只留一句「按 card-flow § bugfix 简单流程，测试名不带 BUG 编号」，删 :85-103（测试结构示例、验证测试有效性）；Step 4 删 :106-114（修复原则与「参考 `/code-quality`」，card-flow :5 已有）；Step 5 :116-122 删（card-flow 第 4、6 步已覆盖跑到绿与回归）；Step 7 保留 N+1 仓提交说明与「提交信息不带 keel 编号、在日志登记修复提交」，删 :191-221 提交前检查、格式与示例（指 `constraints.md#提交信息`） | M1 已定：验收依据 = 复现条件与已证实根因；提交登记 = 缺陷记录「修复提交」；免 Commit T、注错、冻结检查 |
| refactor（`SKILL.md:236-336`） | Step 3「补充/新建测试」与 Step 4「执行重构」合并成「每个重构项按[单卡流程](../shared/card-flow.md)做：表征测试先全绿（card-flow 第 2 步的表征类），重构后保持全绿」；保留 4.2 重构手法表与 UI 三条（refactor 独有）；删 4.1、4.3、4.4 与 3.1-3.4（S-02） | 验收依据 = 重构前行为（表征测试）；提交登记、注错记录 = `05-refactor-report.md` 对应重构项；冻结检查 = `git diff <Commit T> <Commit 1> -- <测试文件>` 为空 |

### 4.2 精简项

S/P 原文在 `merged.json`（title 带「[M2 精简篇幅]」）；行号已按 4243db8 重新核对。

| # | 文件:行 | 处理 |
|---|---|---|
| S-02 | `refactor/SKILL.md:20-45`（重构安全原则框图）、`:59-99`（Workflow 流程图，复述各 Step 标题）、`:132-177`（审查报告模板）、`:194-206`（只有注释的占位 bash）、`:376-405`（Constraints 复述各步） | 删框图与流程图；审查报告模板移入 `references/report-template.md` 末尾（该文件现 71 行，只有重构报告模板）；占位 bash 删；Constraints 只留各 Step 未写过的条目。`references/rewrite-flow.md:10`、`:46` 与 `references/error-handling.md:27-28` 的 80% → 「达标值见 code-quality 测试规范核心阈值表」 |
| S-03 | `adversarial-review/SKILL.md:110-180`（S3 调度、失败分类、截断、额度耗尽）、`:129`、`:167`、`:335` | S3 只留降级链顺序（T1→T1b→T2→T3 各一行）+「失败分类、截断判定、JSON 校验优先级见 [集成文档](references/external-reviewer-integration.md)」；SKILL 独有的两条约束（截断不得当 PASS、额度耗尽报三项后停下）先移进集成文档对应节再删原段；集成文档 :263 反指 SKILL「§ T1 第 5 步」改为指本文件内节；删 :129「原实现是…」、:167「为什么单列这条」与 :335 复盘句，只留「手动多轮同样计轮次」 |
| S-04 | `sync/SKILL.md:44`（四个子模式已合并的历史）、`:63-74` 与 `:92-118` 两张概览图、`:217-233` 路由表、`:234-243`；`sync/references/health-scoring.md` 路由表 | 路由表只留 SKILL.md 一份并补上 health-scoring 独有的 Schema drift 行，health-scoring 删表改链接；删 :44 历史与 :234-243；两张图只留基线追溯范围那段规则（原 :72-74） |
| S-05 | `shared/constraints.md:3`、`:18-23`、`:188-189` 两行、25 处 `[新增]`、1 处 `[现状]`；带 `-新增` 的锚点链接；`pipeline/references/realign-scope-health.md:35`、`:45-47` 的 [现状]/[新增] 列与 `:51`、`:86`；`health-lint-implementation.md:18`；`docs/architecture.md:162`、`:191-198` | 删全部 `[新增]`/`[现状]` 标记与 :18-23 的 T-106 起源和两类内容说明（保留 :24-30 准入三条，AGENTS.md 引用它）；§4 只留 `[FUTURE]` 一态；锚点链接同提交改新锚点（现 9 处，段 2 后 3 处在 `pipeline/references/feature-flow.md`，总数不变）；realign-scope-health 删那一列；architecture.md :162 改「§4 FUTURE 标注」，:191-193「doc/two-kinds 的由来」节删，:197-198 两条 future/use-* 删 |
| S-06 | `constraints.md:49`、`:533`、`:535`、`:550`、`:562` | :49 删「此前从未写下，导致…」半句；:533 缩成「sha 失效按工具报错处理」；:535 已知限制删；:550 只留「审查不提供跳过通道」；:562 理由段删到一句。（S-06 原列的测试文件路径正则 M1 已处理） |
| S-10 | `bugfix/SKILL.md:124-184` | 记录模板 :130-174 移到新文件 `skills/bugfix/templates/bugfix-log-entry.md`，记录要点表 :175-184 并成模板字段旁的「必填」标注；SKILL 只留「追加到 `05-bugfix-log.md`，按[记录模板](templates/bugfix-log-entry.md)」与严重程度分档一行。约束节 :235-241 记录约束与模板必填标注重复的删 |
| S-11 | `code-self-describe/SKILL.md:136-153` | 删内联模板代码块，只留 :134 指针 |
| P3-15 | `bugfix/SKILL.md:24` 后半、`:285` | :24「代码质量改进交 requirements（吸收外部资料）」→「本次不处理的改进 `backlog park <BUG 编号>`」；:285「创建改进建议（可选，交 requirements 吸收外部资料）」→「`.keel/bin/keel backlog park <BUG 编号> --note "<一句话>" --by bugfix`」 |
| — | `pipeline/scripts/health-lint.py` RETIRED_TERMS | 加段 4 一条 |
| — | `.claude-plugin/plugin.json`、`plugin.json` | 3.16.0 |

### 4.3 验证

```bash
# 期望 0
git grep -n -F '[新增]' -- skills; git grep -n -F '[现状]' -- skills
git grep -n -E 'constraints\.md#[^)]*新增' -- skills
git grep -n -E 'T-106 识别|doc/two-kinds' -- skills
git grep -n -E '原实现是|为什么单列这条|本仓实证' -- skills/adversarial-review/SKILL.md
git grep -n -E '四个子模式已合并' -- skills/sync
git grep -n '偏差类型' -- skills/sync/references/health-scoring.md
git grep -n -E 'EXT_PENDING|此前从未写下|已知限制：多张卡' -- skills/shared/constraints.md
git grep -n -E '代码质量改进交 requirements|创建改进建议' -- skills/bugfix
git grep -n '80%' -- skills/refactor
grep -c '^```markdown' skills/code-self-describe/SKILL.md   # 比改前少 1
# 期望 ≥1（应保留的）
git grep -c 'card-flow.md' -- skills/bugfix/SKILL.md skills/refactor/SKILL.md
git grep -c '降级' -- skills/adversarial-review/SKILL.md
git grep -c 'backlog park' -- skills/bugfix/SKILL.md
grep -c 'FUTURE' skills/shared/constraints.md
test -f skills/bugfix/templates/bugfix-log-entry.md && echo OK
# 改后列出全部 constraints 锚点，逐个对照 constraints.md 标题（人工核对，skill/dead-link 不查锚点）
git grep -h -o -E 'constraints\.md#[^)]+' -- skills | sort -u
python3 skills/pipeline/scripts/health-lint.py --skills-dir skills   # blocker=0 warning=0
wc -c skills/adversarial-review/SKILL.md   # < 21946（现值）
git diff --check
```

---

## 汇总

| 段 | 版本 | constraints | skill 数 | 改动文件数（估） | 净行数（估） |
|---|---|---|---|---|---|
| 1 | 3.13.0 | v29 | 21 → 20 | 删 3，改约 40（26 个引用文件 + tasks.py / events.py / test_events.py / 4 个 adapter 测试 / adapters/README.md / 3b 设计稿 / 2 个 manifest） | 约 −1,000 |
| 2 | 3.14.0 | v30 | 20 → 19 | 删 3、新建 3（搬迁），改约 22 | 约 −20 |
| 3 | 3.15.0 | 不升 | 19 → 17 | 删 16、搬 7、新建 3，改约 22 | 约 −8,800 |
| 4 | 3.16.0 | v31 | 17 | 新建 1，改约 14 | 约 −400 |

## 留给实施者的

- 1.2 `progress_line` 的具体代码与 4 个 adapter 用例的夹具写法；Codex / agy / Pi 的 SessionStart 是否在压缩后触发，实测后写进 `adapters/README.md` 的实测表（:120 一带），测不到就写「未实测」。
- `health-lint.py` 删 `state/*` 后，`derived_caps`、`SIZE_WARN`、`SIZE_BLOCK`、`SIZE_DELTA_IGNORE` 等常量是否还有他用，按 `grep` 结果决定删留。
- `test-checks.sh` 末行用例数：现 `check "` 12 处、末行写 20，删用例后数清实际执行次数再写。
- 段 3 `mutation.md` 每种语言留哪几行（上限 25 行 / 语言）；`testing.md` 从 core-concepts 吸收哪些要点（不带数字）。
- 段 3 `log-design-guide.md` 是渲染模板，其中指向 code-quality 的相对路径在仓内是否成立（`skill/dead-link` 跳过 templates/），按落点核对后只改到正确为止。
- 段 4 S-05 改锚点时先跑 `git grep -o 'constraints.md#[^)]*' -- skills | sort -u`，删标记后逐个对照新标题。
- 每段提交前用 `adversarial-review` 或 `codex exec … < /dev/null` 审该段 diff，审到 PASS 再进下一段。
