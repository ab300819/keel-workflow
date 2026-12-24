---
name: verify
description: 设计 keel 测试用例、运行测试、验收实现与 UI、检查文档对齐、开发就绪或清审。同步进度用 sync，编写测试代码用 standards。
allowed-tools: Read, Glob, Grep, Bash, Write, Edit, AskUserQuestion
metadata:
  patterns: [reviewer, generator, tool-wrapper]
  interaction: multi-turn
  handoff: yaml-summary-v1
---

# 测试与验收

按[角色与验收](../shared/constraints.md#角色与验收)负责 QA。接受中英文提问，中文回复。只写获授权的用例与报告，不改实现、测试代码、设计稿和其他源文档。

## 选择阶段

按[握手与选路规则](../shared/constraints.md#最小握手协议)选阶段（旧参数名如 readiness 和自然语言一样只用于判断阶段，readiness 即开发就绪；没有必传参数）。原话或握手 `task` 点名多个阶段时依序执行，同一份报告分维度填写；未点名且同时像多行时按 [confirm/route-proposal](../shared/constraints.md#流程走向判断) 提议。定阶段后只查前置，缺项说明并停下，执行前报阶段和依据。表中文档编号见 [devdocs 编号](../shared/devdocs-layout.md#编号与项目状态)。

| 阶段 | 原话或握手 task | 现场前置检查 | 执行与证据 |
|---|---|---|---|
| 用例设计 | 设计、补充或回扫用例 | 有 AC（`keel list ac`），单元和集成还需 02，回扫需已有 03 | 按[用例设计](references/case-design.md)选层级，最终确认后经命令写入，交用例编号给架构师拆任务。[回扫](references/realign.md)只接编排层握手，只补差距 |
| 运行与验收 | 跑测试、验收任务或核对 UI | 跑套件需用例或已有测试，验实现查改动或提交，UI 对齐需设计稿 | 按[运行与验收](references/run-and-accept.md)交 `05-test-report.md` 分层结果或当前行为证据。指定任务默认验实现，UI 任务有稿时同一次调用里另交截图对比，仅明确要求才做交互实测 |
| 回查 | 对着原始需求核对有没有漏、有没有写偏 | 需原始需求文档和 AC | 按[回查](references/consistency.md#回查)交原文逐条的落点与遗漏。本会话写过这些需求时委托新的子代理做 |
| 文档对齐 | 核对需求、设计或用例间的一致性 | 查对应层的 01～03，缺 02 时先看是不是[轻量模式](references/consistency.md#轻量模式) | 按[文档对齐](references/consistency.md#文档对齐)交逐层结论与缺口 |
| 开发就绪 | 检查任务能否开工 | 有任务卡（`keel task list`） | 按[开发就绪](references/consistency.md#开发就绪)交逐项检查与放行依据 |
| 清审 | 审待审的审查组 | 查台账 [`review_pending`](../shared/constraints.md#review_pending任务状态) | 交逐组结论，无待审项则报空 |

清审按 dev-workflow [集中清审](../dev-workflow/references/verification-flow.md#集中清审) 做（分组与是否齐备看 `.keel/bin/keel task groups --status review_pending`），同一组已审过不重复外审。按 [ledger/state-writers](../shared/constraints.md#任务台账协议流程状态的唯一载体跨-skill-字段语义)处理状态，受托清审将结论及待迁移的 `status`、[`ext_review_state`](../shared/constraints.md#独立审查状态机枚举canonical-值域跨-skill-协议) 交回派它的会话。

## 验收报告

文档、实现、UI、就绪检查前读相关原文和已有 `05-test-report.md`，存在 `docs/devdocs/patterns/verify-blindspots.md` 时追加其检查项。各批同类问题同级，P1 阻塞并给修复建议，P2 应修复但不阻塞，P3 备忘。除用户要求严格模式外不升级，按需查[分级细则](references/p-severity-rubric.md)。

报告用 `.keel/bin/keel doc new <类型>` 建，只写各章节的正文，没用上的可选章节整节删掉，遵守[门控标记范围](../shared/constraints.md#1-门控标记-ssot)。「台账数据」一节由工具填，随台账更新，⛔ 不手改也不另抄一份数字。

| 类型 | 文件 | 写什么 |
|---|---|---|
| `verify-report` | `verify-report.md` | 文档、实现、UI 的结论，各在做了该维度时写 A、B、C；`verified_commit` 填被验代码的提交。有 P1、P2 时写「要你知道的」 |
| `readiness-report` | `readiness-report.md` | [开发就绪](references/consistency.md#开发就绪)各项结论，和[回查](references/consistency.md#回查)的结论 |
| `test-report` | `05-test-report.md` | [分层测试结果](references/run-and-accept.md#运行测试) |

- 同一次验收的多个维度写同一份。新一次验收删掉旧报告重建；要留底的先提交，没提交过的删了就找不回。`readiness-report.md` 已有回查结论或放行的卡时不重建，原地改其余章节和 `generated_at`。
- 写完跑 `.keel/bin/keel doc check`，补上空的必填章节；只做回查时的例外见[回查](references/consistency.md#回查)。
- 当前分支没有进行中的需求时建不了报告：结论直接返回，⛔ 不手写文件代替。
- 实现验收遇集成测试量化预期、新测试断言类型与预期不符或迭代收尾时，按[断言完备性](references/impl-completeness-rubric.md)核对，填 B4。

## 受托返回

按 [yaml-summary-v1](../shared/constraints.md#2-yaml-summary-v1-envelope-ssot)列实际产物，阻塞写 `P1: <问题>（<维度>）`。文档、实现、UI、就绪、回查在 `summary.details` 返回 `dimensions`（docs / impl / ui / readiness / recheck）、`total_p1/total_p2/total_p3` 和相应阶段统计。按缺口建议修复，开发就绪通过进 dev-workflow，前置验证通过继续独立审查，全部通过建议 sync。
