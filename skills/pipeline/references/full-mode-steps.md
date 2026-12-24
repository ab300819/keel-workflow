# 功能流程分步委托

## 完整与深度模式

Step 0 看现状：`.keel/bin/keel list goal`、`list req`、`list ac`、`list case` 看已有条目，从已有 02 提取模块、对外接口和数据实体。没有 02 就写明没有，不推算。

Step 1–4 每步都[委托](../../shared/constraints.md#委托边界)。每步展示下表摘要，默认等用户确认后继续，不自行跳步。[交互详略](../../shared/constraints.md#最小握手协议)为少确认时免这四次常规确认，取舍与依据写进该步的产物（02「方案与关键取舍」、[ADR](../../system-design/references/adr.md#什么时候记)、03「测试策略」）和最终摘要。[必须确认](../../shared/constraints.md#必须确认)的事项照常确认，无岔路不额外问。

| 步骤 | 委托与握手 task | 输入 | 产物与确认摘要 |
|---|---|---|---|
| 1 | requirements（初始或增量） | 功能描述和已有条目 | 新增的目标、需求、验收标准编号，关键变更 |
| 2 | system-design（设计） | 新增编号、架构摘要和影响分析问题 | 02 模块和接口变更、影响范围、兼容性和回归风险 |
| 3 | verify（用例设计） | 新增验收标准和受影响的接口、模块 | 新增用例编号，`keel trace` 没有「没有用例」 |
| 4 | system-design（拆任务）；深度模式在 task 里写明「非 move 卡审查档不低于 guarded」 | 目标、验收标准、用例编号及受影响的模块、接口 | 新增任务编号范围、[分层与测试先行方式](../../system-design/references/task-breakdown.md#分层与步骤)，按[任务检查表](../../system-design/references/tar-rubric.md)核对 |

## 开发就绪

以下步骤适用于所有模式，角色调用都要委托。

**Step 4.5** 委托 verify，握手 task 写「开发就绪」和本次新增编号范围，轻量模式要注明「轻量模式」和它写入的 AC 编号。核对 [readiness-report.md](../../verify/references/consistency.md#结论) 的放行结论和[问题分级](../../verify/references/p-severity-rubric.md)。

- 有 P1 或未取得通过证据，阻塞开发，展示缺口，修复后重试。
- 通过但有 P2/P3 警告，展示并请用户决定是否继续。
- 全部通过自动进入 Step 5。
- 放行后[提交一次文档](../SKILL.md#开发前后交接)再开发。

**Step 5** 展示新增任务范围并询问是否继续开发（默认是）。用户选择否时交付任务编号并结束，选择是则委托 dev-workflow 执行该范围，编码遵循 standards。深度模式的独立审查靠 Step 4 定的审查档：组内有 guarded/audit 卡时，[组审查](../../dev-workflow/SKILL.md#组审查)自带异种模型外审，不另传参数。

**Step 6** 开发完成后回到入口继续 verify（运行与验收、文档对齐），通过后建议用户[收尾需求](../SKILL.md#收尾需求)。

## 调度原则

- 派出去做时，被委托方自行读取所需文档，步骤间只传 [yaml-summary-v1](../../shared/constraints.md#2-yaml-summary-v1-envelope-ssot) 摘要和新增编号，不传全文。编排层不读完整产出自行排障。
- 被委托方返回 `failed` 时停下，展示 `blockers` 询问用户。未成功不推进。dev-workflow 返回 `partial` 时按 [委托与衔接](../SKILL.md#委托与衔接) 的 partial 规则停下。
