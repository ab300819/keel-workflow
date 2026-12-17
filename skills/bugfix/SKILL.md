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

直接调用看用户原话，受托看[握手](../shared/constraints.md#最小握手协议)的 `task`。先报选择与依据。无原话也无 `task`、意图不明或多行命中时，按 [confirm/route-proposal](../shared/constraints.md#流程走向判断-新增) 提议，由用户裁定。现场只查前置，缺项说明并停下。遵守[确认规则](../shared/constraints.md#必须确认)，无岔路不额外问。

| 原话或 task | 执行 |
|---|---|
| 修复报错、崩溃、Issue 或测试失败 | 从 Step 1 收集信息并评估复杂度 |
| 规范升级后只对齐已修复的 BUG-XX | 按[回扫契约](../pipeline/references/realign.md)从 05 缺陷记录追溯关联目标 F 和任务 T，核对测试与修复提交，委托 `/dev-workflow <T-XX> --realign` 补差距，不重新修复 |

新功能交 feature，代码质量改进交 insights。开头沿用上层 `workspace_context`，缺失时调一次 workspace-topology inspect。按[最小握手协议](../shared/constraints.md#最小握手协议)归一化档位与授权并下传。状态改动按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)，无权时交回派你的会话。

## 语言规则

- 支持中英文提问
- 统一中文回复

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

编号延续现有文档中的最大编号。扫描方法按 [`id/scan-word-boundary`](../shared/constraints.md#idscan-word-boundary-新增)（`grep -owhE` 整词 + `sort -n` 数值序）。

## Step 1: 理解 Bug

收集 Bug 信息：

| 信息 | 来源 | 必要性 |
|------|------|--------|
| Bug 描述 | 用户输入 | **必须** |
| 复现步骤 | 用户输入 | 建议 |
| 预期行为 | 用户输入 | 建议 |
| 实际行为 | 用户输入 | **必须** |
| 发现来源 | 测试编号/手动测试/用户反馈 | **必须** |
| 关联功能 | 目标 F-XXX / 验收标准 AC-XXX，或 `baseline` | **必须** |
| Issue 编号 | 用户输入 | 可选 |

如信息不足，使用 AskUserQuestion 询问。

**基线项目的 Bug**：基线项目（有 `00-baseline.md` 且无 `01`~`04`；`05-bugfix-log.md` 等其他产物不影响判定）修的是基线前的存量代码，
它没有 F 编号，也**不该临时编一个**——临时编号是「推导出没人决定过的结论」的老毛病。
此时「关联功能」填 `baseline`，回归测试仍必须写；追溯写进文档侧的 Bug 记录，⛔ 代码内不写编号标注。

### 复杂度评估

核对受影响的模块、文件及调用方，说明是否波及其他功能、是否需要多步修复。单文件或单函数即可独立修复时走简单流程。涉及多个模块或需拆分步骤时，说明命中项与依据，请用户确认[复杂修复](#复杂修复)（推荐）。⛔ 仅当用户明确选择「继续简单流程」才可跳过拆分。

## Step 2: 定位代码

向用户确认定位结果。原因不明先过[根因诊断门](#根因诊断门原因不明时必过)。

## Step 3: 编写失败测试

### 测试命名规范

```
should [预期行为] when [触发条件]
```

### 测试结构

```typescript
describe('<Bug 描述>', () => {   // ⛔ 测试名不带 BUG 编号
  it('should <预期行为> when <条件>', () => {
    // Arrange - 构造触发 Bug 的条件
    // Act - 执行操作
    // Assert - 验证预期行为
  });
});
```

### 验证测试有效性

运行测试，确认测试失败：

- **测试失败** ✅ → Bug 已复现，继续修复
- **测试通过** ⚠️ → Bug 未复现，需重新确认

## Step 4: 修复代码

### 修复原则

- [ ] **最小改动**：只修改必要的代码
- [ ] **不引入新功能**：修复 Bug，不顺便重构
- [ ] **遵循现有风格**：与周围代码保持一致

### 修复约束

参考 `/code-quality` 约束。

## Step 5: 运行测试

```bash
# 运行新增的 Bug 修复测试
npm test -- --testNamePattern="Bug fix"

# 运行全部测试，确保没有引入回归
npm test
```

- **新测试通过 + 全部测试通过** ✅ → 修复完成
- **新测试失败** → 返回步骤 4 继续修复
- **其他测试失败** → 检查是否引入回归

## Step 6: 记录 Bug

### 记录模板

追加到 `docs/devdocs/05-bugfix-log.md`：

```markdown
## BUG-XXX: <Bug 标题>

| 属性 | 内容 |
|------|------|
| **发现来源** | UT-XXX / IT-XXX / E2E-XXX / 手动测试 / 用户反馈 |
| **关联功能** | F-XXX, AC-XXX（或 `baseline`：涉及基线前代码） |
| **Issue** | #123（如有）|
| **严重程度** | P0 / P1 / P2 |
| **修复日期** | YYYY-MM-DD |
| **修复提交** | `<repository>@<full-sha>`（提交后回填，可多条）|
| **状态** | ✅ 已修复 |

### 问题描述

<Bug 现象描述>

### 复现步骤

1. <步骤1>
2. <步骤2>
3. <观察到的错误>

### 根因分析

<为什么会出现这个问题，技术层面的原因>

### 解决方案

<如何修复的，修改了什么>

### 回归测试

- 新增测试：UT-XXX / IT-XXX
- 关联 commit：`<commit-hash>`

### 经验教训（可选）

<避免类似问题的建议，供团队参考>

---
```

### 记录要点

| 字段 | 说明 | 必填 |
|------|------|------|
| 发现来源 | 哪个测试/谁发现的 | **必须** |
| 关联目标 | 涉及哪个目标（F-XXX / AC-XXX）；基线前的存量代码填 `baseline` | **必须** |
| 根因分析 | 技术层面的原因 | **必须** |
| 解决方案 | 如何修复的 | **必须** |
| 回归测试 | 新增的测试编号 | **必须** |

## Step 7: 提交

询问用户是否提交，测试未通过不得提交。

> `workspace_context.mode` 不是 `inline` 时（即代码不在本仓）提交走 N+1 仓协议（含分离头指针检查与跨仓恢复），见 [workspace-topology/references/protocol.md § N+1 仓提交协议](../workspace-topology/references/protocol.md#6-n1-仓提交协议)。代码根路径取自 握手 `workspace_context`（[shared/constraints.md](../shared/constraints.md#最小握手协议) §3 `task/workspace-context`；未传入时按 `inline` 缺省）。修复代码提交进对应子模块（commit message 沿用该仓风格），bugfix 日志提交进外壳仓。`mode` 为 `linked` 时代码根不归本仓所有，各仓各自提交、⛔ 不 bump 指针，见 [protocol.md §6.5](../workspace-topology/references/protocol.md#65-linked-下无-n1无指针)。

### 提交前检查

- [ ] 全部测试通过

### 提交信息格式

遵循 `/commit-convention`：

```
fix(<scope>): <简述问题>

- 根因：<问题原因>
- 修复：<解决方案>
- 测试：<新增了什么测试，一句话>

Fixes #<issue-number>
```

⛔ 提交信息不带 `BUG-XXX` / `UT-XXX` 等 keel 编号（任何拓扑都一样）。追溯方向反过来：在 `05-bugfix-log.md` 的该条记录里登记修复提交 `<repository>@<full-sha>`。

**示例**：

```
fix(auth): handle empty username in login

- 根因：login() 未校验空用户名，直接查询数据库导致异常
- 修复：添加用户名非空校验，返回明确错误信息
- 测试：新增空用户名登录的回归用例

Fixes #123
```

## 复杂修复

按[角色与验收](../shared/constraints.md#角色与验收)分工。以下委托必须用 Task 启动子代理，握手 `task` 每次写明一个阶段或模式和范围。简单修复在本会话执行，不启动子代理。

1. 核对[拆任务前置](../system-design/SKILL.md#选择阶段)。只有缺 01 需求或 02 设计时才停下请授权，获准后按需委托 requirements（初始或增量）、system-design（设计）。缺 03 回归编号时直接委托 verify，`task` 写明「用例设计」和本缺陷范围，补齐用例与矩阵后复核编号。不得为基线前存量代码虚构目标。
2. 必须委托 system-design（拆任务），凭关联目标、验收标准、定位证据和测试编号取得 04 任务编号、修改点与检查点。未取得可执行任务不得进入开发。
3. 根因证实后委托 dev-workflow 按任务范围执行 Step 3–5。每个子任务独立修复和测试，最后集成验证，交回测试结果和[完成门证明](../shared/constraints.md#完成门工具检查)。成功后接 Step 6–7 和[追溯同步](#追溯同步约束)，同步也用 Task 委托。

子代理自行读文档，只传 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 摘要，不传全文，不由编排层读完整产出排障。未成功停在当前步，`failed` 时展示 `blockers` 询问用户。dev-workflow 返回 `partial` 时，bugfix 也返回 `partial`，原样上传 `summary.details.milestones_pending` 和 `next_recommended`，等待用户验证。

## 约束

文件移动或删除遵循 git-safety，使用 git mv/rm。

### 记录约束

- [ ] **每个 Bug 必须记录到 05-bugfix-log.md**（在 git worktree 里修时的记录时机见 [constraints.md § 并行工作区](../shared/constraints.md#并行工作区git-worktree) `parallel/bugfix`）
- [ ] **必须记录发现来源**
- [ ] **必须记录根因分析**
- [ ] **必须记录解决方案**
- [ ] **必须关联回归测试编号**

### 追溯同步约束

- [ ] **修复完成后必须执行 `/sync`**
- [ ] 新增的回归测试必须登记到 `03-test-*.md` 追溯矩阵

### 测试约束

- [ ] 测试代码禁止弱断言（参考 `/testing-guide`）

### 提交约束

- [ ] 提交信息不带 keel 编号；修复提交的 `<repository>@<full-sha>` 已登记进 `05-bugfix-log.md` 的对应记录

## 子 Agent 摘要格式

当本 Skill 作为子 Agent 运行时，返回以下结构化摘要：

```yaml
skill: bugfix
status: success | failed | partial
summary:
  headline: "BUG-003 已修复，新增回归测试 UT-025"
  details:
    bug_id: BUG-XXX
    complexity: simple | complex
    related: { feature: F-XXX | baseline, ac: AC-XXX | null }
    test_added: [UT-025]
    commit_hash: "abc1234"
    milestones_pending: []   # 仅复杂 Bug 路径的 dev-workflow 返回 partial 时原样透传；此时本信封 status 也为 partial
blockers: []
output_files:
  - docs/devdocs/05-bugfix-log.md
new_ids:
  bugs: [BUG-XXX]
  unit_tests: [UT-025]
next_recommended:
  skill: sync
```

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
3. 创建改进建议（可选 /insights）
4. 使用 /refactor 进行系统性改进
```
