---
name: dev-workflow
description: 执行或恢复 keel 开发任务，支持单项、批量和明确授权的无人值守。任务拆分用 system-design；非 keel 开发用 dev-flow。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, TodoWrite, Task
metadata:
  patterns: [pipeline, reviewer]
  interaction: multi-turn
  handoff: yaml-summary-v1
spec_version: 4.0
spec_version_notes: |
  4.0 = 一卡一上下文（删 Test/Impl 双子代理）+ 按审查组集中审查（删逐卡自审与 INT）+ 外审选异种模型；
        Commit T 与行为卡测试提交由完成门检查。设计稿 docs/superpowers/specs/2026-12-21-dev-workflow-lean-design.md，更早历史见 git log
---

# 开发工作流

门控标记、yaml-summary-v1、Task 委托、用户确认、Recovery、质量地板、完成门、review_profile 与台账字段见 [共享约束](../shared/constraints.md)，本文件只写 dev-workflow 自己的流程。

## 触发与入口

用户开始、批量、继续开发任务（「开始 T-03」「把剩下的都跑完」「无人值守跑 F-001」）。拆任务用 system-design（拆任务），修 Bug 用 `/bugfix`。支持中英文提问，统一中文回复。

| 指定符 | 示例 | 说明 |
|--------|------|------|
| 单任务 | `T-03` | |
| 范围 / 枚举 | `T-01~T-05` / `T-01,T-03` | |
| 目标 / 需求条目 | `F-001` / `REQ-001`（存量 `US-001`） | 按 `关联需求` 反查任务 |
| 轻量入口 | 直接描述任务 + 验收标准 | 无 04 文档也可进入：按 [inline-entry.md](references/inline-entry.md) 物化 stub 后走单任务；review_profile 下限 guarded |

⛔ 没有 `M-XXX` 指定符：里程碑不是执行单元，要跑某段就按它的 F 或 T 范围指定。

**跑到一半停下来是正常的。** `01-requirements.md` 划了里程碑时，一段做完会停下来请用户实际用一遍；用户说「能用」继续下一段，说「有问题」先修。不划里程碑的项目没有这个停点。分段规则见 [task-orchestration.md](references/task-orchestration.md)。

协议参数（无人值守、自动提交、审查档位、跳过追溯等）由编排层从用户的自然语言归一化后下传（[`task/intent-normalization`](../shared/constraints.md)）；无人值守与自动提交须用户明说，超出授权的不可逆动作在发生时就地确认（[`task/consent-at-action`](../shared/constraints.md)）。无人值守细则见 [auto-mode.md](references/auto-mode.md)。

**前置**：`docs/devdocs/04-dev-tasks.md` 中任务已定义（关联需求、验收标准、测试方法），或走轻量入口。

**探索模式**：原型、技术调研可不写 AC 与追溯、可不做 Commit T，但绿验 `skipped/todo=0` 与至少 1 条目标行为证据不能少；`task set <id> --exploration-mode true` 登记，事后由用户确认目标行为再补 AC。

### 失效任务卡（⛔ 阻断）

任务卡带 `superseded_by` → 立即停止：

```text
⛔ T-01 已被 ADR-015 取代（superseded_by: ADR-015）
   照它执行会复原已被删除的设计。请先读 ADR 确认当前决策，再决定：
   (a) 做新决策下的等价工作 → 用 system-design（拆任务）立新任务
   (b) 确实要复原旧行为 → 需先推翻该 ADR
```

失效卡看起来完全正常，警告会被当噪音划过，所以阻断；⛔ 不提供跳过。

## 审查组

- 每张卡最多关联一个 F（system-design 拆任务时保证），属于且只属于一个审查组，记在台账字段 `batch`：有 F 的卡组名为该 F 编号；没有 F 的卡（基础设施、约束、无 F 的轻量入口）组名为本卡编号。
- 建卡时写入：`task add --batch F-xxx`；不传时工具缺省为新分配的编号。
- 审查以组为单位在组内卡全部提交后集中做一次（[§组审查](#组审查)），每张卡自己不审查。

## 做一张卡

主会话与被派执行者共用以下流程（被派执行者另见 [executor-mode.md](references/executor-mode.md)）。写代码按 [`/code-quality`](../code-quality/SKILL.md)（注释、日志规范），写测试按 [`/testing-guide`](../testing-guide/SKILL.md)，UI 按 [`/ui-orchestrator`](../ui-orchestrator/SKILL.md) 与 [ui-quality-checklist.md](references/ui-quality-checklist.md)。

1. **读卡**：任务定义、关联 AC、03 用例、相关代码；状态、依赖、档位读生成区或 `task get <id>`。失效卡见上；依赖为 `待开发` 时先做依赖，为 `进行中` 时停下（见 [§停点与问用户](#停点与问用户)），为 `review_pending` 时照常开工（同组的卡要等组齐才审，这里等会互相卡死）。执行期按实际改动复核风险信号，命中高于当前档的信号就升档，只升不降（[task-orchestration.md](references/task-orchestration.md)）。
2. **写测试**：断言来自 01 的 AC 与 03 的用例。行为卡的新测试在旧代码上应失败，且不引入基线外的新失败；`move` 卡与表征测试（期望值取自当前行为）应全绿。接口骨架只写到能编译，判据见 [skeleton-examples.md](references/skeleton-examples.md)。代码与测试里 ⛔ 不写 keel 编号。只有轻量入口（无 01/02/03）先写一份简短契约（输入、输出、边界、异常）作测试依据，其余不写契约。
3. **Commit T**：只含测试文件和让测试能编译的骨架。复用已冻结的测试集时不产生新 Commit T，登记被复用的那个测试提交。
4. **写实现、重构**：跑到绿，`skipped/todo = 0`。Commit T 之后 ⛔ 不改测试；怀疑测试本身有错 → 停下问用户。
5. **注错一次**：在实现里临时引入一处错误，确认至少一条本卡测试变红，还原并复绿；位置与变红的测试名写进 `audit/<id>/`。复用已注错的测试集时不重复。
6. **取证**：逐条本卡 AC 给可定位证据（测试断言、命令输出、截图）；对照声称与实际 diff，未解释的大块改动要么补关联要么撤掉；按 verify [运行测试](../verify/references/run-and-accept.md#运行测试)跑受影响测试。
7. **Commit 1**（代码）。`mode` 不是 `inline` 时按 [§提交](#提交)拆仓。

**无可测行为的卡**：任务卡 `TDD 模式` 为 `⚪ 不适用`，或只关联制品型 AC（带档 AC、存量 CON）时，不做 Commit T 与注错，按任务卡「测试方法」取证——可执行命令在改动前后各跑一次（应先败后过），人工核对留谁、何时、观察到什么；登记 `--test-exempt-reason "<⚪ 不适用 / 制品型：一句话>"`。

**断点续做**：看 git 与台账——没有 Commit T 登记 → 从第 2 步开始；有 Commit T 无 Commit 1 → 从第 4 步开始；两者都有 → 从第 6 步开始。工作区有与本卡无关的改动 → 问用户（stash / 忽略 / 终止）。已完成以完成门为准，不另行复核。

**子代理只用于**：一次调用多于 1 张卡时每卡 1 个（按本流程做整卡，交回交卡字段）；读大输出（全量测试、大日志，只回失败摘要和退出码）；组审查。⛔ 不为契约、测试、实现、单卡验收单开子代理。

## 一次调用

1. 未收尾的卡命中 [realign.md § v6→v7](references/realign.md#v6--v7审查组--行为卡测试提交) 的判据时先按该节迁移。解析指定符、拓扑排序（循环依赖报错并列出路径）、里程碑分段，见 [task-orchestration.md](references/task-orchestration.md)。批量时批初跑一次测试基线。
2. 逐卡做 [§做一张卡](#做一张卡)：单卡在当前会话做；多于 1 张卡时每卡派 1 个子代理。驱动会话收交卡、登记（[§任务台账](#任务台账流程状态的唯一载体)）、过完成门。
3. 某审查组的卡全部提交（`task list --fields id,status,batch` 中该组没有 `待开发` / `进行中`）→ 立即做该组审查。
4. 段末人工验证停点（在该段各组审完之后）。
5. **收尾，每次调用都做**：受影响测试（单卡）或全量测试加追溯（批量），规则按 verify [运行测试](../verify/references/run-and-accept.md#运行测试)，开发自跑，不派 QA；`/sync`；`/code-self-describe --update`（`code_metadata_write_policy` 为 `explicit_opt_in` 时跳过并在摘要里记 `skipped: code_metadata_write_policy=explicit_opt_in`）；Commit 2（文档与台账）；批量另做 `/compound`。向用户报告本次涉及各组的状态：已审结论，或「还差 N 张卡未提交」。AGENTS.md 只在「当前状态」节已有任务字段时做文本替换，⛔ 不改其他章节、不新增进度快照。

## 组审查

做法见 [verification-flow.md § 组审查](references/verification-flow.md#组审查)。要点：

- 材料：组内各卡登记提交的合集（`task diff`），落盘位置见上述引用。
- 依据：F 组按该 F 的 AC、02 设计、03 用例，并在当前代码上跑该 F 的验收测试；无 F 的组按卡关联的约束，轻量入口按简短契约。
- 深度按档（[constraints.md § review_profile 四档](../shared/constraints.md#review_profile-四档)）：verify（运行与验收，验实现；UI 卡有设计稿时同一次调用里做 UI 对齐）；组内有 guarded/audit 卡时加一次异种模型外审，选择规则按 [adversarial-review](../adversarial-review/references/external-reviewer-integration.md)。
- 范围外发现 `backlog park`；Blocker 开修复卡（`--derived-from`，同组 `--batch`）按做卡流程修，复审看修复卡改动并重跑原来失败的验收场景。
- 通过 → 组内卡转 `已完成`；未过 → 保持 `review_pending`。

用户经 verify（清审）发起时走同一套。

## 停点与问用户

| 情形 | 动作 |
|---|---|
| 依赖处于 `进行中` | 问用户（等待 / 跳过本卡 / 终止）；无人值守时 fail-fast |
| 怀疑测试本身有错 | 停下问，⛔ 不改测试 |
| 实现连续 3 次跑不绿 | 停下报告失败测试与尝试，交用户 |
| 工作区有无关改动 | 问用户（stash / 忽略 / 终止） |
| 组审查第二轮仍有 Blocker | 停下交用户，⛔ 不自动循环 |
| 外审方全不可用（`EXT_BLOCKED`） | 停下交用户，⛔ 不退回同模型 |
| 里程碑段末 | 停下请用户实际使用 |
| 提交 | 条件——Commit T：新测试按预期失败且无基线外新失败；Commit 1：测试全过且无 Blocker。满足时用户授权了自动提交或无人值守就直接提交，否则按 [`task/consent-at-action`](../shared/constraints.md) 确认 |

无人值守下各确认点的处理见 [auto-mode.md](references/auto-mode.md)。

## 提交

- 每张卡独立提交；代码（Commit T、Commit 1）与文档（Commit 2，可按批一次）分开，见 [task-orchestration.md § 原子提交规则](references/task-orchestration.md#原子提交规则)。
- 提交信息遵循 [`/commit-convention`](../commit-convention/SKILL.md)，标题描述可观察结果，body 写 `Why:`（代码表达不了的取舍，机械变更可省）与 `Tests:`（实际执行过的命令）；⛔ 不写占位文本（模板原文、`TODO`、`N/A`、「测试通过」）。
- ⛔ commit 里不写 keel 编号与流程状态（批次、降档理由归台账）。唯一例外：`shell` 拓扑的外壳仓 Commit 2 带 `T-XX`、body 列各子模块 SHA（[protocol.md §6.3](../workspace-topology/references/protocol.md)）。
- `mode` 不是 `inline` 时展开为 N+1 仓提交：Commit 1 每个有变更的代码根一个 commit，Commit 2 是外壳仓一次 commit（文档 + 子模块指针；`linked` 无指针、各仓各自提交）。协议见 [workspace-topology protocol.md § N+1 仓提交协议](../workspace-topology/references/protocol.md)，代码根取自握手 `workspace_context.code_roots`。此时单次提交不可用，提示后忽略。
- 提交前每个变更的子模块 `git -C <path> symbolic-ref -q HEAD` 失败 → ⛔ 阻塞，处置见 [migration.md § detached HEAD 处置](../workspace-topology/references/migration.md#detached-head-处置)。
- 文件移动、删除用 `git mv` / `git rm`（[`/git-safety`](../git-safety/SKILL.md)）。

## 任务台账（流程状态的唯一载体）

字段语义见 [constraints.md § 任务台账协议](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)。写权按 `ledger/state-writers`：由驱动本 skill 的会话写，派出做卡的子代理不写，把 sha、测试结果、注错记录随交卡消息交回。命令均为 `.keel/bin/keel …`，工具未就绪或被拦见 [§ keel 工具](../shared/constraints.md#keel-工具)。

```bash
.keel/bin/keel task set <id> --status 进行中                                    # 开工
.keel/bin/keel task commit <id> <repo>@<Commit T sha> --kind test --note "<一句话>"
.keel/bin/keel task commit <id> <repo>@<Commit 1 sha> --note "<一句话>"          # 每个代码仓一条
.keel/bin/keel task set <id> --record audit/<id>/ --status review_pending \
    --due <sprint:ID|YYYY-MM-DD> --pending-reason deferred-<fast|guarded|audit>
# move 卡：最后一条改为 --status 已完成
# 无可测行为的卡：最后一条加 --test-exempt-reason "<原因>"，不登记 Commit T 与 --record
```

| 时机 | 命令 |
|---|---|
| 组审查通过 | 组内各卡 `task set <id> --status 已完成`；做了外审的加 `--ext-review-state <值>`（由 L2 yaml 派生） |
| 完成门报「代码还没合入」，而代码确已合到别的分支 | `task commit <id> <repo>@<合入后 sha> --kind integration --branch <目标分支> --note "<一句话>"` |
| 跳过后置测试 / 带理由降档 | `--skip-trace-reason "<原因>"`（批量报告单列，标 `postcheck_pending`）/ `--profile <档> --profile-downgrade-reason "<理由>"` |
| 执行中派生的新任务 | `task add --title "<标题>" --source dev-workflow --derived-from <id> --batch <本组>`，再由 system-design（拆任务）补定义块 |
| 范围外的发现 | `backlog park <源编号> --note "<一句话>" --by dev-workflow` |

完成门（`task set --status 已完成|review_pending` 时检查测试提交、顺序、冻结、注错记录、合入、纯移动）见 [constraints.md § 完成门](../shared/constraints.md#完成门工具检查)，被拦时按报错给的出路处理。登记的 sha 解析不到（rebase / squash 后失效）时同节有出路；⛔ 不因定位不到提交就判审查通过。

## 子 Agent 摘要格式

作为子 Agent 运行时，envelope 遵循共享约束 §2 `yaml-summary-v1`；私有字段放 `summary.details`：

| details 字段 | 含义 |
|---|---|
| `tasks` | 每卡：编号、Commit T / Commit 1 sha、测试结果与退出码、注错记录、状态 |
| `groups` | 每个涉及的审查组：已审（结论、`ext_review_state`）或「还差 N 张未提交，组齐后审」 |
| `commits.docs` | Commit 2 |
| `decision_log` | 升档、重试、Blocker 修复、问用户等关键决策 |
| `current_milestone` / `milestones_pending` | 仅分段执行：当前段、等待人工验证的段。**必须随信封上传**，否则上层会把「等人验证」当成完成继续收尾 |

`next_recommended` 常用 `/sync`；已完成 Commit 2 时可推荐 `/compound` 或为空。

## 参考资料

- [task-orchestration.md](references/task-orchestration.md)：指定符、拓扑排序、里程碑分段、检查点、批量报告
- [verification-flow.md](references/verification-flow.md)：组审查、move 判定
- [auto-mode.md](references/auto-mode.md)：无人值守
- [inline-entry.md](references/inline-entry.md)：轻量入口
- [executor-mode.md](references/executor-mode.md)：被派执行者
- [skeleton-examples.md](references/skeleton-examples.md)、[ui-quality-checklist.md](references/ui-quality-checklist.md)
- [realign.md](references/realign.md)：spec_version 回扫与升级迁移
