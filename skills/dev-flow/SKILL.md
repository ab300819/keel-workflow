---
name: dev-flow
description: 在非 keel 项目中，按任务、Issue 或已有计划实现功能与修复问题。keel 任务执行用 dev-workflow。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, Task, AskUserQuestion, TodoWrite
---

# Dev Flow

不依赖 keel 的通用开发执行器：**契约先行 + 共用单卡流程 + 集中审查 + 证据交付**。输入一个计划文档、任务描述或 issue 文本即可启动。复杂治理（编号体系、追溯矩阵、文档同步、review_profile 分档）留给 keel 流程。

接受中英文提问，中文回复。

## 触发条件

- 用户给出计划文档（如 superpowers writing-plans 产出的 Markdown checklist）要求逐项实施
- 用户给出任务描述 / issue 文本要求直接开发，且项目无 keel 文档体系
- 用户要求"轻量/通用/独立的开发流程"

**路由判定**：项目存在 `docs/devdocs/` → 用 `/dev-workflow`（任务没有 T 编号时由它的 [inline 入口](../dev-workflow/references/inline-entry.md)建卡，用户明确选择零追溯时才转回本 skill）；否则用本 skill。

## 输入形态

| 输入 | 处理方式 |
|------|----------|
| 计划文档路径 | 读取 Markdown checklist，选择当前项或用户指定项 |
| 任务 prompt | 直接转为执行契约，必要时扫描代码补足上下文 |
| issue 文本 | 提取问题、期望行为、约束、验收信号 |
| 代码上下文提示 | 仅作 scope hint，不替代验收契约 |

只识别 Markdown checklist 和自然语言任务，不解析任何框架专有计划语法。**不引入新编号体系**：契约只用本轮局部 checklist，不生成 DF-XX / AC-XX。

## 五阶段流程

| 阶段 | 目的 | 输出 / 门控 |
|------|------|------------|
| 1. 输入定位 | 读输入，扫代码上下文；建[本地记录](#本地记录) | 目标、范围、风险、候选测试命令 |
| 2. 执行契约 | 每项一份契约，多项时一次批完 | 契约 yaml；**Contract Gate** |
| 3. 逐项做卡 | 按[单卡流程](../shared/card-flow.md)做到 Commit 1 | 每项 Commit T、Commit 1、冻结检查、注错记录 |
| 4. 集中审查 | 整份输入做完后审一次 | 审查结论；**集中审查** |
| 5. 交付 | 汇总证据 | 交付报告 |

## 三道门

### Gate 1: Contract Gate（唯一默认人工批准点）

进入实现前每项都要形成可执行验收契约（模板见下）。计划文档有多项时，开工前为所有项各写一份契约，一次批完。**交互模式**：契约以一次 AskUserQuestion 请用户确认（确认 / 修改范围 / 终止）；**headless 或用户已明确授权免确认**：自动通过，并在交付报告记录依据（headless 运行方式或用户授权原话）。⛔ 交互模式下不因自评「任务明确」免确认。

后续仍可临时询问（疑似测试缺陷、范围冲突、危险操作），但**禁止逐项或逐阶段批准**——人工控制集中在契约这一个高杠杆时刻。

### Gate 2: 单卡流程

每项按 [单卡流程](../shared/card-flow.md) 做（写测试 → Commit T → 实现 → 注错 → 取证 → Commit 1），提交条件见 [card-flow § 提交条件](../shared/card-flow.md#提交条件)。本 skill 的插槽取值：

| 插槽 | 取值 |
|---|---|
| 验收依据 | 该项契约的 `expected_behavior` |
| 提交登记 | 无台账：sha 写进[本地记录](#本地记录) |
| 注错记录与免测理由 | 写进本地记录；免测理由即契约 `evidence_plan` 里声明的不可行原因（`--explore` 的 spike 同样适用） |
| 冻结检查 | Commit 1 后在其所在仓跑 `git diff <Commit T> <Commit 1> -- <本项 Commit T 里的测试文件>`，输出须为空；命令与输出写进本地记录，非空 → ⛔ Blocker；免测项记 N/A |

### Gate 3: 集中审查

整份输入（一份计划文档或一个任务 / issue）的所有项都提交后审一次，⛔ 不逐项审。

- **材料**：每个提交过的仓 `git log -p <该仓起点 sha>..HEAD`，合并写入 `$D/review.diff`（`$D` 见[本地记录](#本地记录)）。
- **契约审查**：派一个**新上下文子 Agent**（Task tool），只校验 `diff ↔ 各项契约 ↔ 证据`：契约行为是否都实现、有无契约外变更、证据是否真实支撑、每项冻结检查输出是否为空。spec 合规优先于代码质量，不扩展为完整代码质量审查。
- **异种模型外审**：任一项契约 `risk_flags` 含 `auth/data-loss/schema/public-api`，或传 `--audit` 时，追加一次异种模型外审：按 adversarial-review 的 [embedded-headless 模式](../adversarial-review/references/external-reviewer-integration.md#embedded-headless-模式dev-workflow-组审查)选外审方并调用（不走交互式 `/adversarial-review` 流程），依据为各项契约，材料为 `$D/review.diff`，结论写进交付报告，不落 keel 审查文件。没有可用的异种外审方 → 停下交用户，⛔ 不退回同模型。
- **收敛**：契约内 critical（含通用不变量：不破坏既有测试、测试冻结、无未解释大 diff、安全底线）→ 修复（新提交，按单卡流程）后复审；第二轮仍有 → 停下交用户，⛔ 不自动循环。
- **契约外发现**（顺手发现的 bug / 坏味道）→ **不阻断、不顺手改**，列入交付报告 `deferred` 清单。

## 本地记录

断点续做的唯一依据（本 skill 没有台账），也是交付报告的草稿。位置 `D=$(git rev-parse --git-path dev-flow)`，不进提交。

- **阶段 1**：`mkdir -p "$D"`，`$D/report.md` 写入来源与各代码仓的起点 sha（开工前 HEAD）。
- **Gate 1**：批准后写入已批契约；用户终止 → 删除 `$D`。
- **每项 Commit 1 后**：追加该项一行（Commit T / Commit 1 sha、冻结检查输出、注错记录或免测理由），有计划文档时再勾选对应项。集中审查未过不撤勾，修复以新提交追加。
- **开工时 `$D` 已存在**：来源与本次输入一致 → 续做：已批契约沿用，未收尾的项按逐项行与 [card-flow § 断点续做](../shared/card-flow.md#断点续做) 接回，全部收尾后集中审查；不一致 → 问用户（续做旧输入 / 丢弃）。
- **交付后**：删除 `$D`。

## Execution Contract

```yaml
execution_contract:
  source: "<plan path | prompt | issue text>"
  goal: "<一句话目标>"
  in_scope: ["<本次会做什么>"]
  out_of_scope: ["<明确不做什么>"]
  expected_behavior: ["<用户或系统可观察结果>"]
  evidence_plan:
    - kind: "test | command | screenshot | manual"
      command_or_path: "<验证方式；非 test 时附自动测试不可行原因>"
  risk_flags: ["<public-api | schema | auth | data-loss | ui | low-risk>"]
  stop_conditions: ["<遇到什么必须暂停确认>"]
```

**模糊任务处理**：

| 情形 | 处理 |
|------|------|
| 可推导单一可验证目标 | 写明"推导契约"，继续执行 |
| 多个合理方向 | ⚠️ 必须确认，用户选目标/范围 |
| 完全无验收标准（"优化一下"） | 不进实现，降级为契约澄清 |
| 显式 `--explore` | 允许 spike / 方案 / 可回滚实验；**不得声称"已完成"** |

## 批量模式（计划文档多项）

- 仅**可独立执行、可验收**的 checklist 项进入批量；叙事型条目先转任务队列（与用户确认）
- 派子 Agent 按 [card-flow § 子代理用途](../shared/card-flow.md#子代理用途)，驱动会话把收回的 sha、测试结果与注错记录写进本地记录
- 每项 Commit 1 并通过冻结检查后勾选计划文档对应项；集中审查未过不撤勾，修复以新提交追加
- **断点续做**：见[本地记录](#本地记录)

## Flags

| flag | 作用 |
|------|------|
| `--audit` | 集中审查时追加异种模型外审（不论 `risk_flags`） |
| `--explore` | 模糊/调研任务：spike 模式，产出方案或可回滚实验 |

## 提交规范

> `workspace_context.mode` 不是 `inline` 时（即代码不在本仓），「一项一 commit」展开为 N+1 仓，协议见 [workspace-topology/references/protocol.md § N+1 仓提交协议](../workspace-topology/references/protocol.md)。代码根路径取自 握手 `workspace_context`（[shared/constraints.md](../shared/constraints.md) §3 `task/workspace-context`；未传入时按 `inline` 缺省）。`mode` 为 `linked` 时代码根不归本仓所有，各仓各自提交、⛔ 不 bump 指针，见 [protocol.md §6.5](../workspace-topology/references/protocol.md#65-linked-下无-n1无指针)。

- 每项都在本地提交 Commit T 与 Commit 1，提交信息按 [commit/style](../shared/constraints.md#提交信息)；不想保留可事后自行压缩
- 绝不推送远程

## 交付报告

```markdown
## dev-flow 交付报告

**任务**: <goal> ｜ **来源**: <source> ｜ **结果**: 完成 / 部分完成 / 阻塞
**契约批准**: 用户确认 / 自动通过（理由）｜ **提交区间**: <各仓 起点 sha>..<HEAD>

### 逐项
| 项 | Commit T | Commit 1 | 冻结检查 | 注错 / 免测理由 |
|---|---|---|---|---|

### 证据
| 契约行为 | 证据 | 位置 |
|---|---|---|

### 集中审查
- 契约审查: ✅/❌（轮次 N）｜ 外审: <外审方 / 模型> ✅/❌ 或 未触发

### Deferred（契约外发现，未处理）
- <发现 + 位置>

### 建议沉淀项（可选，仅确有可复用惯例/踩坑时输出）
- <一行；用户可自行 /agent-memory 或忽略>
```

## 约束清单

- [ ] **三道门不可跳过**：Contract / 单卡流程 / 集中审查
- [ ] **集中审查的契约审查必须是新上下文子 Agent**，不得由实现者自评
- [ ] **契约外发现不顺手改**，进 deferred 清单
- [ ] **不生成编号体系**、不写 traceability、不做文档同步
- [ ] **提交前排除构建/缓存生成物**（`__pycache__`/dist 等确保不进入提交——.gitignore / 本地 exclude / 不 add 均可；生成物入 diff 视为未解释变更）
- [ ] **绝不推送远程**

## 生态边界

| 场景 | 用谁 |
|------|------|
| keel 项目 T-XX 任务执行 / 追溯 / 04-dev-tasks 状态推进 / review-drain | `/dev-workflow` |
| 计划文档 / 普通 issue / CE·superpowers·BMAD 松散计划驱动的开发 | **本 skill** |
| 任务拆分 | superpowers writing-plans 或 system-design（拆任务，keel） |
| 项目转文档驱动 | `/retrofit` 反向生成 keel（本 skill 交付报告可作辅助输入，非追溯矩阵） |

**superpowers 衔接**：writing-plans 产出可直接作输入；executing-plans 可作上层计划执行器，单项开发由本 skill 接管门控。

## Skill 协作

| 阶段 | 协作 Skill | 说明 |
|------|-----------|------|
| 写代码 / 测试 / UI | 见 [单卡流程](../shared/card-flow.md) | `/code-quality`、`/testing-guide`、[UI 质量检查清单](../dev-workflow/references/ui-quality-checklist.md) |
| 外审 | adversarial-review（embedded-headless） | 高风险 `risk_flags` 或 `--audit` |
| 提交 | [commit/style](../shared/constraints.md#提交信息) | 提交信息 |
