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

按[握手与选路规则](../shared/constraints.md#最小握手协议)选阶段（`--readiness` 等旧参数名和自然语言一样只用于判断阶段，如 readiness 即开发就绪；不解析 flag，也没有必传参数）。原话或握手 `task` 点名多个阶段时依序执行，同一份报告分维度填写；未点名且同时像多行时按 [confirm/route-proposal](../shared/constraints.md#流程走向判断-新增) 提议。定阶段后只查前置，缺项说明并停下，执行前报阶段和依据。表中文档编号见 [devdocs 编号](../shared/devdocs-layout.md#编号与项目状态)。

| 阶段 | 原话或握手 task | 现场前置检查 | 执行与证据 |
|---|---|---|---|
| 用例设计 | 设计、补充或回扫用例 | 需 01，单元和集成还需 02，回扫需已有 03 | 按[用例设计](references/case-design.md)选类型，最终确认后无 03 则新建，有则增补，交用例、追溯矩阵和编号给架构师拆任务。[回扫](references/realign.md)只补差距 |
| 运行与验收 | 跑测试、验收任务或核对 UI | 跑套件需 03，验实现查改动或提交，UI 对齐需设计稿 | 按[运行与验收](references/run-and-accept.md)交 `05-test-report.md` 分层结果或当前行为证据。指定任务默认验实现，UI 任务有稿时同一次调用里另交截图对比，仅明确要求才做交互实测 |
| 文档对齐 | 核对需求、设计或用例间的一致性 | 查对应层的 01～03 及分册 | 按[文档对齐](references/consistency.md#文档对齐)交逐层编号映射与缺口 |
| 开发就绪 | 检查任务能否开工 | 查 04 任务及台账状态 | 按[开发就绪](references/consistency.md#开发就绪)交逐项检查与放行依据 |
| 清审 | 审待审的审查组 | 查台账 [`review_pending`](../shared/constraints.md#review_pending任务状态) | 交逐组结论，无待审项则报空 |
| schema 漂移 | 查产物版本 | 查文件顶部 `spec_version` | 按[schema 漂移](references/consistency.md#schema-漂移)只读列现版、落后和缺版本项 |

清审把全部 `review_pending` 的卡按 `batch`（审查组）分组，只审组内卡已全部提交的组（未齐的报告还差哪些卡），做法按 dev-workflow [集中清审](../dev-workflow/references/verification-flow.md#集中清审)，同一组已审过不重复外审。按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)处理状态，受托清审将结论及待迁移的 `status`、[`ext_review_state`](../shared/constraints.md#独立审查状态机枚举canonical-值域跨-skill-协议) 交回派它的会话。

## 验收报告

文档、实现、UI、就绪检查前读相关原文和已有 `05-test-report.md`，存在 `docs/devdocs/patterns/verify-blindspots.md` 时追加其检查项。各批同类问题同级，P1 阻塞并给修复建议，P2 应修复但不阻塞，P3 备忘。除用户要求严格模式外不升级，按需查[分级细则](references/p-severity-rubric.md)。

报告写验证时间、维度、范围、关联文档、分项摘要与明细、问题汇总及修复路由，跳过写原因，遵守[门控标记范围](../shared/constraints.md#1-门控标记-ssot)。

- 文档、实现、UI 写 [verify-report.md](templates/verify-report.md)，含 `verified_commit`、各维度 P1/P2/P3 数量和状态、相应 A/B/C 章节。有 P1/P2 时加「要你知道的」通俗摘要，全绿删除。
- 开发就绪写 [readiness-report.md](templates/readiness-report.md)，覆盖[检查项 D1 至 D4，划里程碑时含 D5](references/consistency.md#开发就绪)。
- 实现或就绪遇集成测试量化预期、新测试断言类型与预期不符或迭代收尾时，按[断言完备性](references/impl-completeness-rubric.md)核对，实现验收时填报告 B4「IT 断言完备性」。

## 受托返回

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot)列实际产物，阻塞写 `P1: <问题>（<维度>）`。文档、实现、UI、就绪在 `summary.details` 返回 `dimensions`（docs / impl / ui / readiness）、`total_p1/total_p2/total_p3` 和相应阶段统计。按缺口建议修复，开发就绪通过进 dev-workflow，前置验证通过继续独立审查，全部通过建议 sync。
