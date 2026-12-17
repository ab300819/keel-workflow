---
name: feature
description: 为已有 keel 项目追加或迭代功能，更新需求、设计、测试与任务。修复缺陷用 bugfix。
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, Task
metadata:
  patterns: [pipeline, inversion]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 新功能

在已有 keel 项目中追加新功能，确保编号延续、文档一致。

## 语言规则

- 支持中英文提问
- 统一中文回复

## 选择流程

直接调用看用户原话，受托看[握手](../shared/constraints.md#最小握手协议)的 `task`。先报选择与依据。无原话也无 `task`、意图不明或多行命中时，按 [confirm/route-proposal](../shared/constraints.md#流程走向判断-新增) 提议，由用户裁定。现场只查前置，缺项说明并停下。遵守[确认规则](../shared/constraints.md#必须确认)，无岔路不额外问。

| 原话或 task | 执行 |
|---|---|
| 给已有功能追加需求、迭代或新增功能 | 检查下列前置，再评估影响面 |
| 按新规范只对齐 F-XX | 核对 01 中的目标和关联产物，按[回扫契约](../pipeline/references/realign.md)限定 F-XX，依次委托 system-design（设计，回扫设计）、verify（用例设计，回扫用例）、system-design（拆任务，回扫任务），开发侧沿用内部接口 `/dev-workflow F-XX --realign`。不新增功能 |

开头沿用上层 `workspace_context`，缺失时调一次 workspace-topology inspect。按[最小握手协议](../shared/constraints.md#最小握手协议)归一化授权和交互详略（`ceremony`）并下传。按[角色与验收](../shared/constraints.md#角色与验收)分工，每次用 Task 委托，握手 `task` 写明一个阶段或模式及范围。状态改动按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)，无权时交回派你的会话。

## 前置条件

- 已存在 keel 文档目录：`docs/devdocs/`
- 存在 `01-requirements.md` **或** `00-baseline.md`

**有 `00-baseline.md` 且无 `01-requirements.md`（基线项目）时**：委托 requirements 创建 `01-requirements.md`，`F-001` 从这个新需求起。
存量代码不编号——基线项目的历史实现不进编号体系，只有基线之后的真实变更才有 F/REQ/AC。

如两者都不存在，建议：

- 新项目 → requirements（初始或增量）
- 已有代码无文档 → `/retrofit`（建立项目基线）

新项目从头编排可交 pipeline，修缺陷交 bugfix。

## 自动模式检测（三档）

功能模式决定要更新的文档和验证强度。对应 pipeline 的 `harness_depth` 值为轻量（Lite）、完整（Standard）、深度（Deep）。它与交互详略 `ceremony` 独立，不得互推。

按 [confirm/route-proposal](../shared/constraints.md#流程走向判断-新增) 提议模式，按下列顺序评估影响面，命中多档建议较重的一档。逐条判定所有信号：

- **是**：给文件路径、02 中的模块 / 接口 / 表名，或需求原文
- **否**：写明核对了什么（如 02 的模块清单、相关代码目录）
- ⛔ 只凭需求描述下的判定不算依据；依据不足的信号在判定表中标「依据不足」并写明缺什么，此时不给模式建议，列出三档交用户选

呈现整张判定表和适用的建议，并记入 `00-feature-log.md` 本次条目（轻量模式以此表记录设计结论）。

```text
深度信号（任一命中 → 深度模式）：
[ ] 跨模块依赖变更（影响 ≥2 个现有模块的边界）
[ ] 安全相关变更（认证、授权、加密、敏感数据）
[ ] 核心数据模型/表结构变更
[ ] 架构模式变更（如新增中间件层、消息队列）

完整信号（任一命中 → 完整模式）：
[ ] 新增 API 接口
[ ] 数据模型变更（非核心表）
[ ] 组件间依赖变化
[ ] 第三方服务集成
[ ] 新增独立模块

以上均无 → 轻量模式
```

高影响变更须提示用户确认模式。基线项目首个需求强制走完整模式，不能把新需求挂到不存在的目标。深度信号命中时仍保留深度验证。

## 追加要求

产物在 `docs/devdocs/` 下，按模式更新 `01-requirements.md`、`02-system-design*.md`、`03-test-*.md`、`04-dev-tasks*.md` 和 `00-feature-log.md`。

- 仅追加，标注功能版本和日期，不删除或覆盖既有内容。先扫描文档续编，禁止重复。任务编号只由 `.keel/bin/keel task add` 分配。
- 修改现有接口须说明向后兼容性，列出回归风险。新增目标（F）须有需求条目（REQ）和验收标准（AC），按[义务按档计算](../shared/constraints.md#义务按档计算)覆盖每条新增行为型 AC，更新追溯矩阵。
- 文档阶段（Step 0–5）只写授权的 `docs/devdocs/` Markdown 和规定的任务定义。⛔ 不写实现代码，开发交 Step 6 的 dev-workflow。

## 轻量模式流程

Step 1–4 在 feature 内直接追加，不委托角色设计用例或拆任务。只涉及 01、按需 03、04 和 `00-feature-log.md`。

1. 按 [01 编号扫描](../requirements/references/incremental-mode.md#编号扫描)取 AC 最大编号，核对已有 F 和 REQ。
2. 收集验收标准。只在现有 F / REQ 下追加 AC，不新建目标。
3. 不改 02 正文。在 03 为每条新增行为型 AC 按 [单元](../verify/templates/unit-test-template.md)、[集成](../verify/templates/integration-test-template.md)或[端到端](../verify/templates/e2e-test-template.md)模板追加至少一条最小用例并补[追溯矩阵](../verify/references/case-design.md#追溯矩阵)。任务引用的测试编号必须已在 03 定义。逐卡先建卡取号，再按[任务模板及任务设计原则](../system-design/templates/task-template.md)追加到 04。任务继承 01 §2 所属目标的[里程碑](../shared/constraints.md#m-标识登记-新增)，不在卡上另写 M，不绕过分段执行。
4. 请用户确认追加内容。涉及行为型 AC 时必须提示「轻量模式未更新 02，设计结论见功能日志判定表，测试只有最小条目，追溯链不完整」。可在开发前请 system-design（设计）和 verify（用例设计）补齐，或切换完整模式。

缺少可挂载的目标、需要新增或引用测试却缺 03、发现架构影响或其他信号实为「是」、任务量超出轻量范围时停下，说明依据（含预计任务数和涉及文件），提示用户转完整模式，涉及深度信号按上表处理。

## 完整与深度模式

按[分步委托](references/full-mode-steps.md)执行 Step 0–4，先扫描，再依次委托需求、设计、用例设计和拆任务。深度模式另有强制独立审查和文档对齐。

## 所有模式进入开发前

接[Step 4.5 至 Step 6](references/full-mode-steps.md#开发就绪)，必须先委托 verify（开发就绪），记录功能日志，再按用户选择和[开发前后交接](../pipeline/SKILL.md#开发前后交接)的放行证据衔接开发。异常和里程碑待验证按[调度原则](references/full-mode-steps.md#调度原则)处理。

## 特殊情况

| 情况 | 处理 |
|------|------|
| 文档结构不完整 | 提示缺失文档，建议 `/retrofit` 补全 |
| 大规模功能（>3 目标） | 建议按模块拆分为多次迭代 |
| 需求变更（非新增） | 在原 F-XXX 下标注变更，更新 REQ/AC/测试，记录原因 |

## 子 Agent 摘要格式

受托时按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回，轻量流程用 lite，完整流程（含深度验证）用 full。

```yaml
skill: feature
status: success | failed | interrupted | partial
summary:
  headline: "完整模式 Step 4 完成，新增 F-004"
  details:
    mode: lite | full
    step_reached: 1~6
    dev_workflow_triggered: true | false
    milestones_pending: []   # 仅 Step 6 的 dev-workflow 返回 partial 时，原样透传；此时本信封 status 也为 partial
blockers: []
output_files:
  - docs/devdocs/01-requirements.md
  - docs/devdocs/00-feature-log.md
new_ids:
  features: [F-004]
  entries: [REQ-009, REQ-010]
  acceptance: [AC-016~AC-020]
  tests: [UT-013~UT-015, IT-004]
  tasks: [T-11~T-13]
next_recommended:
  skill: dev-workflow
  args: "T-11~T-13"
```
