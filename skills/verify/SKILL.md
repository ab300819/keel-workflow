---
name: verify
description: 设计 keel 测试用例、运行测试、验收实现与 UI、检查文档对齐和开发就绪、清审或诊断 schema 漂移。同步进度用 sync，编写测试代码用 testing-guide。
allowed-tools: Read, Glob, Grep, Bash, Write, Edit, AskUserQuestion
metadata:
  patterns: [reviewer, generator, tool-wrapper]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 测试与验收

按[角色与验收](../shared/constraints.md#角色与验收)负责 QA。接受中英文提问，中文回复。只写获授权的用例文档与报告，不改实现、测试代码、设计稿和其他源文档。

## 选择阶段

受托看[握手](../shared/constraints.md#最小握手协议)的 `task`，直接调用看原话（旧参数名只当同义词，如 readiness 指开发就绪）。核对 `docs/devdocs/` 下 01～04 及分册、相关代码提交和任务台账，先报阶段和依据。缺前置指出缺项并停下，拿不准按 [confirm/route-proposal](../shared/constraints.md#流程走向判断-新增)提议。遵守[确认规则](../shared/constraints.md#5-用户确认--askuserquestion-规则)，无岔路不额外问。

| 阶段 | 原话或任务与现场依据 | 执行与证据 |
|---|---|---|
| 用例设计 | 01 需求已有，单元和集成用例还需 02 设计。无 03 则新建，要求补测或有新增验收标准则增量 | 按[用例设计](references/case-design.md)选类型，最终确认后写入，交 03 用例、追溯矩阵和编号给架构师拆任务。要求回扫已有 03 时只按[回扫](references/realign.md)补差距 |
| 运行与验收 | 要跑套件且有 03，或任务有实现改动或提交、指定任务验收、要求 UI 对齐 | 按[运行与验收](references/run-and-accept.md)执行，按请求跑测试或验收，指定任务默认验实现，UI 任务有设计稿时另验 UI。跑套件交 05 分层结果，验收交当前行为证据或设计稿与截图差异，仅明确要求才做交互实测 |
| 文档对齐 | 要核对 01、02 或 03，或已有 03 尚无相关代码提交和任务拆分 | 按[文档对齐](references/consistency.md#文档对齐)交逐层编号映射与缺口 |
| 开发就绪 | 已有 04 任务且待开发，或要求核对指定任务能否开工 | 按[开发就绪](references/consistency.md#开发就绪)交逐项检查与放行依据 |
| 清审 | 要补跑延后审查，查台账 [`review_pending`](../shared/constraints.md#review_pending任务状态) | 交逐任务结论，无待审项则报空 |
| schema 漂移 | 要查产物版本，核对文件顶部 `spec_version` | 按[schema 漂移](references/consistency.md#schema-漂移)只读列现版、落后和缺版本项 |

清审收集全部待审任务，用 `.keel/bin/keel task get <id> --diff-range` 取提交范围，按[集中清审及失败矩阵](../dev-workflow/references/verification-flow.md#verify---review-drain-集中清审)补跑延后的独立审查。按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)处理状态，受托清审将结论及待迁移的 `status`、`ext_review_state` 交回派它的会话。

## 验收报告

文档、实现、UI、就绪检查前读相关原文和已有 05，存在 `docs/devdocs/patterns/verify-blindspots.md` 时追加其检查项。各批同类问题同级，P1 阻塞并给修复建议，P2 应修复但不阻塞，P3 备忘。除用户要求严格模式外不升级，按需查[分级细则](references/p-severity-rubric.md)。

报告写验证时间、维度、范围、关联文档、分项摘要与明细、问题汇总及修复路由，跳过写原因，遵守[门控标记范围](../shared/constraints.md#1-门控标记-ssot)。

- 文档、实现、UI 写 [verify-report.md](templates/verify-report.md)，含 `verified_commit`、各维度 P1/P2/P3 数量和状态、相应 A/B/C 章节。有 P1/P2 时加「要你知道的」通俗摘要，全绿删除。
- 开发就绪写 [readiness-report.md](templates/readiness-report.md)，覆盖[检查项 D1 至 D4，划里程碑时含 D5](references/consistency.md#开发就绪)。
- 实现或就绪遇集成测试量化预期、新测试断言类型与预期不符或迭代收尾时，按[断言完备性](references/impl-completeness-rubric.md)核对，实现验收时填报告 B4「IT 断言完备性」。

## 受托返回

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot)列实际产物，阻塞写 `P1: <问题>（<维度>）`。文档、实现、UI、就绪在 `summary.details` 返回 `dimensions`（docs / impl / ui / readiness）、`total_p1/total_p2/total_p3` 和相应阶段统计。按缺口建议修复，开发就绪通过进 dev-workflow，前置验证通过继续独立审查，全部通过建议 sync。
