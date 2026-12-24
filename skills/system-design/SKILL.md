---
name: system-design
description: 创建或更新 keel 技术设计，或根据设计和测试用例拆分开发任务。执行任务用 dev-workflow；不做视觉设计。
allowed-tools: Read, Write, Glob, Grep, AskUserQuestion, TodoWrite, Bash
metadata:
  patterns: [inversion, generator]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 系统设计与任务拆分

按 [角色与验收](../shared/constraints.md#角色与验收)，从需求推导技术方案写入设计文档 02，从设计和用例拆出任务卡，经 `keel` 写入，04 由工具生成（[编号含义](../shared/devdocs-layout.md#编号与项目状态)）。命令均为 `.keel/bin/keel …`。每次只做一个阶段。接受中英文提问，中文回复和写文档。

## 选择阶段

直接调用看用户原话，受托看[握手](../shared/constraints.md#最小握手协议)的 `task`。核对 `docs/devdocs/` 下 01 需求、02 设计、03 用例、04 任务及分册，结合已有提交和任务台账，执行前说明选择与依据。

| 阶段 | 原话或握手 task | 文档依据与动作 |
|---|---|---|
| 设计 | 设计架构、接口或数据模型 | 有 01、无 02，做初始设计 |
| 设计 | 变更方案、补设计，或有新需求 | 有 01、02，做增量设计。检查遗漏目标时排除全部验收条件都带档的目标，见[义务按档计算](../shared/constraints.md#义务按档计算) |
| 设计 | 只登记一条决策（如外部建议里确认的） | 不要求 01、02，按[决策登记](references/adr.md#登记)写记录；它改变了进行中的 02 时，按增量设计改正文 |
| 拆任务 | 拆分、排迭代、调整任务或依赖 | 有 01 和 02，且行为型 AC 已有用例；bugfix 委托拆存量代码缺陷的不看这些，只要缺陷记录和已证实的根因，卡的 `refs` 写缺陷编号。还没有卡则初次拆分，有则增量更新 |
| 设计 / 拆任务 | 握手 task 指示回扫设计或回扫任务 | 对已有 02 或 04 只按[回扫细则](references/realign.md)补差距 |
| 拆任务 | 握手 task 指示补设计稿引用 | 已有任务卡，01 设计资产新增或更新，只[补设计稿引用](references/task-breakdown.md#补设计稿引用) |

前置不足时停下，指出缺少的需求、设计文档或需由 QA 补齐的用例，不编造编号。没有明确请求也没有未覆盖目标，或意图与现状冲突时，按[流程走向判断](../shared/constraints.md#流程走向判断)提议并等用户裁定。

只在授权范围内写 devdocs 文档，不生成实现代码、脚本或配置。Bash 仅限只读操作和本文两个阶段用到的 keel 命令。产物遵守[门控标记范围](../shared/constraints.md#1-门控标记-ssot)。任务状态改动按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)。

## 设计

读取 `01-requirements.md`，核对已有接口、实体、表和集成点，草案列出复用、扩展、新增的依据。优先沿用现有技术栈。遇到新技术、复杂集成或多方案比较时，确认前扫描项目架构和 `docs/devdocs/patterns/` 标题并读命中项。有检索工具时查官方文档和社区实践，否则依据代码和用户输入。在「方案与关键取舍」里记录版本兼容性、限制、实践、理由、风险与缓解办法。

### 初始设计

用 `doc new design` 建 02，章节标记与标题由工具定，只写标题下面的正文，各章写法见[写法指引](templates/design-template.md)。逐层推进，只为当前需求设计。

| 层次 | 交付与检查 |
|---|---|
| L1 架构 | §1 现状；§2 目标平台、最低版本、部署环境、Mermaid 架构图和技术选型 |
| L2 模块 | §2.1 标职责和依赖。跨模块只引用 §3 接口，写成 `I*(§3.x)`，缺接口先补，禁止实现类名或裸模块名，无依赖写「无」 |
| L3 接口行为 | §3 只写签名和调用方可观察的前置、后置、错误契约。逐项通过[边界自查清单](references/design-boundary-guide.md)，越界则改写后再继续。对外 API 给请求响应示例，有设计稿时由[页面数据需求](references/design-input-guide.md)推导响应 |
| L4 数据模型 | §4 实体、关系、查询模式、索引和调用方不可见的持久化细节 |
| 收尾 | §5 影响面与兼容性；§6 逐条写行为型 AC 的落点。还没定的事记成待确认（`keel add`，`kind: question`），正文写暂按哪个设计，不留占位 |

按需查[设计模式](references/design-patterns.md)、[代码落位约定](references/code-structure-conventions.md)。标明认证接口，验证用户输入，敏感数据不明文存储，敏感操作记录日志，涉及日志设计时按[日志指南](templates/log-design-guide.md)在 §3 加小节。

### 增量设计

读现有 `02-system-design*.md` 和[增量设计](references/incremental-design.md)。按新目标、已确认的优化建议或技术改进界定变更，分类后扫描受影响模块、接口、数据模型和关联文档，评估向后兼容性。破坏性变更写明范围、废弃周期和迁移方案。

列修订清单（章节、动作、描述），动作取新增、改写、局部调整或重构。范围过大提议分次处理。逐项更新正文，仅追加决策记录时须在清单注明理由。

### 自查与确认

- 以下自查必做，审查问题与原则判据按需查阅。两种设计均核对每条行为型 AC 在「AC 落点」都有位置，再跑 `doc check`，补上空的必填章节。核心逻辑可独立单测，依赖可替换，单实现接口仅用于测试或跨模块边界。
- 从产品、工程、测试三方面[审查设计](references/design-review.md)，用 [SOLID 与迪米特法则](references/solid-principles-guide.md)逐项标明适用、不适用或违反，作为[可维护、可测试、可扩展](references/mte-rubric.md)的证据。跨模块依赖必须满足 L2，其余原则判为违反时登记[架构决策](references/adr.md)（ADR）写明理由。审查结论与原则校验表写进「设计审查」，不向用户展示自查表。
- 只有多种合理走法或破坏性变更才需用户选择。默认或逐步确认时先核实技术栈与平台偏好，初始设计完成四层草案后一次呈现选项、代价、建议与理由，增量设计评估后呈现影响、策略与修订清单，等拍板再写文件。可用[草案模板](references/plan-drafts.md)。无取舍直接定稿。[握手](../shared/constraints.md#最小握手协议)指定少确认时不问，在关键选型 ADR 的 `why` 里交代选项、选择与理由。

**交付** `02-system-design.md`。没用上的可选章节整节删掉。按[文档组织](../standards/references/documentation.md)首次说明模块号和决策号，正文保留当前结论，理由归 [ADR](references/adr.md)。单册难浏览时附依据提议分册，用户同意后执行 `doc split docs/devdocs/02-system-design.md --section 接口 --slug api`，或 `--section 数据 --slug data`。

## 拆任务

按[拆分细则](references/task-breakdown.md)核对前置，逐目标拟卡。每批确认前加载[可测试、可验收、可审查检查表](references/tar-rubric.md)，修复缺项再呈现。

**确认** 默认或逐步确认时核实粒度等偏好，最终写入前确认任务范围、依赖及各任务的[审查档位](../shared/constraints.md#review_profile-四档)建议与依据。[握手](../shared/constraints.md#最小握手协议)指定少确认时只保留最终一次确认，在摘要里逐项写明自定粒度、测试先行分层、初始审查档位及理由。

**交付** 确认后按细则成组建卡，给出任务编号范围和依赖顺序（`task list --plan`）。直接调用时可询问是否开始开发，获准后可用 TodoWrite 跟踪，待 QA 放行后按任务、目标或需求条目交给 dev-workflow，完成后用 sync 同步。大幅文档变更可建议更新项目记忆。

## 受托交接

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 返回，`skill: system-design`，列出实际产物、阻塞项，下一步建议 `verify`。在 `summary.details` 提供对应证据：

- 设计给出 `mode`（initial / incremental）、`modules_added`、`interfaces_added`、`data_models_added`、`breaking_changes`、`patterns_referenced`，初始设计或新增目标交 QA 设计或补充用例。
- 拆任务给出 `tasks_created`、`task_range`、`layers`（core / api / ui / infra），`new_ids.tasks` 列新增编号，交 QA 检查开发就绪。
