---
name: bugfix
description: 修复 keel 项目的缺陷并维护回归证据。非 keel 项目修复用 dev-flow。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, Task
metadata:
  patterns: [inversion, pipeline]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# Bug 修复

测试先行的 Bug 修复流程，确保每个修复都有回归测试保护和完整记录。

## 选择流程

按[握手与选路规则](../shared/constraints.md#最小握手协议)先报选择与依据，现场只查前置，缺项说明并停下。

| 原话或 task | 执行 |
|---|---|
| 修复报错、崩溃、Issue 或测试失败 | 从 Step 1 收集信息并评估复杂度 |
| 规范升级后只对齐已修复的 BUG-XX | 按[回扫契约](../pipeline/references/realign.md)从 `05-bugfix-log.md` 的缺陷记录追溯关联目标 F 和任务 T，核对测试与修复提交，委托 dev-workflow，握手 task 写「回扫开发 T-XX」补差距，不重新修复 |

新功能交 pipeline（功能流程），本次不处理的改进入暂缓池（`backlog park <BUG 编号>`）。支持中英文提问，统一中文回复。开头沿用上层 `workspace_context`，缺失时调一次 workspace-topology inspect。按[最小握手协议](../shared/constraints.md#最小握手协议)归一化档位与授权并下传。状态改动按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)，无权时交回派你的会话；入暂缓池同此：有写权且位于主工作树时直接 `.keel/bin/keel backlog park <BUG 编号> --note "<一句话>" --by bugfix`，在 worktree 里按 [`keel/worktree`](../shared/constraints.md#keel-工具) 到主工作树执行或交给负责台账的会话，受托时把 BUG 编号与一句话写进 `summary.details` 交回，由有权会话执行。

## 工作流程

先评估复杂度，再定位并确认根因。简单缺陷直接执行 Step 3–5，复杂缺陷按[复杂修复](#复杂修复)委托。两路都要先用失败测试证明缺陷存在，再修复、验证、记录并确认是否提交。

## 根因诊断门（原因不明时必过）

单文件缺陷也须先查明原因，诊断本身无需拆任务。

1. **复现基线**:固定稳定复现条件(输入、环境、步骤);无法稳定复现 → 先解决复现,不进入假设。
2. **假设清单**:列出候选根因,每条写明"若成立,应观察到什么"。环境若提供跨会话历史检索(如 `/mem-search`),可查同症状此前是否修过(查询带上函数名、模块名等代码标识符,纯症状词常查不到);⛔ 历史命中不替代步骤 3-4 的证实。
3. **验证**:逐条证实或证伪假设,**只为证伪或证实,不顺手改逻辑**。
4. **证伪确认**:假设被证实 → 根因成立,进入失败测试(测试断言应指向该根因);被证伪 → 划掉,取下一条;一轮清单耗尽为一轮。

⛔ 根因未经证实不得修复。连续两轮假设全部证伪时必须停下，请用户选择交 system-design（拆任务）拆分诊断任务（同[复杂修复](#复杂修复)的拆分前置），或提供新线索后重新诊断。诊断任务只查原因。证实后若发现跨模块，回到复杂度评估。

## 输出文件

**Bug 修复日志**：`docs/devdocs/05-bugfix-log.md`

## Bug 编号规则

| 类型 | 前缀 | 格式 | 说明 |
|------|------|------|------|
| Bug 记录 | BUG | BUG-XXX | Bug 修复记录编号 |

编号延续现有文档中的最大编号。续编跑 `health-lint --next-id BUG`，见 [`id/scan-word-boundary`](../shared/constraints.md#idscan-word-boundary)。

## Step 1: 理解 Bug

收集 Bug 信息：

| 信息 | 来源 | 必要性 |
|------|------|--------|
| Bug 描述 | 用户输入 | **必须** |
| 复现步骤 | 用户输入 | 建议 |
| 预期行为 | 用户输入 | 建议 |
| 实际行为 | 用户输入 | **必须** |
| 发现来源 | 测试编号/手动测试/用户反馈 | **必须** |
| 关联目标 | 目标 F-XXX / 验收标准 AC-XXX，或 `baseline` | **必须** |
| Issue 编号 | 用户输入 | 可选 |

如信息不足，使用 AskUserQuestion 询问。

**基线项目的 Bug**：[基线项目](../shared/devdocs-layout.md#编号与项目状态)修的是基线前的存量代码，
它没有 F 编号，也**不该临时编一个**——临时编号是「推导出没人决定过的结论」的老毛病。
此时「关联目标」填 `baseline`，回归测试仍必须写；追溯写进文档侧的 Bug 记录，代码内不写编号（[card-flow § 零 keel 编号](../shared/card-flow.md#零-keel-编号)）。

### 复杂度评估

核对受影响的模块、文件及调用方，说明是否波及其他功能、是否需要多步修复。不涉及多个模块、也不需拆分步骤时走简单流程。涉及多个模块或需拆分步骤时，说明命中项与依据，请用户确认[复杂修复](#复杂修复)（推荐）。⛔ 仅当用户明确选择「继续简单流程」才可跳过拆分。

## Step 2: 定位代码

向用户确认定位结果。原因不明先过[根因诊断门](#根因诊断门原因不明时必过)。

## Step 3: 编写失败测试

按 [card-flow § bugfix 简单流程](../shared/card-flow.md#bugfix-简单流程) 做，本节只写缺陷特有的部分，测试名与提交信息不带编号见 [§ 零 keel 编号](../shared/card-flow.md#零-keel-编号)。

## Step 4: 修复代码

### 修复原则

- [ ] **最小改动**：只修改必要的代码
- [ ] **不引入新功能**：修复 Bug，不顺便重构
- [ ] **遵循现有风格**：与周围代码保持一致

## Step 5: 运行测试

测试命令按 verify [运行测试](../verify/references/run-and-accept.md#运行测试) 确定。

## Step 6: 记录 Bug

追加到 `docs/devdocs/05-bugfix-log.md`，按[记录模板](templates/bugfix-log-entry.md)。

**严重程度分档**：P0 核心功能不可用、数据损坏或安全问题，且没有替代办法；P1 主要功能受损但有替代办法，或影响多数用户；P2 次要功能或体验问题，影响有限。

## Step 7: 提交

询问用户是否提交，测试未通过不得提交。

> `workspace_context.mode` 不是 `inline` 时（即代码不在本仓）提交走 N+1 仓协议（含分离头指针检查与跨仓恢复），见 [workspace-topology/references/protocol.md § N+1 仓提交协议](../workspace-topology/references/protocol.md#6-n1-仓提交协议)。代码根路径取自 握手 `workspace_context`（[shared/constraints.md](../shared/constraints.md#最小握手协议) §3 `task/workspace-context`）。修复代码提交进对应子模块（commit message 沿用该仓风格），bugfix 日志提交进外壳仓。`mode` 为 `linked` 时代码根不归本仓所有，各仓各自提交、⛔ 不 bump 指针，见 [protocol.md §6.5](../workspace-topology/references/protocol.md#65-linked-下无-n1无指针)。

格式按 [commit/style](../shared/constraints.md#提交信息)。提交信息不带 keel 编号见 [card-flow § 零 keel 编号](../shared/card-flow.md#零-keel-编号)。提交登记按 [card-flow § bugfix 简单流程](../shared/card-flow.md#bugfix-简单流程)，复杂修复同样登记。

## 复杂修复

按[角色与验收](../shared/constraints.md#角色与验收)分工。以下委托必须用 Task 启动子代理，握手 `task` 每次写明一个阶段或模式和范围。简单修复在本会话执行，只在缺 03 回归编号时按下方第 1 步委托 verify（用例设计），不另启动子代理。

1. 核对[拆任务前置](../system-design/SKILL.md#选择阶段)。只有缺 01 需求或 02 设计时才停下请授权，获准后按需委托 requirements（初始或增量）、system-design（设计）。缺 03 回归编号时直接委托 verify，`task` 写明「用例设计」和本缺陷范围，补齐用例与矩阵后复核编号。不得为基线前存量代码虚构目标。
2. 必须委托 system-design（拆任务），凭关联目标、验收标准、定位证据和测试编号取得 04 任务编号、修改点与检查点。未取得可执行任务不得进入开发。
3. 根因证实后委托 dev-workflow 执行这些任务。每个子任务独立修复和测试，最后集成验证，交回测试结果和[完成门证明](../shared/constraints.md#完成门工具检查)。成功后接 Step 6–7 和[追溯同步](#追溯同步约束)，同步也用 Task 委托。

子代理自行读文档，只传 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 摘要，不传全文，不由编排层读完整产出排障。未成功停在当前步，`failed` 时展示 `blockers` 询问用户。dev-workflow 返回 `partial` 时，bugfix 也返回 `partial`，原样上传 `summary.details.milestones_pending` 和 `next_recommended`，等待用户验证。

## 约束

### 记录约束

- [ ] **每个 Bug 必须记录到 05-bugfix-log.md**（在 git worktree 里修时的记录时机见 [constraints.md § 并行工作区](../shared/constraints.md#并行工作区git-worktree) `parallel/bugfix`）

### 追溯同步约束

- [ ] **修复完成后必须执行 `/sync`**
- [ ] 新增的回归测试必须登记到 `03-test-*.md` 追溯矩阵。回归编号由 verify（用例设计）补入 03，已有编号仅补断言时日志沿用原号；暴露需求缺口交 requirements（初始或增量）。

### 测试约束

- [ ] 测试代码禁止弱断言（参考[测试规范](../standards/references/testing.md)）

### 提交约束

- [ ] 提交登记按 [card-flow § bugfix 简单流程](../shared/card-flow.md#bugfix-简单流程)

## 子 Agent 摘要格式

受托时按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回，`skill: bugfix`，`new_ids` 记 BUG 与回归测试编号，下一步通常建议 verify（运行与验收，验实现）。`summary.details` 私有字段：`bug_id`、`complexity`（simple / complex）、`related`（`feature`: F-XXX 或 baseline，`ac`: AC-XXX 或 null）、`test_added`、`commit_hash`（修复提交）、`milestones_pending`（仅复杂 Bug 路径的 dev-workflow 返回 partial 时原样透传，此时本信封 status 也为 partial）。

## 特殊情况

### Bug 无法复现

```
⚠️ 测试通过，Bug 未能复现。

可能原因：
1. 复现条件不完整
2. Bug 已在其他提交中修复
3. 环境差异导致无法复现

建议：
- 确认复现步骤是否完整
- 检查最近的相关提交
- 与报告者确认环境信息
```

### Bug 暴露设计缺陷

如 Bug 暴露了设计问题：

```
1. 先用最小改动修复当前 Bug
2. 记录设计缺陷到"经验教训"
3. 本次不处理的改进入暂缓池；日后重新激活时再用 /refactor 做系统性改进
```
