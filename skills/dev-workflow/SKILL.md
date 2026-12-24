---
name: dev-workflow
description: 执行或恢复 keel 开发任务，支持单项、批量和明确授权的无人值守。任务拆分用 system-design；非 keel 开发用 dev-flow。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, TodoWrite, Task
metadata:
  patterns: [pipeline, reviewer]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 开发工作流

门控标记、yaml-summary-v1、委托、用户确认、Recovery、质量地板、完成门、review_profile 与台账字段见 [共享约束](../shared/constraints.md)，本文件只写 dev-workflow 自己的流程。

## 触发与入口

用户开始、批量、继续开发任务（「开始 T-3」「把剩下的都跑完」「无人值守跑 F-1」）。拆任务用 system-design（拆任务），修 Bug 用 `/bugfix`。支持中英文提问，统一中文回复。

| 指定符 | 示例 | 说明 |
|--------|------|------|
| 单任务 | `T-3` | |
| 范围 / 枚举 | `T-1~T-5` / `T-1,T-3` | |
| 目标 / 需求条目 | `F-1` / `REQ-1` | 按卡的 `refs` 反查，见 [task-orchestration.md §1](references/task-orchestration.md#1-批量指定符解析) |
| 轻量入口 | 直接描述任务 + 验收标准 | 还没有卡也可进入：按 [inline-entry.md](references/inline-entry.md) 一次建好条目和卡，再走单任务 |

⛔ 没有 `M-N` 指定符：里程碑不是执行单元，要跑某段就按它的 F 或 T 范围指定。

**跑到一半停下来是正常的。** 目标分了里程碑时，一段做完会停下来请用户实际用一遍；用户说「能用」继续下一段，说「有问题」先修。不划里程碑的项目没有这个停点。分段规则见 [task-orchestration.md](references/task-orchestration.md)。

协议参数（无人值守、自动提交、审查档位、跳过追溯等）由编排层从用户的自然语言归一化后下传（[`task/intent-normalization`](../shared/constraints.md)）；无人值守与自动提交须用户明说，超出授权的不可逆动作在发生时就地确认（[`task/consent-at-action`](../shared/constraints.md)）。无人值守细则见 [auto-mode.md](references/auto-mode.md)。

**前置**：任务卡已建好（`.keel/bin/keel list task`），或走轻量入口；当前在需求分支上，不在就先[开始需求](../shared/constraints.md#需求随分支走)。`待开发` 的卡还要[已放行](../pipeline/SKILL.md#现场检查)，只引用 BUG 的、有 `derived_from` 的、轻量入口建的不用。选中的卡里有没放行的，先交 verify（开发就绪）。用户点名的恰好是一张卡时，改为告诉用户缺什么、问一次，用户说做就做，只对这一张有效；无人值守停下。

**探索模式**：用于原型、技术调研。先和用户确认一条能判定调研结果的最小 AC，再建卡并用 `task set <id> --exploration-mode true` 登记；用户给不出验收依据，就按[轻量入口的进入条件](references/inline-entry.md#进入条件)改用不建台账的 `/dev-flow`。可不做 Commit T，但绿验 `skipped/todo=0` 与至少 1 条目标行为证据不能少。

**失效任务卡**：带 `superseded_by` 的卡由 keel 拦下（`task list --plan` 与转「进行中」时），被拒时按错误信息里的 (a)/(b) 处理，⛔ 不绕过。

## 审查组

- 每张卡属于且只属于一个审查组，由工具按 `refs` 推出，不用写也不能改：引用了 AC 的卡，组名是 AC 所属的 F；只引用 BUG 的卡自成一组，组名是本卡编号。
- 审查以组为单位集中做一次（[§组审查](#组审查)，触发见 [verification-flow.md § 触发](references/verification-flow.md#触发)），每张卡自己不审查。各组参审成员、状态计数、未提交卡号与是否齐备看 `.keel/bin/keel task groups`。

## 做一张卡

主会话与被派执行者都按 [单卡流程](../shared/card-flow.md)做（被派执行者另见 [executor-mode.md](references/executor-mode.md)）。本 skill 的插槽取值：

| 插槽 | 取值 |
|---|---|
| 验收依据 | 卡 `refs` 里的 AC（`get AC-N`）与它的用例（`list case --acs AC-N`）；轻量入口没有用例和 02，看卡描述里的简短契约；只引用 BUG 的卡看[缺陷卡的验收依据](../bugfix/SKILL.md#缺陷记录) |
| 提交登记 | `task commit <id> <repo>@<sha>`（`<repo>` 是代码根 name，inline 的写法见 [workspace-topology](../workspace-topology/SKILL.md#inspect)），Commit T 加 `--kind test`，随后填用例的实现位置（见 [§任务台账](#任务台账流程状态的唯一载体)） |
| 注错记录与免测理由 | 注错写进 `docs/devdocs/audit/<id>/` 并 `--record`；免测理由 `--test-exempt-reason "<一句话>"` |
| 冻结检查 | 完成门（[constraints.md § 完成门](../shared/constraints.md#完成门工具检查)） |

本 skill 另有：

- **读卡**：状态、依赖、档位读生成区或 `task get <id>`。执行顺序与依赖按 [§一次调用](#一次调用) 第 1 步的 `--plan` 队列。执行期按实际改动复核风险信号，命中高于当前档的信号就升档，只升不降（[task-orchestration.md](references/task-orchestration.md)）。
- **写测试**：`move` 卡按纯搬移处理；有 `05-refactor-plan.md` 或 `05-refactor-rewrite.md` 时，其中的重构卡按 [refactor Step 3](../refactor/SKILL.md#step-3-缺哪项补哪项再重构) 写；骨架判据见 [skeleton-examples.md](references/skeleton-examples.md)；UI 按 [ui-quality-checklist.md](references/ui-quality-checklist.md)；编号约束见 [card-flow § 零 keel 编号](../shared/card-flow.md#零-keel-编号)。
- **复用已有测试**：现有测试已经覆盖本卡验收依据时，不产生新 Commit T；用到的每个测试文件，都把最后一次改动它的提交登记为 `--kind test`（可能不止一个），用例的 `impl` 照填。该测试集有可定位的既往注错记录时才不重复注错，否则照做第 5 步。
- **受影响测试**按 verify [运行测试](../verify/references/run-and-accept.md#运行测试)跑。
- **Commit 1**：`mode` 不是 `inline` 时按 [§提交](#提交)拆仓。
- **无可测行为的卡**：判定条件是 `refs` 全是[带档 AC](../shared/constraints.md#义务按档计算)，或 `test_notes` 以「无可测行为：」开头；验证方法取 `test_notes`，没写就取 AC 的 `verify`。
- **断点续做**：git 之外以台账登记为准；已完成以完成门为准，不另行复核。

## 一次调用

1. 解析指定符（F / REQ 先换算成 T 编号），然后**每次执行**（单卡或批量、首次或续做）分流前都先跑 `.keel/bin/keel task list --plan <选中的卡>`，报错即停；队列与里程碑分段见 [task-orchestration.md](references/task-orchestration.md)。批量时批初跑一次测试基线。
2. 逐卡做 [§做一张卡](#做一张卡)，是否派子代理按 [card-flow § 子代理用途](../shared/card-flow.md#子代理用途)。驱动会话收交卡、登记（[§任务台账](#任务台账流程状态的唯一载体)）、过完成门。
3. 某审查组在 `task groups` 里 `ready=true`（[verification-flow.md § 触发](references/verification-flow.md#触发)）→ 立即做该组审查。
4. 段末人工验证停点（在该段各组审完之后）。
5. **收尾，每次调用都做**：后置测试按 verify [运行测试](../verify/references/run-and-accept.md#运行测试) 的开发后置测试一条，开发自跑，不派 QA；`/sync`，批量另做 `/sync` 沉淀经验，分支上没有目标（`list goal` 为空，只修缺陷）时两样都不做；`/code-self-describe` 更新模块说明，`task` 写明「只更新这些模块的说明」，模块取本次新做的提交改到的，复用的旧测试提交不算（`code_metadata_write_policy` 为 `explicit_opt_in` 时跳过并在摘要里记 `skipped: code_metadata_write_policy=explicit_opt_in`）；Commit 2（文档、台账与模块说明；代码在别的仓时，模块说明在那个仓单独提交一次）。向用户报告本次涉及各组的状态：已审结论，或 `task groups` 列出的未提交卡、等待的修复卡。

## 组审查

做法见 [verification-flow.md § 组审查](references/verification-flow.md#组审查)。要点：

- 材料：`task groups` / `task diff` 给出的成员登记提交的合集（`task diff`），落盘位置见上述引用。
- 依据：F 组按该 F 的 AC、02 设计和用例，并在当前代码上跑该 F 的验收测试；只引用 BUG 的卡按缺陷记录。
- 深度按档（[constraints.md § review_profile 四档](../shared/constraints.md#review_profile-四档)）：verify（运行与验收，验实现；UI 卡有设计稿时同一次调用里做 UI 对齐）；组内有 guarded/audit 卡时加一次异种模型外审，选择规则按 [adversarial-review](../adversarial-review/references/external-reviewer-integration.md)。
- 范围外发现 `backlog park`；Blocker 开修复卡按做卡流程修，再复审，见 [verification-flow.md § 收敛](references/verification-flow.md#收敛)。
- 通过 → 按 [verification-flow.md § 结果](references/verification-flow.md#结果) 转状态；未过 → 保持 `review_pending`。

用户经 verify（清审）发起时走同一套。

## 停点与问用户

| 情形 | 动作 |
|---|---|
| `--plan` 队列标出「进行中依赖」 | 问用户（等待 / 跳过本卡 / 终止）；无人值守时 fail-fast |
| 实现连续 3 次跑不绿 | 停下报告失败测试与尝试，交用户 |
| 收尾后置测试失败 | 问用户修复或跳过；无人值守时记入交付报告；⛔ 不回滚已提交的卡 |
| 单卡流程里的停点（怀疑测试有错、工作区有无关改动） | 按 [card-flow](../shared/card-flow.md) |
| 组审查第二轮仍有 Blocker | 停下交用户，⛔ 不自动循环 |
| 外审方全不可用（`EXT_BLOCKED`） | 停下交用户，⛔ 不退回同模型 |
| 里程碑段末 | 停下请用户实际使用 |
| 提交 | 满足[提交条件](../shared/card-flow.md#提交条件)时：用户授权了自动提交或无人值守就直接提交，否则按 [`task/consent-at-action`](../shared/constraints.md) 确认 |

无人值守下各确认点的处理见 [auto-mode.md](references/auto-mode.md)。

## 提交

- 每张卡独立提交；代码（Commit T、Commit 1）与文档（Commit 2，可按批一次）分开，见 [task-orchestration.md § 原子提交规则](references/task-orchestration.md#原子提交规则)。
- 提交信息按 [commit/style](../shared/constraints.md#提交信息)，标题描述可观察结果，body 写 `Why:`（代码表达不了的取舍，机械变更可省）与 `Tests:`（实际执行过的命令）；⛔ 不写占位文本（模板原文、`TODO`、`N/A`、「测试通过」）。
- ⛔ commit 里不写流程状态（批次、降档理由归台账）；编号见 [card-flow § 零 keel 编号](../shared/card-flow.md#零-keel-编号)。`shell` 拓扑外壳仓 Commit 2 的 body 列各子模块 SHA（[protocol.md §6.3](../workspace-topology/references/protocol.md)）。
- `mode` 不是 `inline` 时展开为 N+1 仓提交：Commit 1 每个有变更的代码根一个 commit，Commit 2 是文档仓一次 commit（只含文档）。协议见 [workspace-topology protocol.md § N+1 仓提交协议](../workspace-topology/references/protocol.md)，代码根取自握手 `workspace_context.code_roots`。
- 提交前每个变更的子模块 `git -C <path> symbolic-ref -q HEAD` 失败 → ⛔ 阻塞，处置见 [migration.md § detached HEAD 处置](../workspace-topology/references/migration.md#detached-head-处置)。

## 任务台账（流程状态的唯一载体）

字段语义见 [constraints.md § 任务台账协议](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)。写权按 `ledger/state-writers`：由驱动本 skill 的会话写，派出做卡的子代理不写，把 sha、用例位置、测试结果、注错记录随交卡消息交回，字段见 [executor-mode.md § 交卡消息字段](references/executor-mode.md#交卡消息字段)。命令均为 `.keel/bin/keel …`，工具未就绪或被拦见 [§ keel 工具](../shared/constraints.md#keel-工具)。

```bash
.keel/bin/keel task set <id> --status 进行中                                    # 开工
.keel/bin/keel task commit <id> <repo>@<Commit T sha> --kind test --note "<一句话>"
.keel/bin/keel set TC-N <<<'{"impl": "tests/test_renew.py::test_normal_reader"}'   # 本卡写了或复用了测试的每条用例
.keel/bin/keel task commit <id> <repo>@<Commit 1 sha> --note "<一句话>"          # 每个代码仓一条
.keel/bin/keel task set <id> --record docs/devdocs/audit/<id>/ --status review_pending
# move 卡：最后一条改为 --status 已完成
# 无可测行为的卡：最后一条加 --test-exempt-reason "<原因>"，不登记 Commit T 与 --record
```

| 时机 | 命令 |
|---|---|
| 组审查通过 | `task set <id> --status 已完成`，对象与外审字段见 [verification-flow.md § 结果](references/verification-flow.md#结果)（move 卡在自己提交后按上文单独转） |
| 暂缓后置追溯校验 / 带理由降档 | `--skip-trace-reason "<原因>"`（批量报告单列）/ `--profile <档> --profile-downgrade-reason "<理由>"` |
| 执行中派生的新任务 | `task add`，写法见 [system-design 拆任务 § 写入](../system-design/references/task-breakdown.md#写入)，`derived_from` 填来源卡 |
| 卡引用了 BUG | 缺陷记录由驱动会话填、了结，时机见 [bugfix § 缺陷记录](../bugfix/SKILL.md#缺陷记录) |
| 范围外的发现 | `backlog park --slug <短名> --note "<一句话>" --by dev-workflow` |

完成门（`task set --status 已完成|review_pending` 时检查测试提交、顺序、冻结、注错记录、合入、纯移动）见 [constraints.md § 完成门](../shared/constraints.md#完成门工具检查)，被拦时按报错给的出路处理。登记的 sha 解析不到（rebase / squash 后失效）时同节有出路；⛔ 不因定位不到提交就判审查通过。

## 子 Agent 摘要格式

作为子 Agent 运行时，envelope 遵循共享约束 §2 `yaml-summary-v1`；私有字段放 `summary.details`：

| details 字段 | 含义 |
|---|---|
| `tasks` | 每卡：编号、Commit T / Commit 1 sha、用例位置（用例编号 → 测试）、测试结果与退出码、注错记录、状态 |
| `groups` | 每个涉及的审查组：已审（结论、`ext_review_state`）或未齐（`task groups` 列出的未提交卡、等待的修复卡），组齐后审 |
| `commits.docs` | Commit 2 |
| `decision_log` | 升档、重试、Blocker 修复、问用户等关键决策 |
| `current_milestone` / `milestones_pending` | 仅分段执行：当前段、等待人工验证的段。**必须随信封上传**，否则上层会把「等人验证」当成完成继续收尾 |

`next_recommended` 常用 verify（运行与验收）；收尾已做过同步（批量另做沉淀），⛔ 不再推荐 `/sync`。

## 参考资料

- [task-orchestration.md](references/task-orchestration.md)：指定符、开工队列、里程碑分段、检查点、批量报告
- [verification-flow.md](references/verification-flow.md)：组审查、move 判定
- [auto-mode.md](references/auto-mode.md)：无人值守
- [inline-entry.md](references/inline-entry.md)：轻量入口
- [executor-mode.md](references/executor-mode.md)：被派执行者
- [skeleton-examples.md](references/skeleton-examples.md)、[ui-quality-checklist.md](references/ui-quality-checklist.md)
- [realign.md](references/realign.md)：spec_version 回扫与升级迁移
