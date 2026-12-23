---
name: pipeline
description: 选择并编排 keel 的初始化、为已有项目追加或迭代功能、修复、验证、收尾、洞察、设计资产更新、暂缓任务与回扫流程。仅用于 keel 工作；已指定具体 skill 时直接使用它。
metadata:
  patterns: [pipeline, inversion]
  interaction: multi-turn
  handoff: yaml-summary-v1
allowed-tools: Read, Write, Glob, Grep, Edit, Bash, AskUserQuestion, Task
user-invocable: true
---

# keel 工作流编排器

根据用户要交付的结果选择场景，按[角色与验收](../shared/constraints.md#角色与验收)委托并衔接各阶段。场景名只用于内部路由。接受中英文提问，统一中文回复。已指定具体 skill 时直接用它。

## 选择场景

按[握手与选路规则](../shared/constraints.md#最小握手协议)确定场景后，[现场检查](#现场检查)只核实前置，缺项说明并停下，不擅自换路。

| 场景 | 原话或握手 task | 前置与委托顺序 | 摘要必含 |
|---|---|---|---|
| init | 新项目从需求做到开发交付 | [确认发布状态](#新项目) → requirements → agent-memory → system-design（设计）→ verify（用例设计）→ system-design（拆任务）→ verify（开发就绪）→ dev-workflow → verify（运行与验收、文档对齐） | `output_files`、`new_ids.features`、`new_ids.acceptance`、各阶段 `status` |
| feature | 在已有项目追加功能，或按新规范只对齐 F-XX | 有 01 需求或 00-baseline.md 基线 → [功能流程](references/feature-flow.md)（含开发就绪和开发；只对齐 F-XX 走其[选择流程](references/feature-flow.md#选择流程)的对齐分支）→ verify（运行与验收、文档对齐） | `entry`、档位、影响面、`output_files`、`new_ids` |
| bugfix | 修复缺陷 | 先交 bugfix 记录、评估复杂度、诊断根因和修复 → verify（运行与验收，验实现） | 缺陷范围、复杂度判定、修复文件、验证结果 |
| verify | 设计用例、检查质量或补跑审查 | 按[请求选择 verify 阶段](../verify/SKILL.md#选择阶段)，有问题再路由到对应 skill 修复 | 检查维度、问题摘要、建议修复 skill |
| close | 周期收尾、上线后终结需求 | sync（追溯与审计、沉淀经验）→ agent-memory 更新 AGENTS.md | 同步结果、沉淀文件、AGENTS.md 差异 |
| insights | 吸收外部参考 | requirements（吸收外部资料）收集、用户确认并分流 → [按架构影响衔接](#外部洞察) | 洞察确认结果、架构影响判定、变更链路 |
| design | 主动提供或更新设计稿、组件库 | 按[主动推送协议](../requirements/references/design-context.md#主动推送协议)收集并检查到达阶段 | `design_context`、目标阶段、委托目标、UI 验证提示 |
| backlog | 维护暂缓任务池 | 委托 backlog，传入 `source_id` 与动作（park / note / reactivate / close / supersede / list） | 条目状态迁移结果、当前清单 |
| realign | 规范升级后整仓补差距，或回扫文档健康（只对齐 F-XX 走功能流程、BUG 走 bugfix） | [回扫](#回扫)已有产物，保留完成证据 | 差距数量、各阶段结果、确认项 |

### 现场检查

核对 `docs/devdocs/` 实际文件、代码提交和台账，报告应晚于源文件，过期则建议重验。以下只用于提出下一步建议，不覆盖明确请求。

- 没有 keel 文档时，检查 src、lib、app 等代码目录。已有项目要接入 keel，转 retrofit 并退出 pipeline。全新项目或仅有脚手架，有需求输入时区分仅整理需求（requirements）和启动全流程（init）。
- 有文档时按下表顺序取首个适用建议。编号含义见 [devdocs 编号](../shared/devdocs-layout.md#编号与项目状态)。

| 现场 | 建议 |
|---|---|
| 有 00-baseline.md 且无 01～04 | 新需求走功能流程，补背景交 requirements（背景信息） |
| verify-report 实现验收或全量验证通过 | sync（同步或沉淀经验） |
| 有代码提交且任务进行中 | 继续 dev-workflow |
| 01～04 齐备 | readiness-report（开发就绪报告）通过才进 dev-workflow，否则交 verify（开发就绪） |
| 有 01～03 | 核对[拆任务前置](#开发前后交接)，齐备交 system-design（拆任务），缺测试编号先建议 verify（用例设计） |
| 有 01、02 | verify（用例设计） |
| 仅有 01 | system-design（设计） |
| 05-insights.md 有待确认条目 | 交 requirements（吸收外部资料）确认后按[外部洞察](#外部洞察)继续 |

仍有分歧时最多问三个有明确选项的问题，只问现场不能确定的事，如已有代码还是脚手架、要整理需求还是交付功能、改动是否涉及 UI。按变更规模说明档位。AGENTS.md 缺「工作流路由」可建议 agent-memory 更新，有 01 或 01、02 可建议 board 生成评审页面，均不阻塞。

### 路由播报

选定后、首次委托前先完整播报三行：

```text
路由：<场景或目标 skill>，依据：<命中的原话或 task 及现场依据>
链路：<按顺序列 skill 和阶段>
排除：<最接近的另一入口及排除理由>
```

现场检查后、返回路由建议前，按[一次性升级提示](references/realign.md#一次性升级提示阶段-3)检查产物版本。该提示不阻塞路由。若需委托只读检查，也先播报。

## 委托与衔接

流程标为委托的步骤用 Task 委托对应 skill，不代做。按[最小握手协议](../shared/constraints.md#最小握手协议)归一化档位与授权，开头调一次 workspace-topology inspect，下传 `workspace_context`。委托角色时把阶段或模式和范围写入 `task`，包括增补用例时明确写「用例设计」。整理需求时在 `task` 写「初始或增量」，由 requirements 按[选择模式](../requirements/SKILL.md#选择模式)自行分流。

只传 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 摘要、路径和新增编号。子代理自行读前置文档，pipeline 不读完整产出、检查点或大量源码。需求、设计、用例设计和拆任务只写授权的 `docs/devdocs/` Markdown 文档及规定的台账定义，retrofit 按其[阶段边界约束](../retrofit/SKILL.md#阶段边界约束最高优先级)，⛔ 实现代码交 dev-workflow 或 bugfix。状态改动按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)。子代理在摘要中交回待落账状态时，本会话用 keel 命令落账后再继续，无权时交回派你的会话。

每步核对产出文件是否存在，向用户展示不足 10 行的摘要。除[可选记忆更新](#新项目)外：

- `failed` 且有 `blockers` 时展示阻塞项，问用户修复、跳过或终止，不自行读文档排障，不跳过必需检查。
- `partial` 时展示 `blockers`、`summary.details` 待确认项和 `next_recommended`，停在当前步，由用户决定何时续做。包括开发段末 `details.milestones_pending` 非空、待用户实际验证的情况，⛔ 不继续验收和同步。
- 中断时记录剩余阶段及原因，成功才沿已授权链路继续。

### 单独委托

只整理需求或补项目背景时直接交 requirements，后者写「背景信息」。只做检查时按 [verify 阶段表](../verify/SKILL.md#选择阶段)写明阶段，如补跑延后审查写「清审」。同时验代码和文档时只委托一次 verify，`task` 依序写「运行与验收」（有设计稿的 UI 任务包含界面对比）和「文档对齐」。

### 新项目

init 的 dev-workflow 按批量执行。首步只问一次「这个项目发布过吗」，不追问具体进度约定。未发布用 Sprint、阶段代号或待办池，不套语义化版本号，不混用[需求分段编号 M-XXX](../shared/constraints.md#编号标识与扫描跨-skill)。已发布按语义化版本管理。通过 `inputs.release_status`（`unreleased` / `released`）交 agent-memory 写进 AGENTS.md「约定」。既有项目由 retrofit 在 00-baseline.md §2.1 处理。

requirements 首次产出 `docs/devdocs/` 后立即做两件事：

- 委托 agent-memory 更新工作流路由，仅允许写 AGENTS.md、CLAUDE.md 导入行。此步可选，成功正常记录，`partial`、`failed` 或 `interrupted` 保留原状态和阻塞项，提示后继续。
- 委托 [workspace-topology](../workspace-topology/SKILL.md) reconcile，由它自行写 AGENTS.md 的 `workspace:` 块，无声明时问一次模式和代码根，已有声明不重复问。

### 开发前后交接

新增功能进入开发前必须有 03 用例、04 任务和 verify（开发就绪）通过证据。轻量模式由功能流程直接追加最小条目也算，仍须委托 verify。缺陷由 bugfix 自行判定复杂度并决定是否调 system-design（拆任务）→ dev-workflow，pipeline 不绕过它。

| 来源 → 去向 | 必传证据与停止条件 |
|---|---|
| verify（用例设计）→ system-design（拆任务） | 单元、集成、端到端测试编号、覆盖的验收标准（AC）、建议测试文件。须有 01、02，且 03 已有任务要引用的测试编号，否则停下指出缺项 |
| system-design（拆任务）→ verify（开发就绪） | 任务清单、依赖、任务与 AC 及测试的映射。按[开发就绪检查](../verify/references/consistency.md#开发就绪)展示阻塞问题，修复后重试 |
| verify（开发就绪）→ dev-workflow | 通过状态、阻塞级问题（P1）清零证据、可执行范围和 [03 用例与追溯矩阵](../verify/references/case-design.md#输出文件)路径，缺放行证据不得开工 |
| dev-workflow → verify（运行与验收、文档对齐） | 完成任务、修改文件、测试结果、追溯变更。dev-workflow 每次调用已收尾（后置测试、同步；批量另做沉淀），后置 verify 只做验收与文档对齐 |

功能档位按[功能流程判定表](references/feature-flow.md#自动模式检测三档)判定（含依据不足时的处理）。深度档的独立审查按[深度模式](references/full-mode-steps.md)执行。完成后展示影响面摘要。

### 外部洞察

由 [requirements（吸收外部资料）](../requirements/references/external-insights.md#下一步) 逐条判断架构影响，给出依据并请用户确认路径。有架构变更先交 system-design（设计），否则直接从用例设计开始。两路均走 verify（用例设计）→ system-design（拆任务）→ verify（开发就绪）→ dev-workflow → verify（运行与验收、文档对齐）。

### 设计资产

pipeline 只收集和委托，不写设计文档，不中断开发。按[到达阶段](../requirements/references/design-context.md#阶段检测与路由)处理，委托 requirements 时写「设计资产更新」，委托 system-design 时写「拆任务，回填设计稿」，提示核对 UI 时指明 verify（运行与验收）。

### 回扫

默认按[规范回扫](references/realign.md)比对 `spec_version`（产物模板版本），必要时先做[台账迁移](references/realign.md#台账迁移)，再依次处理主链路和旁路。可限定路径或只预览差距，预览不改业务产物。无法提问时必须显式指定回扫或拒绝升级，不隐式执行。

用户要求检查文档健康时按[健康回扫](references/realign-scope-health.md)执行，默认只出报告，可限定路径、规则或变更范围。

## 子 Agent 摘要格式

当本 Skill 作为子 Agent 运行时，返回 yaml-summary-v1；完整 envelope 见 [../shared/constraints.md](../shared/constraints.md) § 2。pipeline 私有字段只放在 `summary.details`：

```yaml
summary:
  headline: "init 已完成需求、记忆更新和设计"
  details:
    entry: init | feature | bugfix | verify | close | insights | design | backlog | realign
    feature_mode: 轻量 | 完整 | 深度
    stages_completed:
      - { skill: requirements, status: success }
      - { skill: agent-memory, status: success }
      - { skill: system-design（设计）, status: success }
    stages_remaining:
      - verify（用例设计）
      - system-design（拆任务）
      - verify（开发就绪）
      - dev-workflow
      - verify（运行与验收、文档对齐）
    interrupt_reason: "用户选择退出"  # 仅中断时
```

| 字段 | 含义 |
|------|------|
| `entry` | 本次入口，必须对应内部场景之一 |
| `feature_mode` | 仅 feature 场景，取 [功能模式判定](references/feature-flow.md#自动模式检测三档)；bugfix 场景改交复杂度（简单 / 复杂） |
| `stages_completed` | 只记被委托的 skill 及其 status；含 dev-workflow 条目（不论 status）即表示已触发开发；pipeline 自己执行的轻量步骤与功能日志不记。例：Step 5 后用户不开发 → `[{skill: verify（开发就绪）, status: success}]`；Step 6 返回 partial → 末项 `{skill: dev-workflow, status: partial}` |
| `stages_remaining` | 用户中断或 partial 时的剩余阶段 |
| `interrupt_reason` | 仅中断时记录用户选择或环境限制 |

`output_files`、`new_ids`、`next_recommended` 仍使用共享 envelope 字段；pipeline 只填文件路径、新增编号和下一建议 skill，不扩展字段语义。

## 下一步

成功后可继续新增功能、修复缺陷，或请 agent-memory 读取上下文交接给新会话。
